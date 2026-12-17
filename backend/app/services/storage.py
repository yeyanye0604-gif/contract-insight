from __future__ import annotations

import hashlib
import io
import re
import unicodedata
import uuid
import zipfile
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"
OLE_MAGIC = b"\xd0\xcf\x11\xe0"


class UploadValidationError(Exception):
    def __init__(self, message: str, code: str = "invalid_upload") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


def sanitize_filename(filename: str | None) -> str:
    name = unicodedata.normalize("NFKC", Path(filename or "contract").name)
    name = re.sub(r"[\x00-\x1f<>:\"/\\|?*]", "_", name).strip(" .")
    if not name:
        name = "contract"
    if len(name) > 180:
        stem = Path(name).stem[:140]
        suffix = Path(name).suffix[:10]
        name = f"{stem}{suffix}"
    return name


def validate_and_save_upload(file: UploadFile, data: bytes) -> tuple[Path, str, str]:
    """校验扩展名与文件头，保存文件并返回路径、类型、SHA-256。"""

    original_name = sanitize_filename(file.filename)
    suffix = Path(original_name).suffix.lower().lstrip(".")
    allowed = settings.allowed_extension_set
    if f".{suffix}" not in allowed:
        if suffix == "doc":
            raise UploadValidationError(
                "暂不支持旧版 .doc，请在 Word 中另存为 .docx 后上传。", "legacy_doc"
            )
        raise UploadValidationError(
            "仅支持 PDF（.pdf）与 Word（.docx）格式。", "unsupported_type"
        )

    if not data:
        raise UploadValidationError("上传的文件为空，请重新选择。", "empty_file")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise UploadValidationError(
            f"文件大小超过 {settings.max_upload_mb} MB 限制。", "file_too_large"
        )

    if suffix == "pdf" and not data.startswith(PDF_MAGIC):
        raise UploadValidationError("文件内容不是有效的 PDF。", "invalid_pdf")
    if suffix == "docx":
        if data.startswith(OLE_MAGIC):
            raise UploadValidationError(
                "检测到旧版 Word 文件，请另存为 .docx 后上传。", "legacy_doc"
            )
        if not data.startswith(ZIP_MAGIC):
            raise UploadValidationError("文件内容不是有效的 .docx 文档。", "invalid_docx")
        _validate_docx_archive(data)

    settings.upload_path.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{suffix}"
    target = settings.upload_path / stored_name
    target.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    return target, suffix, digest


def _validate_docx_archive(data: bytes) -> None:
    """校验 Word 压缩包结构，并限制解压体积，避免压缩炸弹。"""

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 10_000:
                raise UploadValidationError("Word 文件内部条目过多，已拒绝处理。", "invalid_docx")
            total_uncompressed = sum(entry.file_size for entry in entries)
            if total_uncompressed > 200 * 1024 * 1024:
                raise UploadValidationError(
                    "Word 文件解压后的体积超过 200 MB 安全限制。", "invalid_docx"
                )
            if "word/document.xml" not in archive.namelist():
                raise UploadValidationError(
                    "文件缺少 Word 正文结构，可能不是有效的 .docx。", "invalid_docx"
                )
    except zipfile.BadZipFile as exc:
        raise UploadValidationError("文件压缩结构损坏，无法读取 .docx。", "invalid_docx") from exc


def get_extension(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip(".")


def remove_file_safely(path_value: str | Path | None) -> None:
    if not path_value:
        return
    path = Path(path_value)
    try:
        resolved = path.resolve()
    except OSError:
        return
    allowed_roots = (settings.upload_path, settings.report_path)
    if not any(root == resolved or root in resolved.parents for root in allowed_roots):
        return
    if resolved.is_file():
        resolved.unlink(missing_ok=True)
