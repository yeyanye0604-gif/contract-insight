from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any

from app.services.llm_engine import LLMResult
from app.services.rule_engine import SEVERITY_ORDER, SEVERITY_WEIGHTS, RuleAnalysis

DISCLAIMER = (
    "本报告由合同慧眼自动生成，基于规则引擎与大模型引擎的辅助分析，"
    "仅供合同审阅参考，不构成正式法律意见。涉及重大权益或复杂交易时，"
    "请由执业律师结合交易背景进行人工复核。"
)

# 用于比较两条风险是否指向同一事项的领域词。无需分词即可获得较好效果。
_RISK_TERMS = [
    "赔偿",
    "责任上限",
    "无限责任",
    "违约金",
    "解除",
    "付款",
    "验收",
    "发票",
    "税费",
    "定金",
    "知识产权",
    "著作权",
    "专利",
    "保密",
    "个人信息",
    "数据",
    "竞业",
    "排他",
    "独家",
    "分包",
    "转委托",
    "转让",
    "续约",
    "续期",
    "管辖",
    "仲裁",
    "送达",
    "通知",
    "生效",
    "免责",
    "解释权",
    "变更",
    "工伤",
    "社保",
    "留白",
    "空白",
]


def _normalize_for_compare(text: str) -> str:
    return re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", text or "")


def _similarity(left: str, right: str) -> float:
    left_norm = _normalize_for_compare(left)
    right_norm = _normalize_for_compare(right)
    if not left_norm or not right_norm:
        return 0.0
    if left_norm in right_norm or right_norm in left_norm:
        shorter = min(len(left_norm), len(right_norm))
        longer = max(len(left_norm), len(right_norm))
        return 0.72 + 0.28 * (shorter / max(longer, 1))
    return SequenceMatcher(None, left_norm, right_norm).ratio()


def _term_overlap(left: str, right: str) -> float:
    left_terms = {term for term in _RISK_TERMS if term in (left or "")}
    right_terms = {term for term in _RISK_TERMS if term in (right or "")}
    if not left_terms or not right_terms:
        return 0.0
    return len(left_terms & right_terms) / len(left_terms | right_terms)


def _higher_severity(left: str, right: str) -> str:
    return left if SEVERITY_ORDER.get(left, 9) <= SEVERITY_ORDER.get(right, 9) else right


@dataclass
class MergedRisk:
    rule_id: str | None
    source: str
    category: str
    title: str
    severity: str
    evidence: str
    clause_index: int | None
    clause_title: str | None
    explanation: str
    suggestion: str
    legal_basis: str | None
    confidence: float
    fingerprint: str = ""
    sort_order: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "source": self.source,
            "category": self.category,
            "title": self.title,
            "severity": self.severity,
            "evidence": self.evidence,
            "clause_index": self.clause_index,
            "clause_title": self.clause_title,
            "explanation": self.explanation,
            "suggestion": self.suggestion,
            "legal_basis": self.legal_basis,
            "confidence": round(self.confidence, 2),
            "fingerprint": self.fingerprint,
            "sort_order": self.sort_order,
        }


@dataclass
class MergedAnalysis:
    risks: list[MergedRisk] = field(default_factory=list)
    overall_risk_level: str = "低风险"
    risk_score: int = 0
    summary: str = ""
    engine_mode: str = ""
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    rule_hit_count: int = 0
    llm_hit_count: int = 0
    dual_confirmed_count: int = 0
    meta: dict[str, Any] = field(default_factory=dict)


def _llm_engine_label(llm_result: LLMResult) -> str:
    if llm_result.provider == "disabled":
        return "规则引擎（大模型未启用）"
    if llm_result.provider == "mock":
        return "规则引擎 + 离线演示引擎"
    if not llm_result.available:
        return "规则引擎（大模型降级）"
    model = llm_result.model or llm_result.provider
    return f"规则引擎 + {model}"


