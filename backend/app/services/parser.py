from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:  # PyMuPDF 1.24+ 的新模块名；fitz 仅作为旧版本回退。
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    import fitz  # type: ignore[no-redef]
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.services.clause_parser import normalize_text, segment_clauses

MAX_PDF_PAGES = 300


class ContractParseError(Exception):
    """可直接展示给用户的合同解析异常。"""

    def __init__(self, message: str, code: str = "parse_error") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass
class ParsedContract:
    text: str
    page_count: int
    title_hint: str
    clauses: list[dict[str, Any]] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def char_count(self) -> int:
        return len(self.text)

    @property
    def clause_count(self) -> int:
        return len(self.clauses)


def _extract_pdf(path: Path) -> ParsedContract:
    warnings: list[str] = []
    try:
        document = fitz.open(str(path))
    except Exception as exc:  # pragma: no cover - 依赖底层文件损坏情况
        raise ContractParseError("无法打开该 PDF，文件可能已损坏或被加密。") from exc

    try:
        if document.needs_pass:
            raise ContractParseError("该 PDF 已加密，请先解除密码保护后重新上传。", "encrypted_pdf")
        if document.page_count == 0:
            raise ContractParseError("PDF 中没有可读取的页面。", "empty_pdf")
        if document.page_count > MAX_PDF_PAGES:
            raise ContractParseError(
                f"PDF 共 {document.page_count} 页，超过 {MAX_PDF_PAGES} 页的处理上限。",
                "too_many_pages",
            )

        page_texts: list[str] = []
        empty_pages: list[int] = []
        for page_number, page in enumerate(document, start=1):
            try:
                page_text = page.get_text("text", sort=True)
            except TypeError:  # 兼容旧版本 PyMuPDF
                page_text = page.get_text("text")
            page_text = normalize_text(page_text or "")
            if len(page_text) < 10:
                empty_pages.append(page_number)
            page_texts.append(f"{page_text}\n")
        text = normalize_text("\n".join(page_texts))
        metadata = document.metadata or {}
        title_hint = (metadata.get("title") or "").strip()
    finally:
        document.close()

    if len(text) < 20:
        raise ContractParseError(
            "未识别到可读文字。该 PDF 可能是扫描件，请先使用 OCR 转换为可检索 PDF 后再上传。",
            "scanned_pdf",
        )
    if empty_pages:
        warnings.append(
            f"第 {', '.join(str(item) for item in empty_pages[:10])} 页未提取到文字，可能为图片页。"
        )

    clauses = segment_clauses(text)
    return ParsedContract(
        text=text,
        page_count=len(page_texts),
        title_hint=title_hint,
        clauses=clauses,
        meta={
            "format": "pdf",
            "pages": len(page_texts),
            "empty_pages": empty_pages,
            "warnings": warnings,
            "pdf_title": title_hint,
            "extracted_at": datetime.now(UTC).isoformat(),
        },
    )


def _iter_docx_blocks(document: Any):
    """按正文顺序遍历段落与表格，表格是合同常见的内容载体。"""

    try:
        yield from document.iter_inner_content()
        return
    except AttributeError:  # python-docx < 1.1 的回退方案
        yield from document.paragraphs
        yield from document.tables


def _table_to_text(table: Table) -> str:
    rows: list[str] = []
    for row in table.rows:
        values: list[str] = []
        seen_cells: set[int] = set()
        for cell in row.cells:
            # 合并单元格会重复返回同一个底层单元格，避免重复写入。
            cell_id = id(cell._tc)
            if cell_id in seen_cells:
                continue
            seen_cells.add(cell_id)
            value = " ".join(
                normalize_text(paragraph.text) for paragraph in cell.paragraphs
            ).strip()
            if value:
                values.append(value)
        if values:
            rows.append(" | ".join(values))
    return "\n".join(rows)


def _extract_docx(path: Path) -> ParsedContract:
    warnings: list[str] = []
    try:
        document = Document(str(path))
    except (PackageNotFoundError, ValueError) as exc:
        raise ContractParseError(
            "无法打开该 Word 文件，请确认文件为有效的 .docx 格式。", "invalid_docx"
        ) from exc
    except Exception as exc:  # pragma: no cover
        raise ContractParseError("Word 文件解析失败，请尝试另存为 .docx 后重试。") from exc

    blocks: list[str] = []
    paragraph_count = 0
    table_count = 0
    for block in _iter_docx_blocks(document):
        if isinstance(block, Paragraph):
            paragraph_count += 1
            text = normalize_text(block.text)
            if text.strip():
                blocks.append(text.strip())
        elif isinstance(block, Table):
            table_count += 1
            table_text = _table_to_text(block)
            if table_text.strip():
                blocks.append(table_text.strip())

    text = normalize_text("\n".join(blocks))
    if not text:
        raise ContractParseError(
            "Word 文档中没有可读取的文字，请检查文档内容后重试。", "empty_docx"
        )
    if table_count:
        warnings.append(f"已提取 {table_count} 个表格中的文字内容。")

    try:
        title_hint = (document.core_properties.title or "").strip()
    except Exception:
        title_hint = ""
    page_count = max(1, math.ceil(len(text) / 900))
    clauses = segment_clauses(text)
    return ParsedContract(
        text=text,
        page_count=page_count,
        title_hint=title_hint,
        clauses=clauses,
        meta={
            "format": "docx",
            "paragraphs": paragraph_count,
            "tables": table_count,
            "warnings": warnings,
            "page_count_estimated": True,
            "extracted_at": datetime.now(UTC).isoformat(),
        },
    )


def parse_contract_file(path: Path, file_type: str) -> ParsedContract:
    suffix = file_type.lower().lstrip(".")
    if suffix == "pdf":
        parsed = _extract_pdf(path)
    elif suffix == "docx":
        parsed = _extract_docx(path)
    elif suffix == "doc":
        raise ContractParseError(
            "暂不支持旧版 .doc，请在 Word 中另存为 .docx 后重新上传。",
            "legacy_doc",
        )
    else:
        raise ContractParseError("仅支持 PDF 与 Word (.docx) 格式。", "unsupported_type")

    if parsed.char_count < 20:
        raise ContractParseError("合同文字过少，无法进行有效审查。", "too_short")
    return parsed
