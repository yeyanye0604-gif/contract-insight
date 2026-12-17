from __future__ import annotations

import logging
import time
import traceback

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.core.config import settings
from app.db.base import utcnow_naive
from app.db.session import SessionLocal
from app.models import Contract, Report, Review, RiskItem
from app.services.analyzer import merge_results
from app.services.clause_parser import segment_clauses
from app.services.contract_types import resolve_contract_type
from app.services.glossary import build_glossary, glossary_version
from app.services.llm_engine import LLMEngine
from app.services.report_builder import generate_review_report
from app.services.rule_engine import get_rule_engine
from app.services.storage import remove_file_safely

logger = logging.getLogger(__name__)


def _progress(review: Review, stage: str, progress: int) -> None:
    review.stage = stage
    review.progress = max(review.progress or 0, min(99, progress))


def run_review_job(review_id: int) -> None:
    """后台审查任务：规则初筛 → 大模型研判 → 结果整合 → 报告落库。"""

    session = SessionLocal()
    started = time.monotonic()
    review: Review | None = None
    try:
        review = session.scalar(
            select(Review)
            .options(joinedload(Review.contract))
            .where(Review.id == review_id)
        )
        if review is None:
            logger.warning("审查任务 %s 不存在，可能已被删除", review_id)
            return
        if review.status not in {"queued", "running", "failed"}:
            logger.info("审查任务 %s 状态为 %s，跳过执行", review_id, review.status)
            return

        contract: Contract = review.contract
        if contract is None:
            raise RuntimeError("关联合同不存在")

        review.status = "running"
        review.started_at = utcnow_naive()
        review.finished_at = None
        review.elapsed_ms = None
        review.error_message = None
        _progress(review, "规则引擎初筛", 10)
        session.commit()

        clauses = review.clauses or segment_clauses(contract.extracted_text)
        review.clauses = clauses

        contract_meta = dict(contract.parse_meta or {})
        stored_type = contract_meta.get("contract_type")
        if isinstance(stored_type, dict):
            selected_type = str(stored_type.get("selected") or "auto")
        else:
            selected_type = str(contract_meta.get("contract_type_selected") or "auto")
        contract_type = resolve_contract_type(
            selected_type, contract.extracted_text, contract.title
        )
        if stored_type != contract_type:
            contract_meta["contract_type"] = contract_type
            contract.parse_meta = contract_meta

        rule_engine = get_rule_engine()
        rule_analysis = rule_engine.analyze(
            contract.extracted_text, clauses, contract_type=contract_type["code"]
        )
        _progress(review, "大模型深度研判", 34)
        review.rule_hit_count = len(rule_analysis.findings)
        review.engine_mode = "规则引擎初筛完成"
        session.commit()

        llm_engine = LLMEngine()
        llm_result = llm_engine.analyze(
            contract_title=contract.title,
            clauses=clauses,
            rule_findings=[finding.to_dict() for finding in rule_analysis.findings],
            full_text=contract.extracted_text,
            contract_type=contract_type,
        )
        _progress(review, "跨引擎风险整合", 66)
        review.llm_hit_count = len(llm_result.findings)
        session.commit()

        merged = merge_results(
            rule_analysis=rule_analysis,
            llm_result=llm_result,
            max_risks=settings.max_risks,
        )
        glossary = build_glossary(clauses)
        merged.meta["contract_type"] = contract_type
        merged.meta["glossary"] = glossary
        merged.meta["glossary_version"] = glossary_version()

        # 清理同一审查任务此前可能残留的风险与报告（重试场景）。
        for old_risk in list(review.risks):
            session.delete(old_risk)
        old_report = session.scalar(select(Report).where(Report.review_id == review.id))
        if old_report:
            remove_file_safely(old_report.file_path)
            session.delete(old_report)

        for risk in merged.risks:
            session.add(
                RiskItem(
                    review_id=review.id,
                    rule_id=risk.rule_id,
                    source=risk.source,
                    category=risk.category,
                    title=risk.title,
                    severity=risk.severity,
                    evidence=risk.evidence,
                    clause_index=risk.clause_index,
                    clause_title=risk.clause_title,
                    explanation=risk.explanation,
                    suggestion=risk.suggestion,
                    legal_basis=risk.legal_basis,
                    confidence=risk.confidence,
                    sort_order=risk.sort_order,
                    fingerprint=risk.fingerprint,
                )
            )

        review.status = "running"
        review.engine_mode = merged.engine_mode
        review.overall_risk_level = merged.overall_risk_level
        review.risk_score = merged.risk_score
        review.summary = merged.summary
        review.rule_hit_count = merged.rule_hit_count
        review.llm_hit_count = merged.llm_hit_count
        review.risk_count = len(merged.risks)
        review.high_count = merged.high_count
        review.medium_count = merged.medium_count
        review.low_count = merged.low_count
        review.analysis_meta = merged.meta
        _progress(review, "生成 Word 审查报告", 86)
        session.commit()

        report_error = ""
        try:
            artifact = generate_review_report(
                contract_title=contract.title,
                original_filename=contract.original_filename,
                file_type=contract.file_type,
                page_count=contract.page_count,
                char_count=contract.char_count,
                clause_count=contract.clause_count,
                analysis=merged,
            )
            report = Report(
                review_id=review.id,
                file_name=artifact.file_name,
                file_path=str(artifact.path),
                file_size=artifact.file_size,
                report_format="docx",
                snapshot=artifact.snapshot,
                generated_at=artifact.generated_at,
            )
            session.add(report)
            review.stage = "审查完成"
        except Exception as exc:  # 报告失败不应丢失已生成的风险结果
            logger.exception("生成审查报告失败：review_id=%s", review_id)
            report_error = f"报告生成失败：{str(exc)[:300]}"
            review.stage = "审查完成（报告生成失败）"

        review.status = "completed"
        review.progress = 100
        review.finished_at = utcnow_naive()
        review.elapsed_ms = int((time.monotonic() - started) * 1000)
        if report_error:
            review.error_message = report_error
        session.commit()
        logger.info(
            "审查完成 review_id=%s risks=%s elapsed=%sms",
            review_id,
            len(merged.risks),
            review.elapsed_ms,
        )
    except Exception as exc:
        session.rollback()
        logger.error("审查任务失败 review_id=%s\n%s", review_id, traceback.format_exc())
        try:
            failed_review = session.scalar(select(Review).where(Review.id == review_id))
            if failed_review:
                failed_review.status = "failed"
                failed_review.stage = "审查失败"
                failed_review.progress = 100
                failed_review.error_message = str(exc)[:1000]
                failed_review.finished_at = utcnow_naive()
                failed_review.elapsed_ms = int((time.monotonic() - started) * 1000)
                session.commit()
        except Exception:
            session.rollback()
            logger.exception("更新审查失败状态时发生错误 review_id=%s", review_id)
    finally:
        session.close()


def reset_review_state(review: Review) -> None:
    """重置审查状态，供接口在调度后台任务前调用。"""

    review.status = "queued"
    review.stage = "已重新排队"
    review.progress = 3
    review.error_message = None
    review.finished_at = None
    review.started_at = None
    review.elapsed_ms = None
    review.analysis_meta = None
    review.summary = None
    review.overall_risk_level = None
    review.risk_score = 0
    review.risk_count = 0
    review.high_count = 0
    review.medium_count = 0
    review.low_count = 0
    review.rule_hit_count = 0
    review.llm_hit_count = 0
