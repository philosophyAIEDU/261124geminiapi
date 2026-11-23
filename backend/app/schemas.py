"""API 요청·응답 스키마."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class TaskIn(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1)


class AnalyzeRequest(BaseModel):
    tasks: list[TaskIn] = Field(min_length=1)
    mode: Literal["gemini", "mock"] = "gemini"


# ── 모델 응답을 그대로 담는 구조 (가공하지 않은 원래 판단) ──────────────
class NoulResult(BaseModel):
    type: Literal["noul"] = "noul"
    noul: float  # P(예)
    confidence: float


class ChoiceResult(BaseModel):
    type: Literal["choice"] = "choice"
    choice: str
    probabilities: dict[str, float]
    confidence: float


class ScoreResult(BaseModel):
    type: Literal["score"] = "score"
    score: float  # 확률 가중 연속 점수 (정수 아님)
    probabilities: dict[str, float]
    legend: dict[str, str] = {}
    confidence: float


class TaskAnswers(BaseModel):
    info_sufficient: NoulResult
    deadline_or_impact_stated: NoulResult
    ambiguous: NoulResult
    sensitive_info: NoulResult
    category: ChoiceResult
    urgency: ScoreResult


class TaskError(BaseModel):
    code: str
    message: str  # 사용자에게 보여줄 쉬운 한국어
    retryable: bool = True


class TaskResult(BaseModel):
    id: str
    text: str
    status: Literal["ok", "error"]
    source: Literal["gemini", "mock"]
    answers: Optional[TaskAnswers] = None
    error: Optional[TaskError] = None
    model: Optional[str] = None
    analyzed_at: str


class AnalyzeResponse(BaseModel):
    results: list[TaskResult]


class ParsedTask(BaseModel):
    id: str
    text: str


class CsvParseResponse(BaseModel):
    tasks: list[ParsedTask]
    encoding: str
    warnings: list[str] = []


class ExportRow(BaseModel):
    id: str
    text: str
    source: str = ""
    status: str = ""
    ai_category: str = ""
    ai_category_confidence: Optional[float] = None
    ai_info_sufficient: str = ""
    ai_info_probability: Optional[float] = None
    ai_urgency_score: Optional[float] = None
    ai_urgency_level: str = ""
    ai_urgency_confidence: Optional[float] = None
    ai_sensitive_probability: Optional[float] = None
    overall_confidence: Optional[float] = None
    review_band: str = ""
    review_reasons: str = ""
    human_category: str = ""
    human_urgency: str = ""
    human_reviewed: str = ""
    human_note: str = ""
    error_message: str = ""


class ExportRequest(BaseModel):
    rows: list[ExportRow] = Field(max_length=1000)


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    api_key_configured: bool
    demo_mode_enabled: bool
    auth_required: bool
    model: str
    api_version: str
    max_tasks_per_upload: int
    max_task_length: int
    max_upload_bytes: int
