"""교수님 AI 행정 도우미 — FastAPI 백엔드.

개인정보 보호 원칙
- 분석 요청과 결과를 디스크·DB에 저장하지 않습니다(메모리에서 처리 후 폐기).
- 로그에 요청 원문을 남기지 않습니다(경로·상태 코드만).
- 주의: 분석을 위해 업무 내용은 Google Gemini API(외부 서버)로 전송됩니다.
"""

from __future__ import annotations

import hmac
import logging
import time
from collections import defaultdict, deque
from typing import Annotated, Optional

import json

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from .config import Settings, load_settings
from .csv_service import ColumnChoiceNeeded, CsvError, build_export_csv, parse_tasks_csv, sample_csv_bytes
from .decisions import DecisionsService, criteria_catalog
from .mock import mock_analyze
from .sample_data import SAMPLE_TASKS
from .schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    CsvParseResponse,
    ExportRequest,
    HealthResponse,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("professor_ai")

MAX_JSON_BODY = 2 * 1024 * 1024  # analyze/export 요청 본문 상한


class RateLimiter:
    """IP별 1분 슬라이딩 윈도 (업무 건수 기준). 단일 프로세스 메모리 기반."""

    def __init__(self, per_minute: int):
        self.per_minute = per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, cost: int) -> bool:
        now = time.monotonic()
        q = self._hits[key]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) + cost > self.per_minute:
            return False
        q.extend([now] * cost)
        return True


