from __future__ import annotations

import json
from typing import Any

import pytest

from app.core.config import settings
from app.services import llm_engine as module
from app.services.llm_engine import (
    LLMEngine,
    LLMFinding,
    LLMResult,
    _build_fingerprint,
    _chunk_clauses,
    _clamp_confidence,
    _clauses_to_prompt,
    _extract_json,
    _find_clause_for_quote,
    _format_rules,
    _normalize_severity,
)


def _clauses() -> list[dict[str, Any]]:
    return [
        {"index": 1, "title": "第一条 付款", "content": "甲方验收后五个工作日内付款。"},
        {"index": 2, "title": "第二条 解除", "content": "甲方有权随时解除合同。"},
        {"index": 3, "title": "第三条 保密", "content": "乙方承担永久保密义务。"},
    ]


def _json_payload(content: str, *, usage: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "choices": [{"message": {"content": content}}],
        "usage": usage or {"prompt_tokens": 10, "completion_tokens": 5},
    }


def test_llm_result_status_labels_and_engine_display_names(monkeypatch) -> None:
    assert LLMResult(provider="disabled").status_label == "未启用"
    assert LLMResult(available=False).status_label == "调用失败，已降级"
    assert LLMResult(is_demo=True).status_label == "离线演示引擎"
    assert LLMResult(provider="openai", model="model-x").status_label == "model-x"

    monkeypatch.setattr(settings, "llm_provider", "mock")
    assert LLMEngine().display_name == "离线演示引擎（未调用外部模型）"
    monkeypatch.setattr(settings, "llm_provider", "disabled")
    assert LLMEngine().display_name == "未启用"
    monkeypatch.setattr(settings, "llm_provider", "openai")
    monkeypatch.setattr(settings, "llm_model", "demo-model")
    assert LLMEngine().display_name == "openai / demo-model"


def test_llm_engine_disabled_returns_rule_only_result(monkeypatch) -> None:
    monkeypatch.setattr(settings, "llm_provider", "disabled")
    engine = LLMEngine()
    result = engine.analyze("合同", _clauses(), [], "合同\n内容")
    assert result.provider == "disabled"
    assert result.available is False
    assert result.errors and "未启用" in result.errors[0]


def test_chunk_clauses_handles_split_and_skipped_content(monkeypatch) -> None:
    clauses = [
        {"index": 1, "title": "A", "content": "1234567"},
        {"index": 2, "title": "B", "content": "1234"},
        {"index": 3, "title": "C", "content": "123456"},
    ]
    monkeypatch.setattr(settings, "llm_max_chars", 100)
    chunks, skipped = _chunk_clauses(clauses, 15)
    assert [len(chunk) for chunk in chunks] == [1, 1, 1]
    assert skipped == 0

    monkeypatch.setattr(settings, "llm_max_chars", 14)
    chunks, skipped = _chunk_clauses(clauses, 8)
    assert [[item["index"] for item in chunk] for chunk in chunks] == [[1]]
    assert skipped == 18
    assert _clauses_to_prompt([clauses[0]]).startswith("[条款 1] A")


def test_format_rules_empty_and_many_entries() -> None:
    assert "未发现明确风险" in _format_rules([])
    findings = [
        {
            "rule_id": f"R{i:03d}",
            "severity": "高风险",
            "title": f"风险 {i}",
            "evidence": ("证据" * 200) + "\n新行",
        }
        for i in range(30)
    ]
    result = _format_rules(findings)
    lines = result.splitlines()
    assert len(lines) == 24
    assert "R000" in lines[0]
    assert "\n" not in lines[0]


def test_extract_json_variants() -> None:
    assert _extract_json('```json\n{"risks": []}\n```') == {"risks": []}
    assert _extract_json('说明：{"ok": true} 结束') == {"ok": True}
    with pytest.raises(ValueError, match="没有 JSON 对象"):
        _extract_json("没有对象")
    with pytest.raises(ValueError, match="无法解析"):
        _extract_json("{broken json")


