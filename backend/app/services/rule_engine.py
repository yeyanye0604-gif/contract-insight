from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

SEVERITY_ORDER = {"高风险": 0, "中风险": 1, "低风险": 2}
SEVERITY_WEIGHTS = {"高风险": 18, "中风险": 9, "低风险": 3}
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？；])|\n+")


@dataclass
class RuleDefinition:
    id: str
    title: str
    category: str
    severity: str
    description: str
    keyword_groups: list[list[str]] = field(default_factory=list)
    patterns: list[str] = field(default_factory=list)
    exclude_patterns: list[str] = field(default_factory=list)
    absence_keywords: list[str] = field(default_factory=list)
    contract_types: list[str] = field(default_factory=list)
    suggestion: str = ""
    legal_basis: str | None = None
    confidence: float = 0.75


@dataclass
class RuleFinding:
    rule_id: str
    title: str
    category: str
    severity: str
    description: str
    evidence: str
    suggestion: str
    legal_basis: str | None
    confidence: float
    clause_index: int | None = None
    clause_title: str | None = None
    source: str = "规则引擎"
    fingerprint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "category": self.category,
            "severity": self.severity,
            "description": self.description,
            "evidence": self.evidence,
            "suggestion": self.suggestion,
            "legal_basis": self.legal_basis,
            "confidence": self.confidence,
            "clause_index": self.clause_index,
            "clause_title": self.clause_title,
            "source": self.source,
            "fingerprint": self.fingerprint,
        }


@dataclass
class RuleAnalysis:
    findings: list[RuleFinding]
    rule_count: int
    scanned_clauses: int
    version: str = "1.0.0"


