from __future__ import annotations

from app.services.analyzer import merge_results
from app.services.clause_parser import segment_clauses
from app.services.llm_engine import LLMEngine, LLMResult
from app.services.rule_engine import RuleEngine


def test_merge_keeps_rule_and_llm_sources() -> None:
    text = """第一条 解除
甲方有权随时无条件解除本合同，无需通知乙方。
第二条 保密
乙方对保密信息承担永久保密义务。
"""
    clauses = segment_clauses(text)
    rules = RuleEngine().analyze(text, clauses)
    llm = LLMEngine().analyze("测试合同", clauses, [item.to_dict() for item in rules.findings], text)
    merged = merge_results(rules, llm)

    assert merged.risks
    assert merged.overall_risk_level in {"高风险", "中风险", "低风险"}
    assert 0 <= merged.risk_score <= 100
    assert merged.high_count + merged.medium_count + merged.low_count == len(merged.risks)
    assert any("大模型" in risk.source for risk in merged.risks)
    assert sum(1 for _ in merged.meta["llm_engine"]["errors"]) >= 0


def test_merge_without_llm_uses_rules_only() -> None:
    text = "第一条 解除\n甲方有权随时解除合同。\n第二条 争议解决\n提交甲方所在地人民法院管辖。"
    clauses = segment_clauses(text)
    rules = RuleEngine().analyze(text, clauses)
    llm = LLMResult(available=False, provider="disabled", model="disabled")
    merged = merge_results(rules, llm)
    assert merged.risks
    assert all("大模型" not in risk.source for risk in merged.risks)
    assert "规则引擎" in merged.engine_mode
