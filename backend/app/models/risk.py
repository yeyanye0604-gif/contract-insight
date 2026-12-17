from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.review import Review


class RiskItem(TimestampMixin, Base):
    __tablename__ = "risk_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rule_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="规则引擎")
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    clause_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clause_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    suggestion: Mapped[str] = mapped_column(Text, nullable=False)
    legal_basis: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fingerprint: Mapped[str | None] = mapped_column(String(120), nullable=True)

    review: Mapped[Review] = relationship(back_populates="risks")
