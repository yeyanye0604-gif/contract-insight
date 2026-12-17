from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import CurrentUser, DbSession
from app.api.serializers import contract_dict, review_card_dict
from app.core.config import settings
from app.db.session import database_label
from app.models import Contract, Report, Review, RiskItem
from app.schemas.contract import ContractOut
from app.schemas.dashboard import (
    DashboardOut,
    DashboardStats,
    RiskDistributionItem,
    TrendItem,
)
from app.schemas.review import ReviewCard
from app.services.rule_engine import get_rule_engine

router = APIRouter(prefix="/dashboard", tags=["工作台"])

try:
    from zoneinfo import ZoneInfo

    SHANGHAI = ZoneInfo("Asia/Shanghai")
except Exception:  # pragma: no cover
    SHANGHAI = timezone(timedelta(hours=8))


@router.get("", response_model=DashboardOut, summary="工作台概览")
def get_dashboard(db: DbSession, current_user: CurrentUser) -> DashboardOut:
    user_id = current_user.id

    contracts_count = db.scalar(
        select(func.count(Contract.id)).where(Contract.user_id == user_id)
    ) or 0
    reviews_count = db.scalar(
        select(func.count(Review.id)).where(Review.user_id == user_id)
    ) or 0
    high_risk_reviews = db.scalar(
        select(func.count(Review.id)).where(
            Review.user_id == user_id,
            Review.status == "completed",
            Review.overall_risk_level == "高风险",
        )
    ) or 0
    pending_reviews = db.scalar(
        select(func.count(Review.id)).where(
            Review.user_id == user_id,
            Review.status.in_(["queued", "running"]),
        )
    ) or 0
    reports_count = db.scalar(
        select(func.count(Report.id))
        .join(Review, Report.review_id == Review.id)
        .where(Review.user_id == user_id)
    ) or 0
    average_score = db.scalar(
        select(func.avg(Review.risk_score)).where(
            Review.user_id == user_id,
            Review.status == "completed",
        )
    )
    average_risk_score = round(float(average_score), 1) if average_score is not None else 0.0

    severity_rows = db.execute(
        select(RiskItem.severity, func.count(RiskItem.id))
        .join(Review, RiskItem.review_id == Review.id)
        .where(Review.user_id == user_id, Review.status == "completed")
        .group_by(RiskItem.severity)
    ).all()
    severity_map = {str(row[0]): int(row[1]) for row in severity_rows}
    risk_distribution = [
        RiskDistributionItem(name=label, value=severity_map.get(label, 0))
        for label in ("高风险", "中风险", "低风险")
    ]

    category_rows = db.execute(
        select(RiskItem.category, func.count(RiskItem.id))
        .join(Review, RiskItem.review_id == Review.id)
        .where(Review.user_id == user_id, Review.status == "completed")
        .group_by(RiskItem.category)
        .order_by(func.count(RiskItem.id).desc())
        .limit(6)
    ).all()
    category_distribution = [
        RiskDistributionItem(name=str(row[0]), value=int(row[1])) for row in category_rows
    ]

    today_local = datetime.now(SHANGHAI).date()
    start_local = today_local - timedelta(days=6)
    start_utc = datetime.combine(start_local, datetime.min.time(), tzinfo=SHANGHAI).astimezone(
        UTC
    ).replace(tzinfo=None)
    trend_reviews = list(
        db.scalars(
            select(Review).where(
                Review.user_id == user_id,
                Review.created_at >= start_utc,
            )
        )
    )
    trend: list[TrendItem] = []
    for offset in range(7):
        day = start_local + timedelta(days=offset)
        day_reviews = [
            review
            for review in trend_reviews
            if review.created_at.replace(tzinfo=UTC).astimezone(SHANGHAI).date() == day
        ]
        trend.append(
            TrendItem(
                date=day.isoformat(),
                label=day.strftime("%m/%d"),
                reviews=len(day_reviews),
                high_risk=sum(
                    1 for review in day_reviews if review.overall_risk_level == "高风险"
                ),
            )
        )

    recent_reviews = list(
        db.scalars(
            select(Review)
            .options(joinedload(Review.contract), selectinload(Review.report))
            .where(Review.user_id == user_id)
            .order_by(Review.created_at.desc())
            .limit(5)
        ).unique()
    )
    recent_contracts = list(
        db.scalars(
            select(Contract)
            .options(selectinload(Contract.reviews).selectinload(Review.report))
            .where(Contract.user_id == user_id)
            .order_by(Contract.created_at.desc())
            .limit(5)
        ).unique()
    )

    try:
        rule_engine = get_rule_engine()
        rule_label = f"已启用 · {len(rule_engine.rules)} 条规则 · v{rule_engine.version}"
    except Exception:
        rule_label = "规则库加载异常"

    if settings.llm_provider == "mock":
        llm_label = "离线演示模式（未调用外部模型）"
    elif settings.llm_provider == "disabled":
        llm_label = "未启用"
    else:
        llm_label = f"OpenAI 兼容接口 · {settings.llm_model}"

    return DashboardOut(
        stats=DashboardStats(
            contracts=contracts_count,
            reviews=reviews_count,
            high_risk_reviews=high_risk_reviews,
            reports=reports_count,
            pending_reviews=pending_reviews,
            average_risk_score=average_risk_score,
        ),
        risk_distribution=risk_distribution,
        category_distribution=category_distribution,
        trend=trend,
        recent_reviews=[ReviewCard.model_validate(review_card_dict(item)) for item in recent_reviews],
        recent_contracts=[ContractOut.model_validate(contract_dict(item)) for item in recent_contracts],
        engine={
            "rule": rule_label,
            "llm": llm_label,
            "database": "MySQL" if database_label() == "mysql" else "SQLite（本地模式）",
            "provider": settings.llm_provider,
        },
        demo_mode=settings.llm_provider == "mock",
    )
