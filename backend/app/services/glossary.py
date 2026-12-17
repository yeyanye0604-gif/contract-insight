from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.config import settings

_GLOSSARY_FILE = Path(settings.rules_file).with_name("legal_glossary.json")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？；])|\n+")


def _load_glossary() -> dict[str, Any]:
    try:
        payload = json.loads(_GLOSSARY_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"version": "unknown", "terms": []}
    except json.JSONDecodeError:
        return {"version": "unknown", "terms": []}
    return payload


_GLOSSARY = _load_glossary()


def glossary_version() -> str:
    return str(_GLOSSARY.get("version", "unknown"))


def _pick_context(text: str, keyword: str) -> str:
    sentences = [
        item.strip()
        for item in _SENTENCE_SPLIT_RE.split(text)
        if item and item.strip()
    ]
    for sentence in sentences:
        if keyword in sentence:
            return sentence[:240] + ("…" if len(sentence) > 240 else "")
    position = text.find(keyword)
    if position < 0:
        return ""
    start = max(0, position - 50)
    snippet = text[start : position + 170].strip()
    return snippet + ("…" if position + 170 < len(text) else "")


def build_glossary(
    clauses: list[dict[str, Any]], limit: int = 24
) -> list[dict[str, Any]]:
    """从合同条款中查找法律术语，返回带通俗解释和原文语境的术语列表。"""

    results: list[tuple[int, int, dict[str, Any]]] = []
    seen: set[str] = set()

    for clause in clauses:
        content = str(clause.get("content") or "")
        title = str(clause.get("title") or "")
        full_text = f"{title}\n{content}"
        for entry in _GLOSSARY.get("terms", []):
            term = str(entry.get("term") or "").strip()
            if not term or term in seen:
                continue
            aliases = [term, *[str(item) for item in entry.get("aliases", [])]]
            for alias in aliases:
                position = full_text.find(alias)
                if position < 0:
                    continue
                context = _pick_context(content, alias) or _pick_context(
                    full_text, alias
                )
                results.append(
                    (
                        int(clause.get("index") or 0),
                        position,
                        {
                            "term": term,
                            "category": str(entry.get("category") or "合同术语"),
                            "explanation": str(entry.get("explanation") or ""),
                            "scope": str(entry.get("scope") or ""),
                            "clause_index": clause.get("index"),
                            "clause_title": title or None,
                            "context": context,
                        },
                    )
                )
                seen.add(term)
                break

    results.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in results[:limit]]


@lru_cache
def get_glossary_version() -> str:
    return glossary_version()
