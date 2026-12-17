from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

VALID_SEVERITIES = {"高风险", "中风险", "低风险"}
_SEVERITY_ALIASES = {
    "高": "高风险",
    "high": "高风险",
    "严重": "高风险",
    "中": "中风险",
    "medium": "中风险",
    "一般": "中风险",
    "低": "低风险",
    "low": "低风险",
    "轻微": "低风险",
}


@dataclass
class LLMFinding:
    title: str
    category: str
    severity: str
    evidence: str
    explanation: str
    suggestion: str
    legal_basis: str | None
    confidence: float
    clause_index: int | None
    clause_title: str | None
    source: str = "大模型引擎"
    fingerprint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "category": self.category,
            "severity": self.severity,
            "evidence": self.evidence,
            "explanation": self.explanation,
            "suggestion": self.suggestion,
            "legal_basis": self.legal_basis,
            "confidence": self.confidence,
            "clause_index": self.clause_index,
            "clause_title": self.clause_title,
            "source": self.source,
            "fingerprint": self.fingerprint,
        }


@dataclass
class LLMResult:
    findings: list[LLMFinding] = field(default_factory=list)
    available: bool = True
    provider: str = "mock"
    model: str = "offline-demo"
    errors: list[str] = field(default_factory=list)
    summary: str = ""
    calls: int = 0
    duration_ms: int = 0
    skipped_chars: int = 0
    rejected_findings: int = 0
    is_demo: bool = False

    @property
    def status_label(self) -> str:
        if self.provider == "disabled":
            return "未启用"
        if not self.available:
            return "调用失败，已降级"
        if self.is_demo:
            return "离线演示引擎"
        return f"{self.model or self.provider}"


SYSTEM_PROMPT = """你是一名资深的中国商事合同审查律师，擅长识别合同中的权利义务失衡、责任、付款、知识产权、数据合规与争议解决问题。

你的任务：
1. 基于合同原文和规则引擎初筛结果，独立复核合同风险；
2. 不要仅因为规则引擎命中就重复报告，应判断其是否真实成立；对误报可以忽略；
3. 发现规则引擎没有覆盖但确实存在的风险；
4. 每条风险必须能在合同原文中逐字找到依据，evidence_quote 必须逐字摘录、不得改写或添加省略号；
5. 不确定的事实不要臆造，法律依据不确定时使用空字符串；
6. 不提供正式法律意见的免责声明无需写入 JSON。

严格只输出合法 JSON，不要输出 Markdown 代码块或任何解释文字。JSON 结构如下：
{
  "summary": "本部分不超过120字的审查摘要",
  "risks": [
    {
      "title": "不超过30字的风险名称",
      "category": "责任与赔偿/付款与结算/知识产权/保密与数据/争议解决/劳动用工/履约管理/文本完整性/权利义务平衡/合同期限/违约责任/其他风险 之一",
      "severity": "高|中|低",
      "clause_index": 1,
      "evidence_quote": "从对应条款中逐字摘录的原文",
      "explanation": "风险为何成立，以及可能造成的后果",
      "suggestion": "具体可执行的修改建议",
      "legal_basis": "相关法律及条文；不确定则留空",
      "confidence": 0.0
    }
  ]
}
每个条款片段最多给出 8 条真正重要且证据充分的风险。若没有新增或确认的风险，risks 返回空数组。"""


def _chunk_clauses(clauses: list[dict[str, Any]], max_chars: int) -> tuple[list[list[dict[str, Any]]], int]:
    chunks: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    current_chars = 0
    total_chars = 0
    used_chars = 0

    for clause in clauses:
        text = f"[{clause.get('title', '')}] {clause.get('content', '')}"
        length = len(text)
        total_chars += length
        if used_chars + length > settings.llm_max_chars:
            continue
        if current and current_chars + length > max_chars:
            chunks.append(current)
            current = []
            current_chars = 0
        current.append(clause)
        current_chars += length
        used_chars += length
    if current:
        chunks.append(current)
    return chunks, max(0, total_chars - used_chars)


def _format_rules(rule_findings: list[dict[str, Any]]) -> str:
    if not rule_findings:
        return "（规则引擎未发现明确风险，请独立审查全文。）"
    lines = []
    for item in rule_findings[:24]:
        evidence = str(item.get("evidence", "")).replace("\n", " ")[:180]
        lines.append(
            f"- [{item.get('rule_id', '')}][{item.get('severity', '')}] "
            f"{item.get('title', '')}｜初筛原文：{evidence}"
        )
    return "\n".join(lines)


