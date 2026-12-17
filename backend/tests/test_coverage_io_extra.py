from __future__ import annotations

import io
import zipfile

import pymupdf
import pytest
from docx import Document

from app.core.config import settings
from app.services import glossary as glossary_module
from app.services import storage
from app.services.clause_parser import _derive_title, _split_long_paragraph, segment_clauses
from app.services.contract_types import normalize_selected_type
from app.services.parser import ContractParseError, parse_contract_file
from app.services.storage import (
    UploadValidationError,
    get_extension,
    remove_file_safely,
    sanitize_filename,
    validate_and_save_upload,
)


class FileStub:
    def __init__(self, filename: str) -> None:
        self.filename = filename


def test_sanitize_filename_edge_cases() -> None:
    assert sanitize_filename("...") == "contract"
    long_name = "a" * 220 + ".docx"
    assert len(sanitize_filename(long_name)) <= 180
    assert sanitize_filename("a<b>.docx") == "a_b_.docx"


def test_validate_and_save_upload_rejects_invalid_inputs(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "report_dir", str(tmp_path / "reports"))
    monkeypatch.setattr(settings, "max_upload_mb", 1)

    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("legacy.doc"), b"data")
    assert exc.value.code == "legacy_doc"

    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("note.txt"), b"data")
    assert exc.value.code == "unsupported_type"

    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("empty.pdf"), b"")
    assert exc.value.code == "empty_file"

    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("bad.pdf"), b"not a pdf")
    assert exc.value.code == "invalid_pdf"

    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("old.docx"), storage.OLE_MAGIC + b"old")
    assert exc.value.code == "legacy_doc"

    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("fake.docx"), b"plain")
    assert exc.value.code == "invalid_docx"

    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("broken.docx"), b"PK\x03\x04broken")
    assert exc.value.code == "invalid_docx"

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("dummy.txt", "x")
    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("missing.docx"), buffer.getvalue())
    assert exc.value.code == "invalid_docx"


def test_validate_upload_size_limit(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "report_dir", str(tmp_path / "reports"))
    monkeypatch.setattr(settings, "max_upload_mb", 0)
    with pytest.raises(UploadValidationError) as exc:
        validate_and_save_upload(FileStub("big.pdf"), b"%PDF-1.4 x")
    assert exc.value.code == "file_too_large"


def test_filename_helpers_and_safe_removal(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "report_dir", str(tmp_path / "reports"))
    assert get_extension("CONTRACT.PDF") == "pdf"
    remove_file_safely(None)
    outside = tmp_path / "outside.txt"
    outside.write_text("keep", encoding="utf-8")
    remove_file_safely(outside)
    assert outside.exists()


def test_parse_contract_file_rejects_bad_and_short_documents(tmp_path) -> None:
    with pytest.raises(ContractParseError, match="仅支持 PDF"):
        parse_contract_file(tmp_path / "x.txt", "txt")

    empty_docx = tmp_path / "empty.docx"
    Document().save(empty_docx)
    with pytest.raises(ContractParseError, match="没有可读取的文字"):
        parse_contract_file(empty_docx, "docx")

    invalid_docx = tmp_path / "invalid.docx"
    invalid_docx.write_bytes(b"not a docx")
    with pytest.raises(ContractParseError, match="有效的 .docx"):
        parse_contract_file(invalid_docx, "docx")

    short_docx = tmp_path / "short.docx"
    doc = Document()
    doc.add_paragraph("很短")
    doc.save(short_docx)
    with pytest.raises(ContractParseError, match="文字过少"):
        parse_contract_file(short_docx, "docx")


def test_parse_pdf_with_blank_page_and_metadata(tmp_path) -> None:
    path = tmp_path / "mixed.pdf"
    doc = pymupdf.open()
    doc.new_page()
    page = doc.new_page()
    page.insert_text((72, 72), "This is a readable contract with enough text for review.")
    doc.set_metadata({"title": "Sample contract"})
    doc.save(path)
    doc.close()

    parsed = parse_contract_file(path, "pdf")
    assert parsed.page_count == 2
    assert parsed.meta["empty_pages"] == [1]
    assert parsed.meta["warnings"]
    assert parsed.title_hint == "Sample contract"

    blank = tmp_path / "blank.pdf"
    doc = pymupdf.open()
    doc.new_page()
    doc.save(blank)
    doc.close()
    with pytest.raises(ContractParseError, match="扫描件"):
        parse_contract_file(blank, "pdf")


def test_clause_parser_edge_branches(monkeypatch) -> None:
    assert segment_clauses("") == []
    assert _derive_title("第一条", "第一条", 1)[1] == "第一条"
    assert len(_split_long_paragraph("x" * 30, max_chars=10)) >= 3
    assert len(_split_long_paragraph("abcdefg。hijklmnopqrst", max_chars=10)) >= 2

    text = "甲" * 650 + "。\n\n" + "乙" * 650 + "。"
    clauses = segment_clauses(text)
    assert clauses
    assert all(item["title"].startswith("第 ") for item in clauses)

    many = "\n".join(f"第{i}条 内容{i}" for i in range(1, 251))
    result = segment_clauses(many)
    assert len(result) == 200
    assert [item["index"] for item in result] == list(range(1, 201))


def test_contract_type_normalization() -> None:
    assert normalize_selected_type("labor") == "labor"
    assert normalize_selected_type(" Lease ") == "lease"
    assert normalize_selected_type("unknown") == "auto"
    assert normalize_selected_type(None) == "auto"


def test_glossary_loader_and_context_helpers(monkeypatch, tmp_path) -> None:
    missing = tmp_path / "missing.json"
    monkeypatch.setattr(glossary_module, "_GLOSSARY_FILE", missing)
    assert glossary_module._load_glossary()["version"] == "unknown"
    invalid = tmp_path / "invalid.json"
    invalid.write_text("not json", encoding="utf-8")
    monkeypatch.setattr(glossary_module, "_GLOSSARY_FILE", invalid)
    assert glossary_module._load_glossary()["terms"] == []
    assert glossary_module._pick_context("abc", "zzz") == ""
    assert "甲" in glossary_module._pick_context("甲\n乙\n丙", "甲\n乙")
    assert glossary_module.get_glossary_version()