class RuleEngine:
    """可解释的合同风险初筛引擎。规则由 JSON 文件驱动，支持热编辑后重启生效。"""

    def __init__(self, rules_file: Path | str | None = None) -> None:
        self.rules_file = Path(rules_file or settings.rules_file)
        self.rules: list[RuleDefinition] = []
        self.version = "unknown"
        self._load()

    def _load(self) -> None:
        try:
            payload = json.loads(self.rules_file.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise RuntimeError(f"风险规则文件不存在：{self.rules_file}") from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"风险规则文件格式错误：{exc}") from exc

        self.version = str(payload.get("version", "unknown"))
        rules: list[RuleDefinition] = []
        for raw in payload.get("rules", []):
            try:
                rule = RuleDefinition(
                    id=str(raw["id"]),
                    title=str(raw["title"]),
                    category=str(raw.get("category", "其他风险")),
                    severity=str(raw.get("severity", "中风险")),
                    description=str(raw.get("description", "")),
                    keyword_groups=[
                        [str(word) for word in group]
                        for group in raw.get("keyword_groups", [])
                    ],
                    patterns=[str(item) for item in raw.get("patterns", [])],
                    exclude_patterns=[
                        str(item) for item in raw.get("exclude_patterns", [])
                    ],
                    absence_keywords=[
                        str(item) for item in raw.get("absence_keywords", [])
                    ],
                    contract_types=[
                        str(item).strip().lower()
                        for item in raw.get("contract_types", [])
                    ],
                    suggestion=str(raw.get("suggestion", "")),
                    legal_basis=raw.get("legal_basis"),
                    confidence=float(raw.get("confidence", 0.75)),
                )
            except (KeyError, TypeError, ValueError) as exc:
                logger.warning("跳过无效规则：%s", exc)
                continue
            if rule.severity not in SEVERITY_ORDER:
                rule.severity = "中风险"
            for pattern in rule.patterns + rule.exclude_patterns:
                try:
                    re.compile(pattern)
                except re.error as exc:
                    logger.warning("规则 %s 的正则无效，已跳过：%s", rule.id, exc)
            rules.append(rule)
        self.rules = rules

    def _excluded(self, text: str, compact: str, rule: RuleDefinition) -> bool:
        for pattern in rule.exclude_patterns:
            try:
                if re.search(pattern, text) or re.search(pattern, compact):
                    return True
            except re.error:
                continue
        return False

    @staticmethod
    def _pick_evidence(text: str, keywords: list[str], patterns: list[str]) -> str:
        sentences = [
            item.strip()
            for item in _SENTENCE_SPLIT_RE.split(text)
            if item and item.strip()
        ]
        if not sentences:
            return text[:320]

        best = ""
        best_score = -1
        for sentence in sentences:
            score = sum(1 for keyword in keywords if keyword and keyword in sentence)
            for pattern in patterns:
                try:
                    if re.search(pattern, sentence):
                        score += 2
                except re.error:
                    continue
            if score > best_score:
                best = sentence
                best_score = score
        evidence = best or sentences[0]
        if len(evidence) > 400:
            evidence = evidence[:397].rstrip() + "…"
        return evidence

    def _analyze_absence(
        self, rule: RuleDefinition, contract_text: str
    ) -> RuleFinding | None:
        compact = re.sub(r"\s+", "", contract_text)
        if any(keyword and keyword in compact for keyword in rule.absence_keywords):
            return None
        keyword_list = "、".join(f"“{item}”" for item in rule.absence_keywords)
        evidence = f"经规则引擎全文检索，未发现 {keyword_list} 等关键表述。"
        return RuleFinding(
            rule_id=rule.id,
            title=rule.title,
            category=rule.category,
            severity=rule.severity,
            description=rule.description,
            evidence=evidence,
            suggestion=rule.suggestion,
            legal_basis=rule.legal_basis,
            confidence=rule.confidence,
            source="规则引擎",
            fingerprint=f"{rule.id}-absence",
        )

    def _analyze_presence(
        self, rule: RuleDefinition, clauses: list[dict[str, Any]]
    ) -> RuleFinding | None:
        best: tuple[float, dict[str, Any], str, list[str]] | None = None

        for clause in clauses:
            title = str(clause.get("title") or "")
            content = str(clause.get("content") or "")
            text = f"{title}\n{content}"
            compact = re.sub(r"\s+", "", text)
            pattern_text = re.sub(r"\s+", " ", text)
            if self._excluded(pattern_text, compact, rule):
                continue

            matched_groups = 0
            matched_keywords: list[str] = []
            for group in rule.keyword_groups:
                if group and all(keyword in compact for keyword in group):
                    matched_groups += 1
                    matched_keywords.extend(group)

            matched_patterns: list[str] = []
            for pattern in rule.patterns:
                try:
                    if re.search(pattern, pattern_text):
                        matched_patterns.append(pattern)
                except re.error:
                    continue

            if not matched_groups and not matched_patterns:
                continue

            # 命中关键词组越多、正则越精确，排序越靠前。
            specificity = matched_groups * 2 + len(matched_patterns) * 3
            if len(compact) < 400:
                specificity += 0.5
            if best is None or specificity > best[0]:
                evidence = self._pick_evidence(
                    pattern_text,
                    list(dict.fromkeys(matched_keywords)),
                    matched_patterns,
                )
                best = (specificity, clause, evidence, matched_keywords)

        if best is None:
            return None

        _, clause, evidence, matched_keywords = best
        matched_groups = sum(
            1
            for group in rule.keyword_groups
            if group and all(keyword in re.sub(r"\s+", "", str(clause.get("content") or "")) for keyword in group)
        )
        confidence = min(
            0.96,
            rule.confidence + min(0.08, matched_groups * 0.02 + (0.02 if matched_keywords else 0)),
        )
        return RuleFinding(
            rule_id=rule.id,
            title=rule.title,
            category=rule.category,
            severity=rule.severity,
            description=rule.description,
            evidence=evidence,
            suggestion=rule.suggestion,
            legal_basis=rule.legal_basis,
            confidence=round(confidence, 2),
            clause_index=clause.get("index"),
            clause_title=clause.get("title"),
            source="规则引擎",
            fingerprint=rule.id,
        )

    def analyze(
        self,
        contract_text: str,
        clauses: list[dict[str, Any]],
        contract_type: str | None = None,
    ) -> RuleAnalysis:
        findings: list[RuleFinding] = []
        selected_type = (contract_type or "").strip().lower()
        for rule in self.rules:
            if (
                rule.contract_types
                and selected_type
                and selected_type not in rule.contract_types
            ):
                continue
            if rule.absence_keywords:
                finding = self._analyze_absence(rule, contract_text)
            else:
                finding = self._analyze_presence(rule, clauses)
            if finding:
                findings.append(finding)

        findings.sort(
            key=lambda item: (
                SEVERITY_ORDER.get(item.severity, 9),
                -item.confidence,
                item.rule_id,
            )
        )
        return RuleAnalysis(
            findings=findings,
            rule_count=len(self.rules),
            scanned_clauses=len(clauses),
            version=self.version,
        )


@lru_cache
def get_rule_engine() -> RuleEngine:
    return RuleEngine()
