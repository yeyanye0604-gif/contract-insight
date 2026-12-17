from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.base import utcnow_naive
from app.models import User
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["用户认证"])


def _issue_token(user: User) -> TokenOut:
    return TokenOut(
        access_token=create_access_token(user.id),
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


@router.post(
    "/register",
    response_model=TokenOut,
    status_code=status.HTTP_201_CREATED,
    summary="注册并按登录态返回 JWT",
)
def register(payload: RegisterIn, db: DbSession) -> TokenOut:
    username = payload.username.lower()
    existing = db.scalar(select(User).where(User.username == username))
    if existing:
        raise HTTPException(status_code=409, detail="该用户名已被注册。")
    email = str(payload.email).lower() if payload.email else None
    if email:
        email_exists = db.scalar(select(User).where(User.email == email))
        if email_exists:
            raise HTTPException(status_code=409, detail="该邮箱已被注册。")

    user = User(
        username=username,
        display_name=payload.display_name,
        email=email,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _issue_token(user)


@router.post("/login", response_model=TokenOut, summary="账号密码登录")
def login(payload: LoginIn, db: DbSession) -> TokenOut:
    username = payload.username.strip().lower()
    user = db.scalar(select(User).where(User.username == username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误。",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="该账户已被禁用。")
    user.last_login_at = utcnow_naive()
    db.commit()
    db.refresh(user)
    return _issue_token(user)


@router.get("/me", response_model=UserOut, summary="获取当前用户")
def me(current_user: CurrentUser) -> UserOut:
    return UserOut.model_validate(current_user)
