from __future__ import annotations

TYPE_LABELS: dict[str, str] = {
    "general": "通用商事合同",
    "labor": "劳动合同",
    "lease": "租赁合同",
    "cooperation": "合作协议",
}
ALLOWED_SELECTIONS = {"auto", "general", "labor", "lease", "cooperation"}

# 关键词及权重：命中标题/正文后按加权分数识别合同类型。
_TYPE_KEYWORDS: dict[str, list[tuple[str, float]]] = {
    "labor": [
        ("劳动合同", 6.0),
        ("用人单位", 3.0),
        ("劳动者", 4.0),
        ("试用期", 3.0),
        ("社会保险", 2.5),
        ("劳动报酬", 3.0),
        ("解除劳动合同", 4.0),
        ("经济补偿", 2.0),
        ("竞业限制", 2.0),
        ("工伤", 2.5),
        ("员工手册", 2.0),
    ],
    "lease": [
        ("租赁合同", 6.0),
        ("房屋租赁", 4.0),
        ("出租方", 3.0),
        ("出租人", 3.0),
        ("承租方", 3.0),
        ("承租人", 3.0),
        ("租金", 2.5),
        ("租赁期限", 3.0),
        ("押金", 2.0),
        ("租赁物", 3.0),
        ("物业管理", 1.5),
    ],
    "cooperation": [
        ("合作协议", 5.0),
        ("战略合作", 3.0),
        ("合伙人", 3.0),
        ("合伙企业", 4.0),
        ("利润分配", 2.5),
        ("出资", 2.0),
        ("合作期限", 2.5),
        ("项目合作", 3.0),
    ],
}
_TYPE_THRESHOLD = {"labor": 7.0, "lease": 7.0, "cooperation": 6.0}


def detect_contract_type(text: str, title: str | None = None) -> str:
    """根据标题和正文关键词自动识别合同类型，无法判断时回退为通用商事合同。"""

    haystack = f"{title or ''}\n{text or ''}"
    scores: dict[str, float] = {}
    for code, entries in _TYPE_KEYWORDS.items():
        score = 0.0
        for keyword, weight in entries:
            count = haystack.count(keyword)
            if count:
                score += weight + min(count - 1, 2) * 0.5
        scores[code] = score

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    top_code, top_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0
    if top_score >= _TYPE_THRESHOLD[top_code] and top_score >= second_score * 1.2:
        return top_code
    return "general"


def resolve_contract_type(
    selected: str | None, text: str, title: str | None = None
) -> dict[str, str]:
    """解析用户选择或自动识别的合同类型，返回可序列化结果。"""

    selection = (selected or "auto").strip().lower()
    if selection not in ALLOWED_SELECTIONS:
        selection = "auto"
    if selection == "auto":
        code = detect_contract_type(text, title)
        source = "auto"
    else:
        code = selection
        source = "manual"
    return {
        "code": code,
        "label": TYPE_LABELS[code],
        "selected": selection,
        "source": source,
    }


def normalize_selected_type(value: str | None) -> str:
    """校验上传表单中的合同类型，非法值回退为 auto。"""

    selection = (value or "auto").strip().lower()
    if selection not in ALLOWED_SELECTIONS:
        return "auto"
    return selection
