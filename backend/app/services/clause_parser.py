from __future__ import annotations

import re
from typing import Any

# 行首条款编号：第一条、一、1.、（一）等。仅在每行起始处识别，降低误判。
_HEADING_RE = re.compile(
    r"(?m)^[ \t　]*(?P<token>"
    r"第[一二三四五六七八九十百千万零〇两0-9]{1,12}[编章节条款项]"
    r"|[一二三四五六七八九十]{1,3}[、.．]"
    r"|[0-9]{1,2}(?:[.．][0-9]{1,3}){0,3}[、.．]"
    r"|[（(][一二三四五六七八九十0-9]{1,3}[）)])"
)
_SENTENCE_END_RE = re.compile(r"[。！？；]")
_MAX_CLAUSE_CHARS = 3_500


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ").replace("\u3000", " ")
    text = "".join(
        char
        for char in text
        if char in ("\n", "\t") or ord(char) >= 32
    )
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned: list[str] = []
    for line in lines:
        if not line:
            if cleaned and cleaned[-1] != "":
                cleaned.append("")
            continue
        cleaned.append(line)
    return "\n".join(cleaned).strip()


def _derive_title(segment: str, token: str, index: int) -> tuple[str, str]:
    """从条款片段中分离标题与正文，去掉正文里重复的条款编号。"""

    first_line = segment.split("\n", 1)[0].strip()
    rest_after_token = first_line[len(token) :].strip(" ：:　")
    title = f"{token} {rest_after_token}"[:80].strip()

    # 第一行很像短标题时，把标题下的整段正文作为内容。
    if rest_after_token and len(rest_after_token) <= 40 and not _SENTENCE_END_RE.search(rest_after_token):
        remaining = segment.split("\n", 1)[1].strip() if "\n" in segment else ""
        content = remaining or rest_after_token
    elif rest_after_token:
        content = segment[len(token) :].strip(" ：:　")
    else:
        content = segment[len(token) :].strip(" ：:　") or segment

    return title or f"第 {index} 条", content or segment


def _split_long_paragraph(paragraph: str, max_chars: int = _MAX_CLAUSE_CHARS) -> list[str]:
    if len(paragraph) <= max_chars:
        return [paragraph]

    chunks: list[str] = []
    rest = paragraph
    while len(rest) > max_chars:
        window = rest[:max_chars]
        cut = max(
            window.rfind("。"),
            window.rfind("；"),
            window.rfind("\n"),
            window.rfind("，"),
        )
        if cut < int(max_chars * 0.55):
            cut = max_chars
        else:
            cut += 1
        chunks.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    if rest:
        chunks.append(rest)
    return [item for item in chunks if item]


def segment_clauses(text: str) -> list[dict[str, Any]]:
    """将合同文本切分为便于展示和引用的条款。

    优先按显式条款编号切分；没有编号时按自然段落合并，单段过长时继续拆分。
    """

    normalized = normalize_text(text)
    if not normalized:
        return []

    matches = list(_HEADING_RE.finditer(normalized))
    clauses: list[dict[str, Any]] = []

    if len(matches) >= 2:
        preamble = normalized[: matches[0].start()].strip()
        if preamble:
            clean_preamble = re.sub(r"\n{2,}", "\n", preamble)
            clauses.append(
                {
                    "index": 1,
                    "title": "合同首部",
                    "content": clean_preamble,
                }
            )
        for position, match in enumerate(matches):
            start = match.start()
            end = matches[position + 1].start() if position + 1 < len(matches) else len(normalized)
            segment = normalized[start:end].strip()
            if not segment:
                continue
            token = match.group("token")
            title, content = _derive_title(segment, token, len(clauses) + 1)
            for part_index, part in enumerate(_split_long_paragraph(content)):
                clauses.append(
                    {
                        "index": len(clauses) + 1,
                        "title": title if part_index == 0 else f"{title}（续）",
                        "content": part,
                    }
                )
        # 较长文本中编号密集但几乎没有正文，可能只是目录，退回段落切分。
        # 短文本（如合同摘要或测试样例）不适用该判断。
        if len(normalized) > 300 and sum(len(item["content"]) for item in clauses) < 80:
            clauses = []
    else:
        paragraphs = [item.strip() for item in re.split(r"\n{2,}|\n", normalized) if item.strip()]
        # 合并过短的自然段，避免把 PDF 的换行切得过碎。
        merged: list[str] = []
        buffer = ""
        for paragraph in paragraphs:
            candidate = f"{buffer}\n{paragraph}".strip() if buffer else paragraph
            if buffer and len(candidate) > 1_200:
                merged.append(buffer)
                buffer = paragraph
            elif not buffer:
                buffer = paragraph
            else:
                buffer = candidate
            if len(buffer) >= 400 and _SENTENCE_END_RE.search(paragraph[-1:]):
                merged.append(buffer)
                buffer = ""
        if buffer:
            merged.append(buffer)
        for paragraph in merged:
            for part in _split_long_paragraph(paragraph):
                clauses.append(
                    {
                        "index": len(clauses) + 1,
                        "title": f"第 {len(clauses) + 1} 段",
                        "content": part,
                    }
                )

    # 控制条款数量，防止超长文件的 JSON 无限制膨胀。
    if len(clauses) > 200:
        step = len(clauses) / 200
        sampled = [clauses[min(int(i * step), len(clauses) - 1)] for i in range(200)]
        for idx, clause in enumerate(sampled, start=1):
            clause["index"] = idx
        clauses = sampled

    return clauses
