from __future__ import annotations

from typing import Any

from app.models import Contract, Review, RiskItem


def _latest_review(contract: Contract) -> Review | None:
    reviews = list(contract.reviews) if contract.reviews is not None else []
    if not reviews:
        return None
    return sorted(reviews, key=lambda item: item.created_at, reverse=True)[0]


def review_brief_dict(review: Review) -> dict[str, Any]:
    return {
        "id": review.id,
        "status": review.status,
        "stage": review.stage,
        "progress": review.progress,
        "overall_risk_level": review.overall_risk_level,
        "risk_score": review.risk_score,
        "risk_count": review.risk_count,
        "high_count": review.high_count,
        "created_at": review.created_at,
        "finished_at": review.finished_at,
    }


def contract_dict(contract: Contract) -> dict[str, Any]:
    latest = _latest_review(contract)
    return {
        "id": contract.id,
        "title": contract.title,
        "original_filename": contract.original_filename,
        "file_type": contract.file_type,
        "file_size": contract.file_size,
        "page_count": contract.page_count,
        "char_count": contract.char_count,
        "clause_count": contract.clause_count,
        "sha256": contract.sha256,
        "created_at": contract.created_at,
        "review_count": len(contract.reviews) if contract.reviews is not None else 0,
        "latest_review": review_brief_dict(latest) if latest else None,
    }


def contract_brief_dict(contract: Contract) -> dict[str, Any]:
    return {
        "id": contract.id,
        "title": contract.title,
        "original_filename": contract.original_filename,
        "file_type": contract.file_type,
        "file_size": contract.file_size,
        "page_count": contract.page_count,
        "char_count": contract.char_count,
        "clause_count": contract.clause_count,
        "created_at": contract.created_at,
    }


def review_card_dict(review: Review) -> dict[str, Any]:
    return {
        "id": review.id,
        "contract": contract_brief_dict(review.contract),
        "status": review.status,
        "stage": review.stage,
        "progress": review.progress,
        "overall_risk_level": review.overall_risk_level,
        "risk_score": review.risk_score,
        "risk_count": review.risk_count,
        "high_count": review.high_count,
        "medium_count": review.medium_count,
        "low_count": review.low_count,
        "engine_mode": review.engine_mode,
        "has_report": review.report is not None,
        "created_at": review.created_at,
        "finished_at": review.finished_at,
    }


def risk_dict(risk: RiskItem) -> dict[str, Any]:
    return {
        "id": risk.id,
        "rule_id": risk.rule_id,
        "source": risk.source,
        "category": risk.category,
        "title": risk.title,
        "severity": risk.severity,
        "evidence": risk.evidence,
        "clause_index": risk.clause_index,
        "clause_title": risk.clause_title,
        "explanation": risk.explanation,
        "suggestion": risk.suggestion,
        "legal_basis": risk.legal_basis,
        "confidence": risk.confidence,
        "sort_order": risk.sort_order,
    }


def report_dict(report) -> dict[str, Any] | None:
    if report is None:
        return None
    return {
        "id": report.id,
        "file_name": report.file_name,
        "file_size": report.file_size,
        "report_format": report.report_format,
        "generated_at": report.generated_at,
    }


def review_detail_dict(review: Review) -> dict[str, Any]:
    payload = review_card_dict(review)
    risks = sorted(
        review.risks,
        key=lambda item: (item.sort_order, item.id),
    )
    payload.update(
        {
            "summary": review.summary,
            "rule_hit_count": review.rule_hit_count,
            "llm_hit_count": review.llm_hit_count,
            "error_message": review.error_message,
            "started_at": review.started_at,
            "elapsed_ms": review.elapsed_ms,
            "clauses": review.clauses or [],
            "risks": [risk_dict(item) for item in risks] if review.status == "completed" else [],
            "report": report_dict(review.report),
            "analysis_meta": review.analysis_meta,
        }
    )
    return payload