def create_app(settings: Optional[Settings] = None, service: Optional[DecisionsService] = None) -> FastAPI:
    settings = settings or load_settings()
    service = service or DecisionsService(settings)
    limiter = RateLimiter(settings.rate_limit_tasks_per_minute)

    app = FastAPI(
        title="교수님 AI 행정 도우미 API",
        version="1.0.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Access-Code"],
    )

    @app.middleware("http")
    async def limit_body_size(request: Request, call_next):
        length = request.headers.get("content-length")
        limit = settings.max_upload_bytes + 64 * 1024 if request.url.path == "/api/csv/parse" else MAX_JSON_BODY
        if length and length.isdigit() and int(length) > limit:
            return JSONResponse(
                status_code=413,
                content={"detail": "보낸 데이터가 너무 큽니다. 파일 크기나 업무 건수를 줄여 주세요."},
            )
        return await call_next(request)

    # FastAPI 기본 422 응답은 입력값을 그대로 되돌려 보내므로, 원문 없이 안내만 반환합니다.
    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, _exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={"detail": "요청 형식이 올바르지 않습니다. 업무 내용이 비어 있지 않은지 확인해 주세요."},
        )

    def require_access(x_access_code: Annotated[Optional[str], Header()] = None) -> None:
        if not settings.auth_required:
            return
        if not x_access_code or not hmac.compare_digest(x_access_code, settings.app_access_code):
            raise HTTPException(status_code=401, detail="접속 코드가 올바르지 않습니다. 관리자에게 받은 접속 코드를 입력해 주세요.")

    def client_key(request: Request) -> str:
        # 프록시 뒤에 배포한다면 신뢰할 수 있는 프록시 설정과 함께 X-Forwarded-For 를 사용하세요.
        return request.client.host if request.client else "unknown"

    @app.get("/api/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        return HealthResponse(
            api_key_configured=settings.api_key_configured,
            demo_mode_enabled=settings.enable_demo_mode,
            auth_required=settings.auth_required,
            model=settings.gemini_model,
            api_version=settings.gemini_api_version,
            max_tasks_per_upload=settings.max_tasks_per_upload,
            max_task_length=settings.max_task_length,
            max_upload_bytes=settings.max_upload_bytes,
        )

    @app.get("/api/criteria")
    async def criteria() -> dict:
        return criteria_catalog()

    @app.get("/api/sample-tasks")
    async def sample_tasks() -> dict:
        return {"tasks": SAMPLE_TASKS, "notice": "실습용 가상 데이터입니다."}

    @app.get("/api/sample-csv")
    async def sample_csv() -> Response:
        return Response(
            content=sample_csv_bytes(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename=\"admin_tasks_sample.csv\""},
        )

    @app.post("/api/csv/parse", response_model=CsvParseResponse, dependencies=[Depends(require_access)])
    async def parse_csv(file: UploadFile = File(...), columns: Optional[str] = Form(None)) -> CsvParseResponse:
        name = (file.filename or "").lower()
        if not name.endswith(".csv"):
            raise HTTPException(status_code=400, detail="CSV 파일(.csv)만 올릴 수 있습니다.")
        data = await file.read(settings.max_upload_bytes + 1)
        if len(data) > settings.max_upload_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"파일이 너무 큽니다. {settings.max_upload_bytes // 1024:,}KB 이하의 파일을 올려 주세요.",
            )
        chosen: Optional[list[str]] = None
        if columns:
            try:
                chosen = json.loads(columns)
            except ValueError:
                chosen = None
            if not (isinstance(chosen, list) and 0 < len(chosen) <= 20 and all(isinstance(c, str) and 0 < len(c) <= 100 for c in chosen)):
                raise HTTPException(status_code=400, detail="선택한 열 정보가 올바르지 않습니다. 파일을 다시 올려 주세요.")
        try:
            tasks, encoding, warnings = parse_tasks_csv(
                data, max_tasks=settings.max_tasks_per_upload, max_length=settings.max_task_length, columns=chosen
            )
        except ColumnChoiceNeeded as need:
            return CsvParseResponse(
                tasks=[], encoding="", needs_column_choice=True, headers=need.headers, sample_rows=need.sample_rows,
                suggested_columns=need.suggested, sensitive_columns=need.sensitive,
            )
        except CsvError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            del data  # 임시 데이터 즉시 폐기
        return CsvParseResponse(tasks=tasks, encoding=encoding, warnings=warnings)

    @app.post("/api/analyze", response_model=AnalyzeResponse, dependencies=[Depends(require_access)])
    async def analyze(body: AnalyzeRequest, request: Request) -> AnalyzeResponse:
        if len(body.tasks) > settings.max_tasks_per_upload:
            raise HTTPException(status_code=400, detail=f"한 번에 최대 {settings.max_tasks_per_upload}건까지 분석할 수 있습니다.")
        for t in body.tasks:
            if len(t.text.strip()) == 0:
                raise HTTPException(status_code=400, detail="업무 내용이 비어 있는 항목이 있습니다.")
            if len(t.text) > settings.max_task_length:
                raise HTTPException(
                    status_code=400,
                    detail=f"업무 내용은 {settings.max_task_length:,}자 이하로 입력해 주세요. (ID: {t.id})",
                )
        if body.reference_date and not (2000 <= body.reference_date.year <= 2100):
            raise HTTPException(status_code=400, detail="기준일이 올바르지 않습니다.")
        if body.mode == "mock" and not settings.enable_demo_mode:
            raise HTTPException(status_code=403, detail="이 서버에서는 모의 분석을 사용할 수 없습니다.")
        if not limiter.allow(client_key(request), len(body.tasks)):
            raise HTTPException(status_code=429, detail="짧은 시간에 너무 많은 분석을 요청했습니다. 1분 정도 기다린 뒤 다시 시도해 주세요.")

        tasks = [t.model_copy(update={"text": t.text.strip()}) for t in body.tasks]
        if body.mode == "mock":
            results = [mock_analyze(t, body.reference_date) for t in tasks]
        else:
            results = await service.analyze_many(tasks, body.reference_date)
        ok = sum(1 for r in results if r.status == "ok")
        logger.info("analyze mode=%s tasks=%d ok=%d", body.mode, len(results), ok)  # 원문은 기록하지 않음
        return AnalyzeResponse(results=results)

    @app.post("/api/export", dependencies=[Depends(require_access)])
    async def export(body: ExportRequest) -> Response:
        return Response(
            content=build_export_csv(body.rows),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename=\"analysis_results.csv\""},
        )

    return app


app = create_app()
