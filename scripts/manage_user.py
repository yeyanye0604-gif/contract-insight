#!/usr/bin/env python3
"""管理合同慧眼用户账户。

用法：
    python scripts/manage_user.py --list
    python scripts/manage_user.py --create username --display-name "法务用户"
    python scripts/manage_user.py --set-password demo
    python scripts/manage_user.py --delete demo

Docker 中：
    docker compose exec app python /app/scripts/manage_user.py --list
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))


def _prompt_password() -> str:
    password = getpass.getpass("新密码（至少 8 位，需包含字母和数字）：")
    confirm = getpass.getpass("再次输入新密码：")
    if password != confirm:
        raise ValueError("两次输入的密码不一致")
    if len(password) < 8 or not any(ch.isalpha() for ch in password) or not any(
        ch.isdigit() for ch in password
    ):
        raise ValueError("密码至少 8 位，且需同时包含字母和数字")
    return password


def main() -> int:
    parser = argparse.ArgumentParser(description="合同慧眼用户账户管理")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true", help="列出用户")
    action.add_argument("--create", metavar="USERNAME", help="创建用户")
    action.add_argument("--set-password", metavar="USERNAME", help="重置密码")
    action.add_argument("--delete", metavar="USERNAME", help="删除用户及其全部合同与审查数据")
    parser.add_argument("--display-name", default="", help="创建用户时使用的显示名称")
    parser.add_argument("--email", default=None, help="创建用户时的邮箱（可选）")
    parser.add_argument("--password", default=None, help="非交互式创建/重置密码（注意 shell 历史）")
    args = parser.parse_args()

    try:
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        from app.core.security import hash_password
        from app.db.init_db import init_database
        from app.db.session import SessionLocal
        from app.models import Contract, Review, User
        from app.services.storage import remove_file_safely
    except ImportError as exc:
        print(f"[错误] 缺少依赖：{exc}")
        print("请先执行：pip install -r backend/requirements.txt")
        return 1

    init_database()
    with SessionLocal() as db:
        if args.list:
            users = list(db.scalars(select(User).order_by(User.id)))
            if not users:
                print("当前没有用户。")
                return 0
            print(f"{'ID':<6}{'用户名':<20}{'显示名称':<22}{'状态':<8}创建时间")
            for user in users:
                print(
                    f"{user.id:<6}{user.username:<20}{user.display_name:<22}"
                    f"{'正常' if user.is_active else '禁用':<8}{user.created_at:%Y-%m-%d %H:%M}"
                )
            return 0

        if args.create:
            username = args.create.strip().lower()
            if len(username) < 3 or not all(ch.isalnum() or ch == "_" for ch in username):
                print("[错误] 用户名需为至少 3 位英文、数字或下划线。")
                return 1
            if db.scalar(select(User).where(User.username == username)):
                print(f"[错误] 用户 {username} 已存在。")
                return 1
            try:
                password = args.password or _prompt_password()
            except ValueError as exc:
                print(f"[错误] {exc}")
                return 1
            if len(password) < 8 or not any(ch.isalpha() for ch in password) or not any(
                ch.isdigit() for ch in password
            ):
                print("[错误] 密码至少 8 位，且需同时包含字母和数字。")
                return 1
            user = User(
                username=username,
                display_name=(args.display_name or username).strip(),
                email=args.email,
                password_hash=hash_password(password),
                is_active=True,
            )
            db.add(user)
            db.commit()
            print(f"用户已创建：{username}")
            return 0

        username = (args.set_password or args.delete or "").strip().lower()
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            print(f"[错误] 用户 {username} 不存在。")
            return 1

        if args.set_password:
            try:
                password = args.password or _prompt_password()
            except ValueError as exc:
                print(f"[错误] {exc}")
                return 1
            if len(password) < 8 or not any(ch.isalpha() for ch in password) or not any(
                ch.isdigit() for ch in password
            ):
                print("[错误] 密码至少 8 位，且需同时包含字母和数字。")
                return 1
            user.password_hash = hash_password(password)
            db.commit()
            print(f"用户 {username} 的密码已更新。")
            return 0

        if args.delete:
            confirmation = input(
                f"确认删除用户 {username} 及其全部合同、审查记录和报告？输入 DELETE 继续："
            ).strip()
            if confirmation != "DELETE":
                print("已取消。")
                return 0
            contracts = list(
                db.scalars(
                    select(Contract)
                    .options(selectinload(Contract.reviews).selectinload(Review.report))
                    .where(Contract.user_id == user.id)
                )
            )
            report_paths = [
                review.report.file_path
                for contract in contracts
                for review in contract.reviews
                if review.report
            ]
            upload_paths = [contract.stored_path for contract in contracts]
            db.delete(user)
            db.commit()
            for path in report_paths + upload_paths:
                remove_file_safely(path)
            print(f"用户 {username} 及其数据已删除。")
            return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
