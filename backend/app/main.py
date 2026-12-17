from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text

from app.api.routes import auth, contracts, dashboard, reviews
from app.core.config import settings
from app.db.init_db import init_database
from app.db.session import SessionLocal, database_label
from app.models import Review

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# 前端发布新构建后会删除旧的哈希分块。旧标签页的懒加载请求如果拿到 404，
# 就返回这个脚本，让它带着防循环标记刷新到最新入口，避免一直停在旧页面。
_STALE_ASSET_RELOAD_SCRIPT = (
    "(() => {"
    "const key = 'ci-chunk-reload-at';"
    "try {"
    "const last = Number(sessionStorage.getItem(key) || 0);"
    "if (Date.now() - last < 10000) return;"
    "sessionStorage.setItem(key, String(Date.now()));"
    "} catch (_) {}"
    "const url = new URL(window.location.href);"
    "url.searchParams.set('_fresh', String(Date.now()));"
    "window.location.replace(url.toString());"
    "})();"
)


def _mark_interrupted_reviews() -> None:
    """进程重启后，后台线程会丢失；将悬挂任务标记为失败，允许用户重试。"""

    with SessionLocal() as db:
        stale = list(
            db.scalars(
                select(Review).where(Review.status.in_(["queued", "running"]))
            )
        )
        if not stale:
            return
        for review in stale:
            review.status = "failed"
            review.stage = "服务重启，审查中断"
            review.progress = 100
            review.error_message = "服务重启导致审查任务中断，请点击“重新审查”再次执行。"
        db.commit()
        logger.warning("已将 %s 个因服务重启而中断的审查任务标记为失败", len(stale))


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("正在启动 %s v%s（%s）", settings.app_name, settings.app_version, settings.env)
    init_database()
    _mark_interrupted_reviews()
    logger.info("数据库：%s；大模型模式：%s", database_label(), settings.llm_provider)
    yield
    logger.info("%s 已停止", settings.app_name)


app = FastAPI(
    title=f"{settings.app_name} API",
    description=(
        "合同慧眼：PDF / Word 合同解析、规则引擎与大模型双引擎风险审查、"
        "审查记录管理与 Word 报告下载。"
    ),
    version=settings.app_version,
    lifespan=lifespan,
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=f"{settings.api_prefix}/redoc",
    openapi_url=f"{settings.api_prefix}/openapi.json",
)

app.add_middleware(GZipMiddleware, minimum_size=800)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    if (
        response.status_code == 404
        and request.url.path.startswith("/assets/")
        and request.url.path.endswith(".js")
    ):
        return Response(
            content=_STALE_ASSET_RELOAD_SCRIPT,
            media_type="text/javascript",
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    messages: list[str] = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error.get("loc", []) if part not in {"body", "query", "path"})
        message = str(error.get("msg", "参数不合法")).replace("Value error, ", "")
        messages.append(f"{location}：{message}" if location else message)
    detail = "；".join(messages[:3]) or "请求参数不合法。"
    return JSONResponse(status_code=422, content={"detail": detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("未处理的服务端异常：%s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器处理请求时发生异常，请稍后重试。"},
    )


@app.get(f"{settings.api_prefix}/health", tags=["系统"], summary="健康检查")
def health() -> dict:
    database_ok = True
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:
        database_ok = False
    return {
        "status": "ok" if database_ok else "degraded",
        "app": settings.app_name,
        "version": settings.app_version,
        "database": database_label(),
        "database_ok": database_ok,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model if settings.llm_provider == "openai" else settings.llm_provider,
        "demo_login_enabled": settings.seed_demo_user,
        "demo_default_credentials": (
            settings.seed_demo_user
            and settings.demo_username == "demo"
            and settings.demo_password == "Demo@123456"
        ),
        "time": datetime.now(UTC).isoformat(),
    }


app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(dashboard.router, prefix=settings.api_prefix)
app.include_router(contracts.router, prefix=settings.api_prefix)
app.include_router(reviews.router, prefix=settings.api_prefix)


@app.get(f"{settings.api_prefix}", include_in_schema=False)
def api_index() -> dict:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": f"{settings.api_prefix}/docs",
    }


@app.get(f"{settings.api_prefix}/{{full_path:path}}", include_in_schema=False)
def api_not_found(full_path: str) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "接口不存在。"})


frontend_dist = settings.frontend_dist
if frontend_dist.is_dir() and (frontend_dist / "index.html").is_file():
    assets_dir = frontend_dist / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api"):
            raise HTTPException(status_code=404, detail="接口不存在。")
        candidate = (frontend_dist / full_path).resolve()
        dist_root = frontend_dist.resolve()
        if full_path and (candidate == dist_root or dist_root in candidate.parents) and candidate.is_file():
            return FileResponse(str(candidate), headers={"Cache-Control": "no-store"})
        return FileResponse(str(frontend_dist / "index.html"), headers={"Cache-Control": "no-store"})
else:
    @app.get("/", include_in_schema=False)
    def backend_index() -> JSONResponse:
        return JSONResponse(
            {
                "message": f"{settings.app_name} API 正在运行",
                "docs": f"{settings.api_prefix}/docs",
                "hint": "前端开发模式请访问 http://localhost:5173，或先执行前端构建。",
            }
        )
