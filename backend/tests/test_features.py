from __future__ import annotations

import io

from docx import Document
from fastapi.testclient import TestClient

from app.services.analyzer import merge_results
from app.services.clause_parser import segment_clauses
from app.services.contract_types import detect_contract_type, resolve_contract_type
from app.services.glossary import build_glossary
from app.services.llm_engine import LLMFinding, LLMResult
from app.services.rule_engine import RuleEngine

LABOR_TEXT = """
劳动合同
甲方（用人单位）：华星科技有限公司
乙方（劳动者）：张三
第一条 合同期限
本合同期限为三年，自2026年1月1日起至2028年12月31日止。
第二条 试用期
试用期为八个月，试用期内不缴纳社会保险。
第三条 离职违约金
员工提前离职的，应向单位支付违约金五万元。
第四条 竞业限制
员工离职后两年内不得从事同类业务，单位按月支付经济补偿。
第五条 争议解决
双方争议提交甲方所在地劳动人事争议仲裁委员会仲裁。
"""


def _docx_bytes(paragraphs: list[str]) -> bytes:
    document = Document()
    for line in paragraphs:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _register(client: TestClient, username: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "password": "StrongPass123",
            "display_name": "功能测试用户",
        },
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_contract_type_detection() -> None:
    assert detect_contract_type(LABOR_TEXT, "劳动合同") == "labor"
    lease = "房屋租赁合同 出租方甲，承租方乙，租金每月三千元，租赁期限一年，押金一个月租金。"
    assert detect_contract_type(lease, "房屋租赁合同") == "lease"
    assert resolve_contract_type("auto", LABOR_TEXT, "劳动合同")["code"] == "labor"
    manual = resolve_contract_type("general", LABOR_TEXT, "劳动合同")
    assert manual["code"] == "general"
    assert manual["source"] == "manual"
    assert manual["selected"] == "general"
    assert resolve_contract_type("unknown", LABOR_TEXT)["selected"] == "auto"


def test_labor_rules_only_apply_to_labor_contracts() -> None:
    clauses = segment_clauses(LABOR_TEXT)
    engine = RuleEngine()
    labor_result = engine.analyze(LABOR_TEXT, clauses, contract_type="labor")
    labor_ids = {item.rule_id for item in labor_result.findings}
    assert {"R023", "R024", "R025"} <= labor_ids
    assert {"R007", "R021"} & labor_ids
    general_result = engine.analyze(LABOR_TEXT, clauses, contract_type="general")
    general_ids = {item.rule_id for item in general_result.findings}
    assert not {"R023", "R024", "R025", "R007", "R021"} & general_ids


def test_glossary_explains_terms_with_context() -> None:
    clauses = segment_clauses(
        "第一条 知识产权\n本项目形成的全部知识产权无偿归甲方所有。\n"
        "第二条 违约责任\n逾期交付的，每逾期一日按合同总额的5%支付违约金。"
    )
    glossary = build_glossary(clauses)
    terms = {item["term"] for item in glossary}
    assert {"知识产权", "违约金"} <= terms
    for item in glossary:
        assert item["explanation"]
        assert item["clause_index"] is not None
        assert item["context"]
        assert item["explanation"] != item["term"]


def test_merge_records_severity_conflict_and_keeps_one_conclusion() -> None:
    text = "第一条 解除\n甲方有权随时无条件解除本合同，无需通知乙方。"
    clauses = segment_clauses(text)
    rules = RuleEngine().analyze(text, clauses, contract_type="general")
    rule_item = next(item for item in rules.findings if item.rule_id == "R002")
    llm = LLMResult(
        available=True,
        provider="mock",
        model="test-model",
        findings=[
            LLMFinding(
                title="合同解除后的结算安排可能缺失",
                category="权利义务平衡",
                severity="中风险",
                evidence=rule_item.evidence,
                explanation="解除后的结算与返还安排不明确。",
                suggestion="建议补充解除后的结算和返还条款。",
                legal_basis=None,
                confidence=0.73,
                clause_index=rule_item.clause_index,
                clause_title=rule_item.clause_title,
                fingerprint="llm-test-conflict",
            )
        ],
    )
    merged = merge_results(rules, llm)
    conflict = next(
        item for item in merged.meta["conflicts"] if item["rule_id"] == "R002"
    )
    assert conflict["rule_severity"] == "高风险"
    assert conflict["llm_severity"] == "中风险"
    assert conflict["final_severity"] == "高风险"
    risk = next(item for item in merged.risks if item.rule_id == "R002")
    assert risk.severity == "高风险"
    assert "引擎分歧说明" in risk.explanation
    assert merged.meta["merge"]["conflict_count"] == 1
    assert "分歧" in merged.summary


def test_upload_metadata_contains_type_glossary_and_conflicts(
    client: TestClient, sample_contract_bytes: bytes
) -> None:
    headers = _register(client, "feature_user_a")
    upload = client.post(
        "/api/contracts",
        headers=headers,
        files={"file": ("general.docx", sample_contract_bytes)},
        data={"contract_type": "auto"},
    )
    assert upload.status_code == 201, upload.text
    review_id = upload.json()["review_id"]
    detail = client.get(f"/api/reviews/{review_id}", headers=headers)
    assert detail.status_code == 200
    data = detail.json()
    meta = data["analysis_meta"]
    assert meta["contract_type"]["code"] == "general"
    assert meta["glossary"]
    assert any(item["term"] in {"知识产权", "违约金", "保密义务"} for item in meta["glossary"])
    assert "conflicts" in meta
    assert meta["merge"]["conflict_count"] >= 1


def test_labor_contract_upload_end_to_end(client: TestClient) -> None:
    headers = _register(client, "feature_user_b")
    content = _docx_bytes(
        [
            "劳动合同",
            "甲方（用人单位）：示例科技有限公司",
            "乙方（劳动者）：李四",
            "第一条 合同期限：本合同期限为三年。",
            "第二条 试用期：试用期为八个月，试用期内不缴纳社会保险。",
            "第三条 离职违约金：员工提前离职的，应向单位支付违约金五万元。",
            "第四条 竞业限制：员工离职后两年内不得从事同类业务。",
            "第五条 争议解决：双方争议提交甲方所在地劳动人事争议仲裁委员会仲裁。",
        ]
    )
    upload = client.post(
        "/api/contracts",
        headers=headers,
        files={
            "file": (
                "劳动合同.docx",
                content,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"contract_type": "auto", "title": "劳动合同专项测试"},
    )
    assert upload.status_code == 201, upload.text
    detail = client.get(f"/api/reviews/{upload.json()['review_id']}", headers=headers)
    data = detail.json()
    assert data["status"] == "completed"
    assert data["analysis_meta"]["contract_type"]["code"] == "labor"
    rule_ids = {risk["rule_id"] for risk in data["risks"]}
    assert {"R023", "R024", "R025"} <= rule_ids
    invalid = client.post(
        "/api/contracts",
        headers=headers,
        files={"file": ("invalid-type.docx", content)},
        data={"contract_type": "unknown"},
    )
    assert invalid.status_code == 400
