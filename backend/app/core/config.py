from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent
_RULES_FILE = BACKEND_DIR / "app" / "rules" / "contract_rules.json"


class Settings(BaseSettings):
    """应用配置，支持项目根目录或 backend 目录下的 .env。"""

    model_config = SettingsConfigDict(
        env_file=(PROJECT_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "合同慧眼"
    app_version: str = "1.0.0"
    env: Literal["development", "production", "test"] = "development"
    api_prefix: str = "/api"
    debug: bool = False

    # 安全
    secret_key: str = "dev-only-change-this-secret-key-before-production-7f3a9c"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 天
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # 数据库：默认使用 SQLite 方便零配置体验；生产请在 .env 中配置 MySQL。
    database_url: str = (
        f"sqlite:///{(PROJECT_DIR / 'data' / 'contract_guardian.db').as_posix()}"
    )
    db_echo: bool = False

    # 文件存储
    upload_dir: str = str(PROJECT_DIR / "data" / "uploads")
    report_dir: str = str(PROJECT_DIR / "data" / "reports")
    max_upload_mb: int = 20
    allowed_extensions: str = ".pdf,.docx"

    # 大模型：mock（离线演示）/ openai（任何 OpenAI 兼容接口）/ disabled
    llm_provider: Literal["mock", "openai", "disabled"] = "mock"
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    llm_timeout_seconds: int = 120
    llm_max_chars: int = 48_000
    llm_chunk_chars: int = 8_000
    llm_temperature: float = 0.1
    llm_json_mode: bool = True
    llm_max_retries: int = 1

    # 审查策略
    max_risks: int = 40
    seed_demo_user: bool = True
    demo_username: str = "demo"
    demo_password: str = "Demo@123456"
    demo_display_name: str = "演示用户"

    @field_validator("llm_provider", mode="before")
    @classmethod
    def normalize_provider(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip().lower()
            aliases = {
                "openai-compatible": "openai",
                "ollama": "openai",
                "none": "disabled",
                "off": "disabled",
            }
            return aliases.get(normalized, normalized)
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        return origins or ["http://localhost:5173"]

    @property
    def allowed_extension_set(self) -> set[str]:
        return {
            item.strip().lower()
            for item in self.allowed_extensions.split(",")
            if item.strip()
        }

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir).expanduser().resolve()

    @property
    def report_path(self) -> Path:
        return Path(self.report_dir).expanduser().resolve()

    @property
    def rules_file(self) -> Path:
        return _RULES_FILE

    @property
    def frontend_dist(self) -> Path:
        return PROJECT_DIR / "frontend" / "dist"

    @property
    def llm_is_configured(self) -> bool:
        if self.llm_provider == "mock":
            return True
        if self.llm_provider == "disabled":
            return False
        return bool(self.llm_base_url and self.llm_model)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
