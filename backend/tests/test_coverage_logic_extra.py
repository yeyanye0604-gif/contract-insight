from __future__ import annotations

import pytest

from app.services.analyzer import (
    MergedRisk,
    _llm_engine_label,
    _similarity,
    merge_results,
)
from app.services.llm_engine import LLMFinding, LLMResult
from app.services.rule_engine import (
    RuleAnalysis,
    RuleDefinition,
    RuleEngine,
    RuleFinding,
)


def _rule(
    *,
    rule_id: str = "R-X",
    severity: str = "中风险",
    title: str = "付款期限不明确",
    evidence: str = "甲方验收后付款。",
    fingerprint: str = "",
) -> RuleFinding:
    return RuleFinding(
        rule_id=rule_id,
        title=title,
        category="付款与结算",
        severity=severity,
        description=title,
        evidence=evidence,
        suggestion="明确付款期限。",
        legal_basis=None,
        confidence=0.8,
        clause_index=1,
        clause_title="第一条 付款",
        fingerprint=fingerprint,
    )


def _llm(
    *,
    title: str = "付款期限不明确",
    severity: str = "中风险",
    evidence: str = "甲方验收后付款。",
    fingerprint: str = "llm-1",
) -> LLMFinding:
    return LLMFinding(
        title=title,
        category="付款与结算",
        severity=severity,
        evidence=evidence,
        explanation="付款期限需要明确。",
        suggestion="补充付款日。",
        legal_basis=None,
        confidence=0.7,
        clause_index=1,
        clause_title="第一条 付款",
        fingerprint=fingerprint,
    )


def _analysis(*findings: RuleFinding) -> RuleAnalysis:
    return RuleAnalysis(findings=list(findings), rule_count=len(findings), scanned_clauses=1)


def test_analyzer_helpers_and_risk_serialization() -> None:
    assert _similarity("", "合同") == 0.0
    label_cases = [
        (LLMResult(provider="disabled"), "规则引擎（大模型未启用）"),
        (LLMResult(provider="mock"), "规则引擎 + 离线演示引擎"),
        (LLMResult(provider="openai", model="", available=True), "规则引擎 + openai"),
        (LLMResult(provider="openai", model="m", available=False), "规则引擎（大模型降级）"),
    ]
    for result, expected in label_cases:
        assert _llm_engine_label(result) == expected
    risk = MergedRisk(
        rule_id=None,
        source="规则引擎",
        category="其他风险",
        title="标题",
        severity="低风险",
        evidence="",
        clause_index=None,
        clause_title=None,
        explanation="说明",
        suggestion="建议",
        legal_basis=None,
        confidence=0.7,
    )
    payload = risk.to_dict()
    assert payload["title"] == "标题"
    assert payload["confidence"] == 0.7


def test_merge_empty_rules_and_empty_model_returns_low_risk() -> None:
    merged = merge_results(
        RuleAnalysis(findings=[], rule_count=0, scanned_clauses=0),
        LLMResult(findings=[], provider="mock"),
    )
    assert merged.risks == []
    assert merged.overall_risk_level == "低风险"
    assert merged.risk_score == 0
    assert "未发现风险" in merged.summary
    assert merged.meta["conflicts"] == []


def test_merge_rule_severity_variants_and_missing_fingerprint() -> None:
    low = merge_results(_analysis(_rule(severity="中风险")), LLMResult(findings=[]))
    assert low.overall_risk_level == "低风险"

    high = merge_results(_analysis(_rule(severity="高风险")), LLMResult(findings=[]))
    assert high.overall_risk_level == "中风险"
    assert high.risks[0].fingerprint == "risk-1"

    truncated = merge_results(
        _analysis(
            _rule(rule_id="R-A", severity="中风险"),
            _rule(rule_id="R-B", severity="中风险"),
            _rule(rule_id="R-C", severity="低风险"),
        ),
        LLMResult(findings=[]),
        max_risks=1,
    )
    assert len(truncated.risks) == 1
    assert truncated.risks[0].sort_order == 1


def test_merge_keeps_independent_model_findings_and_filters_duplicates() -> None:
    independent = LLMFinding(
        title="独立的模型风险",
        category="其他风险",
        severity="中风险",
        evidence="第三段没有规则对应的内容",
        explanation="这段内容没有对应规则。",
        suggestion="进一步人工复核。",
        legal_basis=None,
        confidence=0.7,
        clause_index=3,
        clause_title="第三条",
        fingerprint="llm-b",
    )
    mixed = merge_results(
        _analysis(_rule(rule_id="R-A")),
        LLMResult(
            findings=[
                _llm(fingerprint="llm-a"),
                _llm(fingerprint="llm-a"),
                independent,
            ],
            provider="openai",
            model="m",
        ),
    )
    titles = [risk.title for risk in mixed.risks]
    assert "付款期限不明确" in titles
    assert "独立的模型风险" in titles
    assert len(mixed.risks) == 2 or len(titles) == 2
    assert mixed.llm_hit_count >= 1


def test_merge_model_escalation_records_conflict() -> None:
    merged = merge_results(
        _analysis(_rule(severity="中风险")),
        LLMResult(findings=[_llm(severity="高风险", fingerprint="llm-hard")]),
    )
    assert merged.risks[0].severity == "高风险"
    assert merged.meta["conflicts"]
    conflict = merged.meta["conflicts"][0]
    assert conflict["rule_severity"] == "中风险"
    assert conflict["llm_severity"] == "高风险"
    assert "从严" in conflict["resolution"]


def test_rule_engine_rejects_missing_and_invalid_rule_files(tmp_path) -> None:
    with pytest.raises(RuntimeError, match="规则文件不存在"):
        RuleEngine(tmp_path / "missing.json")
    invalid = tmp_path / "invalid.json"
    invalid.write_text("{not json", encoding="utf-8")
    with pytest.raises(RuntimeError, match="格式错误"):
        RuleEngine(invalid)


def test_rule_engine_skips_invalid_rules_and_handles_invalid_patterns(tmp_path) -> None:
    rules_file = tmp_path / "rules.json"
    rules_file.write_text(
        """
        {
          "version": "test",
          "rules": [
            {"title": "缺少编号"},
            {
              "id": "R-900",
              "title": "非法等级",
              "category": "其他风险",
              "severity": "紧急",
              "description": "描述",
              "patterns": ["("],
              "exclude_patterns": ["("]
            }
          ]
        }
        """,
        encoding="utf-8",
    )
    engine = RuleEngine(rules_file)
    assert engine.version == "test"
    assert len(engine.rules) == 1
    rule = engine.rules[0]
    assert rule.id == "R-900"
    assert rule.severity == "中风险"

    clauses = [{"index": 1, "title": "第一条", "content": "abc"}]
    assert engine._analyze_presence(rule, clauses) is None
    assert engine._excluded("abc", "abc", rule) is False
    assert engine._pick_evidence("", [], []) == ""
    assert engine._pick_evidence("A" * 450, ["A"], []) .endswith("…")
    assert "A" in engine._pick_evidence("A。", ["A"], ["("])

    direct = RuleDefinition(
        id="R-901",
        title="排除模式异常",
        category="其他风险",
        severity="中风险",
        description="描述",
        exclude_patterns=["("],
    )
    assert engine._excluded("abc", "abc", direct) is False
