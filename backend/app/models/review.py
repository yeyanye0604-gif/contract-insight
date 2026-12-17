from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.contract import Contract
    from app.models.report import Report
    from app.models.risk import RiskItem
    from app.models.user import User


class Review(TimestampMixin, Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    contract_id: Mapped[int] = mapped_column(
        ForeignKey("contracts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    stage: Mapped[str] = mapped_column(String(50), default="等待审查")
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    overall_risk_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    risk_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    engine_mode: Mapped[str | None] = mapped_column(String(100), nullable=True)
    rule_hit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    llm_hit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    risk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    high_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    medium_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    low_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    elapsed_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clauses: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    analysis_meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    contract: Mapped[Contract] = relationship(back_populates="reviews")
    user: Mapped[User] = relationship(back_populates="reviews")
    risks: Mapped[list[RiskItem]] = relationship(
        back_populates="review",
        cascade="all, delete-orphan",
        order_by="RiskItem.sort_order",
    )
    report: Mapped[Report | None] = relationship(
        back_populates="review", cascade="all, delete-orphan", uselist=False
    )
