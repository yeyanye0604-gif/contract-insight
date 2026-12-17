from __future__ import annotations

import logging
from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload
from starlette.concurrency import run_in_threadpool

from app.api.deps import CurrentUser, DbSession
from app.api.serializers import contract_dict, review_brief_dict
from app.core.config import settings
from app.models import Contract, Review
from app.schemas.contract import ContractListOut, ContractOut, UploadResponse
from app.schemas.review import RetryResponse
from app.services.clause_parser import segment_clauses
from app.services.contract_types import ALLOWED_SELECTIONS, resolve_contract_type
from app.services.parser import ContractParseError, parse_contract_file
from app.services.pipeline import run_review_job
from app.services.storage import (
    UploadValidationError,
    remove_file_safely,
    sanitize_filename,
    validate_and_save_upload,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/contracts", tags=["合同文件"])


def _load_contract(db, contract_id: int, user_id: int) -> Contract:
    contract = db.scalar(
        select(Contract)
        .options(
            selectinload(Contract.reviews).selectinload(Review.report),
        )
        .where(Contract.id == contract_id, Contract.user_id == user_id)
    )
    if contract is None:
        raise HTTPException(status_code=404, detail="合同不存在或无权访问。")
    return contract


@router.post(
    "",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="上传 PDF / Word 合同并创建审查任务",
)
async def upload_contract(
    background_tasks: BackgroundTasks,
    db: DbSession,
    current_user: CurrentUser,
    file: Annotated[UploadFile, File(description="PDF 或 .docx 合同文件")],
    title: Annotated[str | None, Form(description="自定义合同名称，留空则使用文件名")] = None,
    contract_type: Annotated[
        str | None,
        Form(description="合同类型：auto / general / labor / lease / cooperation"),
    ] = None,
) -> UploadResponse:
    selection = (contract_type or "auto").strip().lower()
    if selection not in ALLOWED_SELECTIONS:
        raise HTTPException(status_code=400, detail="不支持的合同类型选项。")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    try:
        data = await file.read(max_bytes + 1)
    finally:
        await file.close()

    stored_path: Path | None = None
    try:
        stored_path, file_type, digest = await run_in_threadpool(
            validate_and_save_upload, file, data
        )
        parsed = await run_in_threadpool(parse_contract_file, stored_path, file_type)
    except UploadValidationError as exc:
        if stored_path:
            remove_file_safely(stored_path)
        code = 413 if exc.code == "file_too_large" else (
            415 if exc.code in {"legacy_doc", "unsupported_type"} else 400
        )
        raise HTTPException(status_code=code, detail=exc.message) from exc
    except ContractParseError as exc:
        if stored_path:
            remove_file_safely(stored_path)
        raise HTTPException(status_code=422, detail=exc.message) from exc
    except Exception as exc:
        if stored_path:
            remove_file_safely(stored_path)
        logger.exception("上传处理失败")
        raise HTTPException(status_code=500, detail="合同处理失败，请稍后重试。") from exc

    original_filename = sanitize_filename(file.filename)
    display_title = (title or "").strip()[:120]
    if not display_title:
        display_title = Path(original_filename).stem.strip()[:120] or "未命名合同"

    parse_meta = dict(parsed.meta)
    parse_meta["sha256"] = digest
    parse_meta["file_size"] = len(data)
    parse_meta["contract_type"] = resolve_contract_type(
        selection, parsed.text, display_title
    )
    contract = Contract(
        user_id=current_user.id,
        title=display_title,
        original_filename=original_filename,
        stored_path=str(stored_path),
        file_type=file_type,
        file_size=len(data),
        sha256=digest,
        page_count=parsed.page_count,
        char_count=parsed.char_count,
        clause_count=parsed.clause_count,
        extracted_text=parsed.text,
        parse_meta=parse_meta,
    )
    review = Review(
        user_id=current_user.id,
        status="queued",
        stage="等待审查",
        progress=3,
        clauses=parsed.clauses,
    )
    try:
        contract.reviews.append(review)
        db.add(contract)
        db.commit()
        db.refresh(contract)
        db.refresh(review)
    except Exception as exc:
        db.rollback()
        remove_file_safely(stored_path)
        logger.exception("保存合同失败")
        raise HTTPException(status_code=500, detail="合同保存失败，请稍后重试。") from exc

    background_tasks.add_task(run_review_job, review.id)
    contract_payload = contract_dict(contract)
    contract_payload["review_count"] = 1
    contract_payload["latest_review"] = review_brief_dict(review)
    return UploadResponse(
        contract=ContractOut.model_validate(contract_payload),
        review_id=review.id,
        message="合同已解析，审查任务已开始。",
    )


@router.get("", response_model=ContractListOut, summary="合同列表")
def list_contracts(
    db: DbSession,
    current_user: CurrentUser,
    page: int = 1,
    page_size: int = 10,
    keyword: str | None = None,
) -> ContractListOut:
    page = max(1, page)
    page_size = min(100, max(1, page_size))
    filters = [Contract.user_id == current_user.id]
    if keyword and keyword.strip():
        word = keyword.strip()[:80]
        filters.append(
            or_(
                Contract.title.contains(word, autoescape=True),
                Contract.original_filename.contains(word, autoescape=True),
            )
        )

    total = db.scalar(select(func.count(Contract.id)).where(*filters)) or 0
    contracts = list(
        db.scalars(
            select(Contract)
            .options(selectinload(Contract.reviews).selectinload(Review.report))
            .where(*filters)
            .order_by(Contract.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).unique()
    )
    return ContractListOut(
        items=[ContractOut.model_validate(contract_dict(item)) for item in contracts],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{contract_id}", response_model=ContractOut, summary="合同详情")
def get_contract(
    contract_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> ContractOut:
    contract = _load_contract(db, contract_id, current_user.id)
    return ContractOut.model_validate(contract_dict(contract))


@router.delete("/{contract_id}", status_code=204, summary="删除合同及其审查记录")
def delete_contract(
    contract_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    contract = _load_contract(db, contract_id, current_user.id)
    active = next(
        (review for review in contract.reviews if review.status in {"queued", "running"}),
        None,
    )
    if active:
        raise HTTPException(status_code=409, detail="该合同正在审查中，暂时无法删除。")
    report_paths = [
        review.report.file_path
        for review in contract.reviews
        if review.report is not None
    ]
    stored_path = contract.stored_path
    db.delete(contract)
    db.commit()
    remove_file_safely(stored_path)
    for path in report_paths:
        remove_file_safely(path)
    return Response(status_code=204)


@router.post(
    "/{contract_id}/reviews",
    response_model=RetryResponse,
    status_code=201,
    summary="对已有合同发起一次新的审查",
)
def create_review_for_contract(
    contract_id: int,
    background_tasks: BackgroundTasks,
    db: DbSession,
    current_user: CurrentUser,
) -> RetryResponse:
    contract = _load_contract(db, contract_id, current_user.id)
    active = db.scalar(
        select(Review).where(
            Review.contract_id == contract.id,
            Review.status.in_(["queued", "running"]),
        )
    )
    if active:
        raise HTTPException(status_code=409, detail="该合同已有审查任务正在进行，请稍后刷新。")
    clauses = segment_clauses(contract.extracted_text)
    review = Review(
        contract_id=contract.id,
        user_id=current_user.id,
        status="queued",
        stage="等待审查",
        progress=3,
        clauses=clauses,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    background_tasks.add_task(run_review_job, review.id)
    return RetryResponse(review_id=review.id, message="新的审查任务已开始。")
