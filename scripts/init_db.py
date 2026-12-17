#!/usr/bin/env python3
"""初始化数据库表与演示账户。

用法：
    python scripts/init_db.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))


def main() -> int:
    try:
        from app.core.config import settings
        from app.db.init_db import init_database
        from app.db.session import database_label
    except ImportError as exc:
        print(f"[错误] 缺少后端依赖：{exc}")
        print("请先执行：pip install -r backend/requirements.txt")
        return 1

    print(f"应用：{settings.app_name} v{settings.app_version}")
    print(f"数据库：{database_label()}")
    try:
        init_database()
    except Exception as exc:
        print(f"[错误] 数据库初始化失败：{exc}")
        print("请检查 .env 中的 DATABASE_URL、MySQL 服务状态以及数据库是否已创建。")
        return 1

    print("数据表已就绪，上传与报告目录已创建。")
    if settings.seed_demo_user:
        print(
            f"演示账户：{settings.demo_username} / {settings.demo_password}"
            "（正式部署前请关闭 SEED_DEMO_USER 或修改默认密码）"
        )
    else:
        print("SEED_DEMO_USER=false，未创建演示账户。可通过前端注册新账户。")
    print(f"上传目录：{settings.upload_path}")
    print(f"报告目录：{settings.report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
