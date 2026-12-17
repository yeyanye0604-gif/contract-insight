from __future__ import annotations

from app.services.clause_parser import segment_clauses
from app.services.rule_engine import RuleEngine

SAMPLE = """
技术开发合同
甲方：华星科技有限公司
乙方：云帆软件有限公司
第一条 合同标的
甲方委托乙方开发智慧园区管理平台。
第二条 知识产权
本项目形成的全部知识产权无偿归甲方所有。
第三条 解除
甲方有权随时无条件解除本合同，无需通知乙方。
第四条 保密
乙方对甲方的保密信息承担永久保密义务。
"""


def test_clause_segmentation_recognizes_numbered_contract() -> None:
    clauses = segment_clauses(SAMPLE)
    assert len(clauses) >= 4
    assert clauses[1]["title"].startswith("第一条")
    assert "智慧园区" in clauses[1]["content"]


def test_rule_engine_finds_high_risk_items() -> None:
    clauses = segment_clauses(SAMPLE)
    engine = RuleEngine()
    result = engine.analyze(SAMPLE, clauses)
    rule_ids = {item.rule_id for item in result.findings}
    assert "R002" in rule_ids
    assert "R005" in rule_ids
    assert "R013" in rule_ids
    assert all(item.evidence for item in result.findings)
    assert result.rule_count >= 20


def test_rule_engine_absence_rule() -> None:
    text = "第一条 合作内容\n双方就咨询服务达成合作。\n第二条 费用\n甲方支付人民币一万元。"
    clauses = segment_clauses(text)
    findings = RuleEngine().analyze(text, clauses).findings
    rule_ids = {item.rule_id for item in findings}
    assert "R010" in rule_ids
    assert "R012" in rule_ids


def test_no_heading_fallback() -> None:
    clauses = segment_clauses("这是第一段内容，没有编号。\n\n这是第二段内容，也没有编号。")
    assert clauses
    assert all(item["title"].startswith("第 ") for item in clauses)
