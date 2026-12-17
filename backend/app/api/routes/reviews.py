from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Response
from fastapi.responses import FileResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import CurrentUser, DbSession
from app.api.serializers import report_dict, review_card_dict, review_detail_dict
from app.core.config import settings
from app.models import Contract, Review
from app.schemas.review import RetryResponse, ReviewDetail, ReviewListOut
from app.services.pipeline import reset_review_state, run_review_job
from app.services.storage import remove_file_safely

router = APIRouter(prefix="/reviews", tags=["合同审查"])

VALID_STATUSES = {"queued", "running", "completed", "failed"}
VALID_RISK_LEVELS = {"高风险", "中风险", "低风险"}


def _load_review(db, review_id: int, user_id: int, with_risks: bool = True) -> Review:
    query = (
        select(Review)
        .options(
            joinedload(Review.contract),
            selectinload(Review.report),
        )
        .where(Review.id == review_id, Review.user_id == user_id)
    )
    if with_risks:
        query = query.options(selectinload(Review.risks))
    review = db.scalar(query)
    if review is None:
        raise HTTPException(status_code=404, detail="审查记录不存在或无权访问。")
    return review


@router.get("", response_model=ReviewListOut, summary="审查记录列表")
def list_reviews(
    db: DbSession,
    current_user: CurrentUser,
    page: int = 1,
    page_size: int = 10,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    risk_level: str | None = None,
    keyword: str | None = None,
) -> ReviewListOut:
    page = max(1, page)
    page_size = min(100, max(1, page_size))
    filters = [Review.user_id == current_user.id]
    if status_filter:
        statuses = {item.strip() for item in status_filter.split(",") if item.strip()}
        invalid = statuses - VALID_STATUSES
        if invalid:
            raise HTTPException(status_code=400, detail=f"无效的审查状态：{', '.join(invalid)}")
        filters.append(Review.status.in_(statuses))
    if risk_level:
        if risk_level not in VALID_RISK_LEVELS:
            raise HTTPException(status_code=400, detail="无效的风险等级。")
        filters.append(Review.overall_risk_level == risk_level)
    if keyword and keyword.strip():
        word = keyword.strip()[:80]
        filters.append(
            or_(
                Contract.title.contains(word, autoescape=True),
                Contract.original_filename.contains(word, autoescape=True),
            )
        )

    count_query = select(func.count(Review.id)).join(Contract, Review.contract_id == Contract.id).where(*filters)
    total = db.scalar(count_query) or 0
    reviews = list(
        db.scalars(
            select(Review)
            .join(Contract, Review.contract_id == Contract.id)
            .options(joinedload(Review.contract), selectinload(Review.report))
            .where(*filters)
            .order_by(Review.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).unique()
    )
    return ReviewListOut(
        items=[review_card_dict(item) for item in reviews],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{review_id}", response_model=ReviewDetail, summary="审查结果详情")
def get_review(
    review_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> ReviewDetail:
    review = _load_review(db, review_id, current_user.id, with_risks=True)
    return ReviewDetail.model_validate(review_detail_dict(review))


@router.get("/{review_id}/status", summary="轮询审查进度")
def get_review_status(
    review_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> dict:
    review = _load_review(db, review_id, current_user.id, with_risks=False)
    return {
        "id": review.id,
        "status": review.status,
        "stage": review.stage,
        "progress": review.progress,
        "risk_count": review.risk_count,
        "high_count": review.high_count,
        "overall_risk_level": review.overall_risk_level,
        "error_message": review.error_message,
        "has_report": review.report is not None,
        "finished_at": review.finished_at,
    }


@router.post(
    "/{review_id}/retry",
    response_model=RetryResponse,
    status_code=202,
    summary="重新执行失败的审查",
)
def retry_review(
    review_id: int,
    background_tasks: BackgroundTasks,
    db: DbSession,
    current_user: CurrentUser,
) -> RetryResponse:
    review = _load_review(db, review_id, current_user.id, with_risks=True)
    if review.status in {"queued", "running"}:
        raise HTTPException(status_code=409, detail="审查任务正在进行中，请稍后刷新。")
    if review.status != "failed":
        raise HTTPException(
            status_code=409,
            detail="仅失败的审查可以重试；如需重新分析已完成合同，请在合同列表中发起新审查。",
        )
    for risk in list(review.risks):
        db.delete(risk)
    if review.report:
        remove_file_safely(review.report.file_path)
        db.delete(review.report)
    reset_review_state(review)
    db.commit()
    background_tasks.add_task(run_review_job, review.id)
    return RetryResponse(review_id=review.id, message="审查任务已重新开始。")


@router.get("/{review_id}/report/download", summary="下载 Word 审查报告")
def download_report(
    review_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    review = _load_review(db, review_id, current_user.id, with_risks=False)
    if review.status != "completed":
        raise HTTPException(status_code=409, detail="审查尚未完成，暂无可下载的报告。")
    if review.report is None:
        raise HTTPException(status_code=404, detail="本次审查尚未成功生成报告。")
    report = review.report
    path = Path(report.file_path).resolve()
    report_root = settings.report_path.resolve()
    if report_root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="报告文件不存在，请重新发起审查。")
    return FileResponse(
        path=str(path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=report.file_name,
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/{review_id}/report/meta", summary="获取报告元信息")
def get_report_meta(
    review_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> dict:
    review = _load_review(db, review_id, current_user.id, with_risks=False)
    payload = report_dict(review.report)
    if payload is None:
        raise HTTPException(status_code=404, detail="本次审查尚未生成报告。")
    payload["download_url"] = f"/api/reviews/{review.id}/report/download"
    return payload