def test_confidence_and_severity_normalization() -> None:
    assert _clamp_confidence(None) == 0.7
    assert _clamp_confidence("bad") == 0.7
    assert _clamp_confidence("50") == 0.5
    assert _clamp_confidence(2) == 0.1
    assert _clamp_confidence(200) == 0.99
    assert _clamp_confidence(-1) == 0.1
    assert _normalize_severity("高风险") == "高风险"
    assert _normalize_severity("高危") == "高风险"
    assert _normalize_severity("medium") == "中风险"
    assert _normalize_severity("轻微") == "低风险"
    assert _normalize_severity("低") == "低风险"
    assert _normalize_severity("未知") == "中风险"


def test_clause_lookup_and_fingerprint() -> None:
    clauses = _clauses()
    quote = "甲方有权随时解除合同。"
    assert _find_clause_for_quote(quote, clauses, 2)["index"] == 2
    assert _find_clause_for_quote(quote, clauses, 1)["index"] == 2
    assert _find_clause_for_quote("不存在的证据", clauses, None) is None
    assert _build_fingerprint("标题", 1, "证据" * 60).startswith("llm-")
    assert LLMFinding(
        title="t",
        category="c",
        severity="中风险",
        evidence="e",
        explanation="x",
        suggestion="s",
        legal_basis=None,
        confidence=0.7,
        clause_index=1,
        clause_title="标题",
    ).to_dict()["title"] == "t"


def test_endpoint_variants(monkeypatch) -> None:
    engine = LLMEngine()
    monkeypatch.setattr(settings, "llm_base_url", "https://api.example.com/v1/")
    assert engine._endpoint() == "https://api.example.com/v1/chat/completions"
    monkeypatch.setattr(settings, "llm_base_url", "https://api.example.com/v1/chat/completions")
    assert engine._endpoint() == "https://api.example.com/v1/chat/completions"
    monkeypatch.setattr(settings, "llm_base_url", "https://api.example.com/openai")
    assert engine._endpoint() == "https://api.example.com/openai/chat/completions"
    monkeypatch.setattr(settings, "llm_base_url", "https://api.example.com")
    assert engine._endpoint() == "https://api.example.com/v1/chat/completions"


class FakeResponse:
    def __init__(self, status_code: int, payload: Any = None, text: str = "") -> None:
        self.status_code = status_code
        self.payload = payload
        self.text = text

    def json(self) -> Any:
        return self.payload


def test_call_model_retries_400_without_json_mode_and_reads_list_content(monkeypatch) -> None:
    calls: list[dict[str, Any]] = []
    responses = [
        FakeResponse(
            400,
            payload={"error": "response_format unsupported"},
            text="response_format unsupported",
        ),
        FakeResponse(200, _json_payload(json.dumps({"risks": []}))),
    ]

    class FakeClient:
        def __init__(self, timeout: int | None = None) -> None:
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def post(self, url: str, headers: dict[str, str], json: dict[str, Any]):
            calls.append({"url": url, "headers": headers.copy(), "json": dict(json)})
            return responses.pop(0)

    monkeypatch.setattr(module.httpx, "Client", FakeClient)
    monkeypatch.setattr(module.time, "sleep", lambda _: None)
    monkeypatch.setattr(settings, "llm_provider", "openai")
    monkeypatch.setattr(settings, "llm_model", "m")
    monkeypatch.setattr(settings, "llm_api_key", "secret")
    monkeypatch.setattr(settings, "llm_base_url", "https://api.example.com/v1")
    monkeypatch.setattr(settings, "llm_max_retries", 1)
    engine = LLMEngine()
    result = engine._call_model([{"role": "user", "content": "hi"}])
    assert result["risks"] == []
    assert result["_usage"]["prompt_tokens"] == 10
    assert len(calls) == 2
    assert calls[0]["headers"]["Authorization"] == "Bearer secret"
    assert "response_format" in calls[0]["json"]
    assert "response_format" not in calls[1]["json"]

    # 兼容部分 OpenAI 兼容服务返回 content 为分段列表的情况。
    list_payload = _json_payload(
        [{"type": "text", "text": json.dumps({"risks": []})}, "ignored", {"text": ""}]
    )

    class ListClient(FakeClient):
        def post(self, url: str, headers: dict[str, str], json: dict[str, Any]):
            return FakeResponse(200, list_payload)

    monkeypatch.setattr(module.httpx, "Client", ListClient)
    result = engine._call_model([{"role": "user", "content": "hi"}])
    assert result["risks"] == []


