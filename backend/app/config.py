"""환경변수 기반 설정.

API 키는 오직 서버 환경변수(GEMINI_API_KEY)로만 읽습니다.
프런트엔드에는 절대 전달하지 않습니다.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# backend/.env 가 있으면 읽습니다(이미 설정된 환경변수는 덮어쓰지 않음).
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "").strip() or default)
    except ValueError:
        return default


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = field(repr=False, default="")
    gemini_model: str = "gemini-decision-1"
    gemini_api_version: str = "v1beta"
    allowed_origins: tuple[str, ...] = ("http://localhost:5173",)
    max_tasks_per_upload: int = 100
    max_task_length: int = 2000
    max_upload_bytes: int = 1_048_576
    max_concurrency: int = 3
    request_timeout_seconds: int = 60
    rate_limit_tasks_per_minute: int = 120
    enable_demo_mode: bool = True
    app_access_code: str = field(repr=False, default="")

    @property
    def api_key_configured(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def auth_required(self) -> bool:
        return bool(self.app_access_code)


def load_settings() -> Settings:
    origins = tuple(
        o.strip()
        for o in os.getenv(
            "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if o.strip()
    )
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-decision-1").strip(),
        gemini_api_version=os.getenv("GEMINI_API_VERSION", "v1beta").strip(),
        allowed_origins=origins,
        max_tasks_per_upload=max(1, _int("MAX_TASKS_PER_UPLOAD", 100)),
        max_task_length=max(10, _int("MAX_TASK_LENGTH", 2000)),
        max_upload_bytes=max(1024, _int("MAX_UPLOAD_BYTES", 1_048_576)),
        max_concurrency=min(10, max(1, _int("MAX_CONCURRENCY", 3))),
        request_timeout_seconds=max(5, _int("REQUEST_TIMEOUT_SECONDS", 60)),
        rate_limit_tasks_per_minute=max(1, _int("RATE_LIMIT_TASKS_PER_MINUTE", 120)),
        enable_demo_mode=_bool("ENABLE_DEMO_MODE", True),
        app_access_code=os.getenv("APP_ACCESS_CODE", "").strip(),
    )