def merge_results(
    rule_analysis: RuleAnalysis,
    llm_result: LLMResult,
    max_risks: int = 40,
) -> MergedAnalysis:
    rule_findings = [item.to_dict() for item in rule_analysis.findings]
    llm_findings = [item.to_dict() for item in llm_result.findings]
    remaining_rules = list(rule_findings)
    used_rule_ids: set[str] = set()
    merged_llm: list[dict[str, Any]] = []
    dual_count = 0
    conflicts: list[dict[str, Any]] = []

    for llm_item in llm_findings:
        best_match = None
        best_score = 0.0
        for rule_item in remaining_rules:
            if rule_item["rule_id"] in used_rule_ids:
                continue
            same_clause = (
                llm_item.get("clause_index") is not None
                and llm_item.get("clause_index") == rule_item.get("clause_index")
            )
            evidence_similarity = _similarity(
                str(llm_item.get("evidence", "")), str(rule_item.get("evidence", ""))
            )
            title_similarity = _similarity(
                str(llm_item.get("title", "")), str(rule_item.get("title", ""))
            )
            term_overlap = _term_overlap(
                f"{llm_item.get('title', '')}{llm_item.get('category', '')}",
                f"{rule_item.get('title', '')}{rule_item.get('category', '')}",
            )
            score = evidence_similarity * 0.5 + title_similarity * 0.2 + term_overlap * 0.2
            if same_clause:
                score += 0.18
            if llm_item.get("category") == rule_item.get("category"):
                score += 0.06
            same_topic = (
                evidence_similarity >= 0.45
                or title_similarity >= 0.5
                or term_overlap >= 0.35
            )
            if same_topic and score > best_score:
                best_score = score
                best_match = rule_item

        if best_match is not None and best_score >= 0.38:
            used_rule_ids.add(str(best_match["rule_id"]))
            dual_count += 1
            llm_suggestion = str(llm_item.get("suggestion") or "").strip()
            rule_suggestion = str(best_match.get("suggestion") or "").strip()
            legal_parts = [
                part
                for part in [
                    str(best_match.get("legal_basis") or "").strip(),
                    str(llm_item.get("legal_basis") or "").strip(),
                ]
                if part
            ]
            legal_basis = "；".join(dict.fromkeys(legal_parts)) or None
            rule_severity = str(best_match.get("severity", "中风险"))
            llm_severity = str(llm_item.get("severity", "中风险"))
            final_severity = _higher_severity(rule_severity, llm_severity)
            explanation = (
                f"{str(best_match.get('explanation') or best_match.get('description') or '').strip()}\n"
                f"大模型复核：{str(llm_item.get('explanation') or '').strip()}"
            ).strip()
            if rule_severity != llm_severity:
                if SEVERITY_ORDER.get(llm_severity, 9) < SEVERITY_ORDER.get(rule_severity, 9):
                    resolution = (
                        f"规则引擎判定为{rule_severity}，大模型提示为{llm_severity}；"
                        f"按从严原则采用{final_severity}，建议人工复核。"
                    )
                else:
                    resolution = (
                        f"规则引擎判定为{rule_severity}，大模型判定为{llm_severity}；"
                        f"规则引擎结论优先，保留{final_severity}，建议人工复核模型意见。"
                    )
                explanation = f"{explanation}\n引擎分歧说明：{resolution}"
                conflicts.append(
                    {
                        "rule_id": best_match.get("rule_id"),
                        "title": best_match.get("title") or llm_item.get("title"),
                        "llm_title": llm_item.get("title"),
                        "clause_index": best_match.get("clause_index")
                        or llm_item.get("clause_index"),
                        "clause_title": best_match.get("clause_title")
                        or llm_item.get("clause_title"),
                        "rule_severity": rule_severity,
                        "llm_severity": llm_severity,
                        "final_severity": final_severity,
                        "resolution": resolution,
                    }
                )
            merged_llm.append(
                {
                    **best_match,
                    "source": "规则引擎 + 大模型",
                    "severity": final_severity,
                    "title": best_match.get("title") or llm_item.get("title"),
                    "explanation": explanation,
                    "suggestion": llm_suggestion if len(llm_suggestion) >= 12 else rule_suggestion,
                    "legal_basis": legal_basis,
                    "confidence": min(
                        0.98,
                        max(
                            float(best_match.get("confidence") or 0.7),
                            float(llm_item.get("confidence") or 0.7),
                        )
                        + 0.03,
                    ),
                    "clause_index": best_match.get("clause_index")
                    or llm_item.get("clause_index"),
                    "clause_title": best_match.get("clause_title")
                    or llm_item.get("clause_title"),
                    "fingerprint": f"dual-{best_match.get('rule_id')}",
                    "llm_evidence": llm_item.get("evidence"),
                }
            )
        else:
            merged_llm.append(
                {
                    **llm_item,
                    "rule_id": None,
                    "source": "大模型引擎",
                    "description": llm_item.get("explanation", ""),
                    "llm_evidence": llm_item.get("evidence"),
                }
            )

    risks: list[MergedRisk] = []
    # 规则引擎结果为主干，保证专业、稳定且可解释。
    for rule_item in rule_findings:
        if rule_item["rule_id"] in used_rule_ids:
            dual = next(
                (item for item in merged_llm if item.get("rule_id") == rule_item["rule_id"]),
                None,
            )
            if dual:
                risks.append(_build_risk(dual))
            continue
        risks.append(_build_risk(rule_item))

    # 追加模型独立发现，过滤彼此近似的结果。
    for item in merged_llm:
        if item.get("rule_id") and item["rule_id"] in used_rule_ids:
            continue
        duplicate = any(
            _similarity(str(item.get("evidence", "")), risk.evidence) >= 0.78
            and item.get("category") == risk.category
            for risk in risks
        )
        if not duplicate:
            risks.append(_build_risk(item))

    risks.sort(
        key=lambda risk: (
            SEVERITY_ORDER.get(risk.severity, 9),
            -risk.confidence,
            0 if "双" in risk.source or " + " in risk.source else 1,
        )
    )
    if len(risks) > max_risks:
        risks = risks[:max_risks]
    for index, risk in enumerate(risks, start=1):
        risk.sort_order = index
        if not risk.fingerprint:
            risk.fingerprint = f"risk-{index}"

    high_count = sum(1 for risk in risks if risk.severity == "高风险")
    medium_count = sum(1 for risk in risks if risk.severity == "中风险")
    low_count = sum(1 for risk in risks if risk.severity == "低风险")

    weighted_score = 0.0
    for risk in risks:
        weight = SEVERITY_WEIGHTS.get(risk.severity, 9)
        weighted_score += weight * (0.75 + 0.25 * risk.confidence)
    risk_score = min(100, int(round(weighted_score)))

    if high_count >= 2 or risk_score >= 70:
        overall = "高风险"
    elif high_count == 1 or medium_count >= 2 or risk_score >= 32:
        overall = "中风险"
    else:
        overall = "低风险"
    if not risks:
        overall = "低风险"
        risk_score = 0

    top_titles = "、".join(f"“{risk.title}”" for risk in risks[:3])
    if risks:
        summary = (
            f"本次审查共识别 {len(risks)} 项风险，其中高风险 {high_count} 项、"
            f"中风险 {medium_count} 项、低风险 {low_count} 项，整体风险等级为{overall}。"
            f"建议优先关注{top_titles}等事项，并结合交易背景逐条修订。"
        )
        if conflicts:
            summary += (
                f" 另有 {len(conflicts)} 项风险的双引擎等级判断存在分歧，"
                "系统已按“规则优先、从严提示”的原则给出唯一最终结论，并在风险说明中标注。"
            )
    else:
        summary = (
            "本次审查未发现规则库和大模型明确识别的合同风险。"
            "未发现风险不等于合同没有风险，仍建议结合交易目的、履约能力及特殊监管要求进行人工复核。"
        )

    engine_mode = _llm_engine_label(llm_result)
    rule_hit_count = sum(1 for risk in risks if risk.rule_id)
    llm_hit_count = sum(1 for risk in risks if "大模型" in risk.source)
    meta = {
        "rule_engine": {
            "version": rule_analysis.version,
            "rule_count": rule_analysis.rule_count,
            "scanned_clauses": rule_analysis.scanned_clauses,
            "hits": len(rule_findings),
        },
        "llm_engine": {
            "provider": llm_result.provider,
            "model": llm_result.model,
            "available": llm_result.available,
            "is_demo": llm_result.is_demo,
            "calls": llm_result.calls,
            "duration_ms": llm_result.duration_ms,
            "skipped_chars": llm_result.skipped_chars,
            "rejected_findings": llm_result.rejected_findings,
            "errors": llm_result.errors[:5],
            "summary": llm_result.summary,
            "display_name": llm_result.status_label,
        },
        "merge": {
            "raw_rule_findings": len(rule_findings),
            "raw_llm_findings": len(llm_findings),
            "dual_confirmed": dual_count,
            "conflict_count": len(conflicts),
            "final_count": len(risks),
            "max_risks": max_risks,
        },
        "conflicts": conflicts,
        "disclaimer": DISCLAIMER,
    }
    return MergedAnalysis(
        risks=risks,
        overall_risk_level=overall,
        risk_score=risk_score,
        summary=summary,
        engine_mode=engine_mode,
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count,
        rule_hit_count=rule_hit_count,
        llm_hit_count=llm_hit_count,
        dual_confirmed_count=dual_count,
        meta=meta,
    )


def _build_risk(item: dict[str, Any]) -> MergedRisk:
    return MergedRisk(
        rule_id=item.get("rule_id"),
        source=str(item.get("source") or "规则引擎"),
        category=str(item.get("category") or "其他风险"),
        title=str(item.get("title") or "合同风险"),
        severity=str(item.get("severity") or "中风险"),
        evidence=str(item.get("evidence") or ""),
        clause_index=item.get("clause_index"),
        clause_title=item.get("clause_title"),
        explanation=str(
            item.get("explanation")
            or item.get("description")
            or "该条款可能存在权利义务安排不明确的风险。"
        ),
        suggestion=str(item.get("suggestion") or "建议结合交易背景进一步复核并完善该条款。"),
        legal_basis=item.get("legal_basis"),
        confidence=round(float(item.get("confidence") or 0.7), 2),
        fingerprint=str(item.get("fingerprint") or ""),
    )