def test_call_model_retries_transient_error(monkeypatch) -> None:
    responses = [
        FakeResponse(503, text="try later"),
        FakeResponse(200, _json_payload(json.dumps({"risks": []}, ensure_ascii=False))),
    ]
    sleeps: list[float] = []

    class RetryClient:
        def __init__(self, timeout: int | None = None) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def post(self, url: str, headers: dict[str, str], json: dict[str, Any]):
            return responses.pop(0)

    monkeypatch.setattr(module.httpx, "Client", RetryClient)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: sleeps.append(seconds))
    monkeypatch.setattr(settings, "llm_provider", "openai")
    monkeypatch.setattr(settings, "llm_base_url", "https://api.example.com/v1")
    monkeypatch.setattr(settings, "llm_max_retries", 1)
    engine = LLMEngine()
    result = engine._call_model([{"role": "user", "content": "hi"}])
    assert result["risks"] == []
    assert sleeps == [1.0]


def test_call_model_errors_and_retry_exhaustion(monkeypatch) -> None:
    monkeypatch.setattr(settings, "llm_provider", "openai")
    monkeypatch.setattr(settings, "llm_base_url", "https://api.example.com/v1")
    monkeypatch.setattr(settings, "llm_json_mode", True)
    monkeypatch.setattr(settings, "llm_max_retries", 0)

    class ErrorClient:
        def __init__(self, timeout: int | None = None) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def post(self, url: str, headers: dict[str, str], json: dict[str, Any]):
            return FakeResponse(500, text="server down")

    monkeypatch.setattr(module.httpx, "Client", ErrorClient)
    engine = LLMEngine()
    with pytest.raises(RuntimeError, match="HTTP 500"):
        engine._call_model([{"role": "user", "content": "hi"}])

    class EmptyClient(ErrorClient):
        def post(self, url: str, headers: dict[str, str], json: dict[str, Any]):
            return FakeResponse(200, _json_payload(""))

    monkeypatch.setattr(module.httpx, "Client", EmptyClient)
    with pytest.raises(RuntimeError, match="内容为空"):
        engine._call_model([{"role": "user", "content": "hi"}])

    class BadJsonClient(ErrorClient):
        def post(self, url: str, headers: dict[str, str], json: dict[str, Any]):
            return FakeResponse(200, _json_payload("not-json"))

    monkeypatch.setattr(module.httpx, "Client", BadJsonClient)
    with pytest.raises(RuntimeError, match="没有 JSON 对象"):
        engine._call_model([{"role": "user", "content": "hi"}])


def test_sanitize_risks_filters_invalid_and_duplicates() -> None:
    clauses = _clauses()
    payload = {
        "risks": [
            "not-a-dict",
            {"title": "", "evidence_quote": "证据不够"},
            {"title": "证据太短", "evidence_quote": "短"},
            {"title": "无法定位", "evidence_quote": "完全不在合同中的引文"},
            {
                "title": "解除后的结算缺失",
                "category": "权利义务平衡",
                "severity": "高",
                "clause_index": "不是数字",
                "evidence_quote": "甲方有权随时解除合同。",
                "explanation": "",
                "suggestion": "",
                "legal_basis": "",
                "confidence": "120",
            },
            {
                "title": "解除后的结算缺失",
                "category": "权利义务平衡",
                "severity": "高风险",
                "evidence_quote": "甲方有权随时解除合同。",
            },
            {
                "title": "保密范围过宽",
                "category": "",
                "severity": "unknown",
                "clause_index": 3,
                "evidence_quote": "乙方承担永久保密义务。",
                "explanation": "保密义务没有期限。",
                "suggestion": "约定合理的保密期限。",
                "confidence": "85",
            },
        ]
    }
    findings, rejected = module.LLMEngine()._sanitize_risks(payload, clauses[:2], clauses)
    assert len(findings) == 2
    assert rejected == 4
    first = findings[0]
    assert first.severity == "高风险"
    assert first.explanation
    assert first.suggestion
    assert first.confidence == 0.99
    second = findings[1]
    assert second.severity == "中风险"
    assert second.category == "其他风险"
    assert second.legal_basis is None
    assert module.LLMEngine()._sanitize_risks({"risks": "nope"}, clauses, clauses) == ([], 0)


