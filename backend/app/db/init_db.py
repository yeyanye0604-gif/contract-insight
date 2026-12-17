from __future__ import annotations

import logging

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import User

logger = logging.getLogger(__name__)


def create_tables() -> None:
    # 必须先导入模型，Base.metadata 才是完整表结构。
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def seed_demo_user() -> None:
    if not settings.seed_demo_user:
        return

    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.username == settings.demo_username))
        if existing:
            return
        user = User(
            username=settings.demo_username,
            display_name=settings.demo_display_name,
            email="demo@example.com",
            password_hash=hash_password(settings.demo_password),
            is_active=True,
        )
        db.add(user)
        db.commit()
        logger.info("已创建体验账号：%s", settings.demo_username)


def init_database() -> None:
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.report_path.mkdir(parents=True, exist_ok=True)
    create_tables()
    seed_demo_user()
