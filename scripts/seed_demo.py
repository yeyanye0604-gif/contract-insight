#!/usr/bin/env python3
"""为演示账户导入一份示例合同并完整执行一次审查。

用法：
    python scripts/seed_demo.py
    python scripts/seed_demo.py --force   # 删除原有同名示例合同后重建
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

SAMPLE_PATH = PROJECT_ROOT / "samples" / "智慧园区数字化平台技术开发合同（示例）.docx"
SAMPLE_TITLE = "智慧园区数字化平台技术开发合同（示例）"


def main() -> int:
    parser = argparse.ArgumentParser(description="导入合同慧眼演示合同并执行审查")
    parser.add_argument("--force", action="store_true", help="删除已有同名示例合同后重建")
    args = parser.parse_args()

    try:
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        from app.core.config import settings
        from app.core.security import hash_password
        from app.db.init_db import init_database
        from app.db.session import SessionLocal
        from app.models import Contract, Review, User
        from app.services.parser import parse_contract_file
        from app.services.pipeline import run_review_job
        from app.services.storage import remove_file_safely
    except ImportError as exc:
        print(f"[错误] 缺少依赖：{exc}")
        print("请先执行：pip install -r backend/requirements.txt")
        return 1

    if not SAMPLE_PATH.is_file():
        print(f"[错误] 示例合同不存在：{SAMPLE_PATH}")
        return 1

    init_database()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == settings.demo_username))
        if user is None:
            user = User(
                username=settings.demo_username,
                display_name=settings.demo_display_name,
                email="demo@example.com",
                password_hash=hash_password(settings.demo_password),
                is_active=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"已创建演示账户：{settings.demo_username} / {settings.demo_password}")

        existing = list(
            db.scalars(
                select(Contract)
                .options(selectinload(Contract.reviews).selectinload(Review.report))
                .where(Contract.user_id == user.id, Contract.title == SAMPLE_TITLE)
            )
        )
        if existing and not args.force:
            print(f"示例合同已存在（contract_id={existing[0].id}），无需重复导入。")
            print("如需重建，请加 --force。")
            return 0
        for contract in existing:
            for review in contract.reviews:
                if review.report:
                    remove_file_safely(review.report.file_path)
            remove_file_safely(contract.stored_path)
            db.delete(contract)
        db.commit()

        settings.upload_path.mkdir(parents=True, exist_ok=True)
        target = settings.upload_path / f"{uuid.uuid4().hex}.docx"
        shutil.copyfile(SAMPLE_PATH, target)
        data = target.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        parsed = parse_contract_file(target, "docx")
        parse_meta = dict(parsed.meta)
        parse_meta["sha256"] = digest
        parse_meta["seeded"] = True
        contract = Contract(
            user_id=user.id,
            title=SAMPLE_TITLE,
            original_filename=SAMPLE_PATH.name,
            stored_path=str(target),
            file_type="docx",
            file_size=len(data),
            sha256=digest,
            page_count=parsed.page_count,
            char_count=parsed.char_count,
            clause_count=parsed.clause_count,
            extracted_text=parsed.text,
            parse_meta=parse_meta,
        )
        review = Review(
            user_id=user.id,
            status="queued",
            stage="等待审查",
            progress=3,
            clauses=parsed.clauses,
        )
        contract.reviews.append(review)
        db.add(contract)
        db.commit()
        db.refresh(review)
        review_id = review.id
        user_id = user.id

    print(f"示例合同已导入（review_id={review_id}），正在执行双引擎审查…")
    run_review_job(review_id)

    with SessionLocal() as db:
        result = db.scalar(select(Review).where(Review.id == review_id))
        if result is None:
            print("[错误] 审查记录不存在。")
            return 1
        print(
            f"完成：状态={result.status}，风险={result.risk_count} 项，"
            f"综合等级={result.overall_risk_level or '—'}，风险指数={result.risk_score}"
        )
        if result.report:
            print(f"审查报告：{result.report.file_path}")
        print(f"演示账户 user_id={user_id}。可在前端使用 {settings.demo_username} 登录。")
        if result.status != "completed":
            print(f"失败原因：{result.error_message or '未知错误'}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