def test_openai_analyze_prompts_and_handles_success_and_partial_failure(monkeypatch) -> None:
    monkeypatch.setattr(settings, "llm_provider", "openai")
    monkeypatch.setattr(settings, "llm_model", "m")
    monkeypatch.setattr(settings, "llm_chunk_chars", 80)
    engine = LLMEngine()
    captured: list[list[dict[str, str]]] = []

    def fake_call(messages: list[dict[str, str]]) -> dict[str, Any]:
        captured.append(messages)
        return {
            "risks": [
                {
                    "title": "付款期限未明确",
                    "category": "付款与结算",
                    "severity": "中",
                    "evidence_quote": "甲方验收后五个工作日内付款。",
                    "explanation": "付款期限较明确但仍需核对起算点。",
                    "suggestion": "明确验收日期和付款起算日。",
                    "confidence": "80",
                }
            ],
            "summary": "有一段需要复核。",
            "_usage": {"total_tokens": 12},
        }

    monkeypatch.setattr(engine, "_call_model", fake_call)
    clauses = _clauses()
    result = engine.analyze(
        "测试合同",
        clauses,
        [{"rule_id": "R001", "severity": "高风险", "title": "付款风险", "evidence": "证据"}],
        "测试合同全文",
        contract_type={"code": "labor", "label": "劳动合同"},
    )
    assert result.available is True
    assert result.calls == 1
    assert result.findings and result.findings[0].title == "付款期限未明确"
    assert "劳动合同" in captured[0][1]["content"]
    assert result.summary

    calls = {"count": 0}

    def flaky_call(messages: list[dict[str, str]]) -> dict[str, Any]:
        calls["count"] += 1
        if calls["count"] == 2:
            raise RuntimeError("第二段失败")
        return {"risks": [], "summary": "ok", "_usage": {"total_tokens": 1}}

    monkeypatch.setattr(settings, "llm_chunk_chars", 30)
    engine = LLMEngine()
    monkeypatch.setattr(engine, "_call_model", flaky_call)
    result = engine.analyze("测试合同", _chunks_for_failure(), [], "全文")
    assert result.calls == 2
    assert len(result.errors) == 1
    assert "第二段失败" in result.errors[0]
    assert result.available is True

    engine = LLMEngine()
    monkeypatch.setattr(engine, "_call_model", lambda messages: (_ for _ in ()).throw(RuntimeError("全部失败")))
    result = engine.analyze("测试合同", _chunks_for_failure(), [], "全文")
    assert result.available is False
    assert result.calls == 2
    assert len(result.errors) == 2


def _chunks_for_failure() -> list[dict[str, Any]]:
    return [
        {"index": 1, "title": "第一条", "content": "甲" * 35},
        {"index": 2, "title": "第二条", "content": "乙" * 35},
    ]


def test_openai_analyze_empty_clauses(monkeypatch) -> None:
    monkeypatch.setattr(settings, "llm_provider", "openai")
    engine = LLMEngine()
    result = engine.analyze("空合同", [], [], "")
    assert result.available is False
    assert "合同文本为空" in result.errors[0]


def test_mock_engine_analyzes_acceptance_and_payment_checks() -> None:
    engine = LLMEngine()
    assert engine.provider == "mock"
    result = engine.analyze(
        "合同",
        [
            {"index": 1, "title": "第一条 验收", "content": "验收以甲方满意为准。"},
            {"index": 2, "title": "第二条 付款", "content": "付款时间另行协商。"},
        ],
        [],
        "验收以甲方满意为准。付款时间另行协商。",
    )
    assert result.is_demo is True
    assert result.findings
