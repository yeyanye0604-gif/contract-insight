from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReviewBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    stage: str
    progress: int
    overall_risk_level: str | None = None
    risk_score: int = 0
    risk_count: int = 0
    high_count: int = 0
    created_at: datetime
    finished_at: datetime | None = None


class ContractOut(BaseModel):
    id: int
    title: str
    original_filename: str
    file_type: str
    file_size: int
    page_count: int
    char_count: int
    clause_count: int
    sha256: str
    created_at: datetime
    review_count: int = 0
    latest_review: ReviewBrief | None = None


class ContractListOut(BaseModel):
    items: list[ContractOut]
    total: int
    page: int
    page_size: int


class UploadResponse(BaseModel):
    contract: ContractOut
    review_id: int
    message: str