def _clauses_to_prompt(chunk: list[dict[str, Any]]) -> str:
    blocks = []
    for clause in chunk:
        blocks.append(
            f"[条款 {clause.get('index')}] {clause.get('title', '')}\n"
            f"{clause.get('content', '')}"
        )
    return "\n\n".join(blocks)


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    if start < 0:
        raise ValueError("模型响应中没有 JSON 对象")
    decoder = json.JSONDecoder()
    try:
        parsed, _ = decoder.raw_decode(cleaned[start:])
    except json.JSONDecodeError as exc:
        raise ValueError(f"模型返回的 JSON 无法解析：{exc.msg}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("模型返回的 JSON 根节点不是对象")
    return parsed


def _clamp_confidence(value: Any, default: float = 0.7) -> float:
    try:
        number = float(value)
        if number > 1:
            number = number / 100
        return round(min(0.99, max(0.1, number)), 2)
    except (TypeError, ValueError):
        return default


def _normalize_severity(value: Any) -> str:
    raw = str(value or "").strip()
    if raw in VALID_SEVERITIES:
        return raw
    if raw.lower() in _SEVERITY_ALIASES:
        return _SEVERITY_ALIASES[raw.lower()]
    if raw.startswith("高"):
        return "高风险"
    if raw.startswith("低"):
        return "低风险"
    return "中风险"


def _find_clause_for_quote(
    quote: str, clauses: list[dict[str, Any]], hint: int | None
) -> dict[str, Any] | None:
    if hint:
        hinted = next((item for item in clauses if item.get("index") == hint), None)
        if hinted and quote in f"{hinted.get('title', '')}\n{hinted.get('content', '')}":
            return hinted
    for clause in clauses:
        if quote in f"{clause.get('title', '')}\n{clause.get('content', '')}":
            return clause
    return None


def _build_fingerprint(title: str, clause_index: int | None, evidence: str) -> str:
    digest = hashlib.sha1(
        f"{title}|{clause_index}|{evidence[:80]}".encode()
    ).hexdigest()[:16]
    return f"llm-{digest}"


class LLMEngine:
    """大模型引擎，支持任意 OpenAI 兼容接口，并在异常时优雅降级。"""

    def __init__(self) -> None:
        self.provider = settings.llm_provider
        self.model = settings.llm_model if self.provider == "openai" else "offline-demo"
        self.is_demo = self.provider == "mock"

    @property
    def display_name(self) -> str:
        if self.provider == "mock":
            return "离线演示引擎（未调用外部模型）"
        if self.provider == "disabled":
            return "未启用"
        return f"{self.provider} / {self.model}"

    def analyze(
        self,
        contract_title: str,
        clauses: list[dict[str, Any]],
        rule_findings: list[dict[str, Any]],
        full_text: str,
        contract_type: dict[str, Any] | None = None,
    ) -> LLMResult:
        started = time.monotonic()
        if self.provider == "disabled":
            return LLMResult(
                available=False,
                provider="disabled",
                model="disabled",
                errors=["大模型引擎未启用，仅输出规则引擎审查结果。"],
                duration_ms=int((time.monotonic() - started) * 1000),
            )
        if self.provider == "mock":
            result = self._mock_analyze(full_text, clauses)
            result.duration_ms = int((time.monotonic() - started) * 1000)
            return result
        return self._openai_analyze(
            contract_title, clauses, rule_findings, started, contract_type
        )

    def _mock_analyze(self, full_text: str, clauses: list[dict[str, Any]]) -> LLMResult:
        """离线演示：用可解释的启发式规则模拟大模型补充审查，不产生网络请求。"""

        findings: list[LLMFinding] = []
        checks = [
            {
                "title": "验收标准可能缺乏客观指标",
                "category": "付款与结算",
                "severity": "中风险",
                "clause_keywords": ["验收"],
                "soft_keywords": ["满意", "认可", "符合要求", "合格"],
                "absent_keywords": ["验收标准", "日内", "工作日", "技术规格", "书面确认", "检测报告"],
                "explanation": "验收表述依赖主观判断，缺少可量化的验收指标与期限，交付方可能面临回款不确定，接收方也可能难以主张质量不符。",
                "suggestion": "建议以附件形式约定验收清单、检测方法、量化指标、验收期限及逾期未反馈的视为通过规则。",
                "legal_basis": "《中华人民共和国民法典》第五百一十一条",
            },
            {
                "title": "付款时间或条件约定不明",
                "category": "付款与结算",
                "severity": "中风险",
                "clause_keywords": ["付款", "支付"],
                "soft_keywords": ["另行协商", "另行约定", "及时支付", "视情况"],
                "absent_keywords": ["日内", "工作日", "付款日", "发票", "%", "％"],
                "explanation": "价款支付安排使用开放或模糊表述，未形成确定的履行期限，可能导致逾期付款认定和催款依据不足。",
                "suggestion": "建议明确每期付款金额、触发条件、付款期限、发票要求及逾期付款责任。",
                "legal_basis": "《中华人民共和国民法典》第五百一十一条、第六百二十八条",
            },
            {
                "title": "合同解除后的结算安排可能缺失",
                "category": "权利义务平衡",
                "severity": "中风险",
                "clause_keywords": ["解除"],
                "soft_keywords": ["解除"],
                "absent_keywords": ["解除后", "结算", "返还", "恢复原状", "已完成部分"],
                "explanation": "虽然约定了解除权，但未充分约定解除后的费用结算、资料返还、已履行部分处理等事项，容易产生二次争议。",
                "suggestion": "建议补充解除生效后的结算方式、资料与数据返还销毁、已完成工作计价、未履行部分终止及责任承担。",
                "legal_basis": "《中华人民共和国民法典》第五百六十六条、第五百六十七条",
            },
        ]

        for check in checks:
            if any(keyword in full_text for keyword in check["absent_keywords"]):
                continue
            matched_clause = None
            matched_evidence = ""
            for clause in clauses:
                content = str(clause.get("content") or "")
                if not any(keyword in content for keyword in check["clause_keywords"]):
                    continue
                if not any(keyword in content for keyword in check["soft_keywords"]):
                    continue
                sentences = re.split(r"(?<=[。！？；])", content)
                candidate = next(
                    (
                        sentence.strip()
                        for sentence in sentences
                        if len(sentence.strip()) > 8
                        and any(keyword in sentence for keyword in check["clause_keywords"])
                    ),
                    content.strip(),
                )
                if candidate:
                    matched_clause = clause
                    matched_evidence = candidate[:400]
                    break
            if not matched_clause or not matched_evidence:
                continue
            title = check["title"]
            findings.append(
                LLMFinding(
                    title=title,
                    category=check["category"],
                    severity=check["severity"],
                    evidence=matched_evidence,
                    explanation=check["explanation"],
                    suggestion=check["suggestion"],
                    legal_basis=check["legal_basis"],
                    confidence=0.7,
                    clause_index=matched_clause.get("index"),
                    clause_title=matched_clause.get("title"),
                    fingerprint=_build_fingerprint(
                        title, matched_clause.get("index"), matched_evidence
                    ),
                )
            )
            if len(findings) >= 4:
                break

        return LLMResult(
            findings=findings,
            available=True,
            provider="mock",
            model="offline-demo",
            summary="离线演示引擎已完成补充审查；配置真实大模型后将进行语义级深度分析。",
            calls=0,
            is_demo=True,
        )

    def _endpoint(self) -> str:
        base = settings.llm_base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        if "/v1" in base or base.endswith("/openai"):
            return f"{base}/chat/completions"
        return f"{base}/v1/chat/completions"

    def _call_model(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if settings.llm_api_key:
            headers["Authorization"] = f"Bearer {settings.llm_api_key}"
        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": settings.llm_temperature,
            "stream": False,
        }
        if settings.llm_json_mode:
            body["response_format"] = {"type": "json_object"}

        last_error: Exception | None = None
        with httpx.Client(timeout=settings.llm_timeout_seconds) as client:
            for attempt in range(settings.llm_max_retries + 1):
                try:
                    response = client.post(self._endpoint(), headers=headers, json=body)
                    if response.status_code == 400 and "response_format" in body:
                        body.pop("response_format", None)
                        response = client.post(self._endpoint(), headers=headers, json=body)
                    if response.status_code >= 400:
                        detail = response.text[:300].replace("\n", " ")
                        raise RuntimeError(f"模型接口返回 HTTP {response.status_code}：{detail}")
                    payload = response.json()
                    message = payload["choices"][0]["message"]
                    content = message.get("content", "")
                    if isinstance(content, list):
                        content = "".join(
                            part.get("text", "")
                            for part in content
                            if isinstance(part, dict)
                        )
                    if not content:
                        raise RuntimeError("模型返回内容为空")
                    parsed = _extract_json(str(content))
                    usage = payload.get("usage", {})
                    parsed["_usage"] = usage
                    return parsed
                except Exception as exc:
                    last_error = exc
                    logger.warning("大模型调用失败（第 %s 次）：%s", attempt + 1, exc)
                    if attempt < settings.llm_max_retries:
                        time.sleep(1.0)
        raise RuntimeError(str(last_error) if last_error else "大模型调用失败")

    def _sanitize_risks(
        self,
        raw_payload: dict[str, Any],
        clauses_in_chunk: list[dict[str, Any]],
        all_clauses: list[dict[str, Any]],
    ) -> tuple[list[LLMFinding], int]:
        risks = raw_payload.get("risks")
        if not isinstance(risks, list):
            return [], 0
        findings: list[LLMFinding] = []
        rejected = 0
        seen: set[str] = set()

        for raw in risks[:12]:
            if not isinstance(raw, dict):
                rejected += 1
                continue
            title = str(raw.get("title") or "").strip()[:80]
            evidence = str(raw.get("evidence_quote") or "").strip().strip("“”\"' ")
            if not title or len(evidence) < 6:
                rejected += 1
                continue
            evidence = evidence[:400]
            try:
                hint = int(raw.get("clause_index")) if raw.get("clause_index") else None
            except (TypeError, ValueError):
                hint = None
            clause = _find_clause_for_quote(evidence, clauses_in_chunk, hint)
            if not clause:
                clause = _find_clause_for_quote(evidence, all_clauses, hint)
            if not clause:
                # 大模型返回的引文无法在原文定位，作为疑似幻觉丢弃。
                rejected += 1
                continue

            fingerprint = _build_fingerprint(title, clause.get("index"), evidence)
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            explanation = str(raw.get("explanation") or "").strip()
            suggestion = str(raw.get("suggestion") or "").strip()
            if not explanation:
                explanation = "该条款在履行或权利分配上存在不确定性，建议结合交易背景进一步核对。"
            if not suggestion:
                suggestion = "建议结合交易目的与双方谈判地位，对该条款作进一步细化并明确可执行的责任边界。"
            findings.append(
                LLMFinding(
                    title=title,
                    category=str(raw.get("category") or "其他风险").strip()[:40],
                    severity=_normalize_severity(raw.get("severity")),
                    evidence=evidence,
                    explanation=explanation[:1200],
                    suggestion=suggestion[:1200],
                    legal_basis=str(raw.get("legal_basis") or "").strip()[:300] or None,
                    confidence=_clamp_confidence(raw.get("confidence"), 0.72),
                    clause_index=clause.get("index"),
                    clause_title=clause.get("title"),
                    fingerprint=fingerprint,
                )
            )
        return findings, rejected

    def _openai_analyze(
        self,
        contract_title: str,
        clauses: list[dict[str, Any]],
        rule_findings: list[dict[str, Any]],
        started: float,
        contract_type: dict[str, Any] | None = None,
    ) -> LLMResult:
        chunks, skipped_chars = _chunk_clauses(clauses, settings.llm_chunk_chars)
        result = LLMResult(
            available=True,
            provider=self.provider,
            model=self.model,
            skipped_chars=skipped_chars,
            is_demo=False,
        )
        if not chunks:
            result.available = False
            result.errors.append("合同文本为空，无法调用大模型。")
            return result

        rule_context = _format_rules(rule_findings)
        contract_type = contract_type or {}
        type_label = str(contract_type.get("label") or "通用商事合同")
        type_guide = {
            "labor": "这是劳动合同，请重点核对劳动合同期限与试用期、试用期工资、社会保险、竞业限制、服务期、工伤责任，以及由劳动者承担违约金的约定是否属于法定例外。",
            "lease": "这是租赁合同，请重点核对租赁期限、租金与押金、维修责任、转租限制、提前退租和房屋返还条件。",
            "cooperation": "这是合作协议，请重点核对出资与利润分配、决策机制、退出与竞业限制、知识产权归属和清算安排。",
            "general": "这是通用商事合同，请结合合同实际交易类型关注权利义务平衡、责任限制、付款验收、知识产权和争议解决。",
        }.get(str(contract_type.get("code") or "general"), "")
        all_findings: list[LLMFinding] = []
        summaries: list[str] = []
        usages: list[dict[str, Any]] = []

        for index, chunk in enumerate(chunks, start=1):
            user_prompt = (
                f"【合同名称】{contract_title or '未命名合同'}\n"
                f"【合同类型】{type_label}\n"
                f"【类型审查重点】{type_guide}\n"
                f"【文本分段】第 {index}/{len(chunks)} 部分\n"
                f"【规则引擎初筛结果】\n{rule_context}\n\n"
                f"【合同条款原文】\n{_clauses_to_prompt(chunk)}\n\n"
                "请严格按指定 JSON 结构输出。只报告证据充分、对合同一方有实际影响的风险。"
            )
            try:
                payload = self._call_model(
                    [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ]
                )
                result.calls += 1
                findings, rejected = self._sanitize_risks(payload, chunk, clauses)
                all_findings.extend(findings)
                result.rejected_findings += rejected
                summary = str(payload.get("summary") or "").strip()
                if summary:
                    summaries.append(summary[:300])
                if isinstance(payload.get("_usage"), dict):
                    usages.append(payload["_usage"])
            except Exception as exc:
                result.calls += 1
                message = str(exc)[:300]
                result.errors.append(f"第 {index}/{len(chunks)} 段分析失败：{message}")
                logger.exception("大模型分段分析失败")

        if len(result.errors) == len(chunks):
            result.available = False
        result.findings = all_findings
        result.summary = " ".join(summaries)[:500]
        result.duration_ms = int((time.monotonic() - started) * 1000)
        if usages:
            result.errors = result.errors[:5]
        return result
