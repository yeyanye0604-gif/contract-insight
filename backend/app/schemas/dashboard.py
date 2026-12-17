from __future__ import annotations

from pydantic import BaseModel

from app.schemas.contract import ContractOut
from app.schemas.review import ReviewCard


class DashboardStats(BaseModel):
    contracts: int
    reviews: int
    high_risk_reviews: int
    reports: int
    pending_reviews: int
    average_risk_score: float


class RiskDistributionItem(BaseModel):
    name: str
    value: int


class TrendItem(BaseModel):
    date: str
    label: str
    reviews: int
    high_risk: int


class DashboardOut(BaseModel):
    stats: DashboardStats
    risk_distribution: list[RiskDistributionItem]
    category_distribution: list[RiskDistributionItem]
    trend: list[TrendItem]
    recent_reviews: list[ReviewCard]
    recent_contracts: list[ContractOut]
    engine: dict[str, str]
    demo_mode: bool
