from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ContractBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    original_filename: str
    file_type: str
    file_size: int
    page_count: int
    char_count: int
    clause_count: int
    created_at: datetime


class RiskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_id: str | None = None
    source: str
    category: str
    title: str
    severity: str
    evidence: str
    clause_index: int | None = None
    clause_title: str | None = None
    explanation: str
    suggestion: str
    legal_basis: str | None = None
    confidence: float
    sort_order: int


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_name: str
    file_size: int
    report_format: str
    generated_at: datetime


class ReviewCard(BaseModel):
    id: int
    contract: ContractBrief
    status: str
    stage: str
    progress: int
    overall_risk_level: str | None = None
    risk_score: int
    risk_count: int
    high_count: int
    medium_count: int
    low_count: int
    engine_mode: str | None = None
    has_report: bool = False
    created_at: datetime
    finished_at: datetime | None = None


class ReviewDetail(ReviewCard):
    summary: str | None = None
    rule_hit_count: int = 0
    llm_hit_count: int = 0
    error_message: str | None = None
    started_at: datetime | None = None
    elapsed_ms: int | None = None
    clauses: list[dict[str, Any]] = []
    risks: list[RiskOut] = []
    report: ReportOut | None = None
    analysis_meta: dict[str, Any] | None = None


class ReviewListOut(BaseModel):
    items: list[ReviewCard]
    total: int
    page: int
    page_size: int


class RetryResponse(BaseModel):
    review_id: int
    message: str
