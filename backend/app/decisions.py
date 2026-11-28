"""Gemini Decisions API 연동.

google-genai SDK(3.6.x)의 `client.aio.decisions.create()`를 사용합니다.
SDK 소스에서 확인한 실제 요청·응답 구조:

  요청  POST /v1beta/decisions   (헤더 x-goog-api-key)
        {"model": "...", "input": "<공유 입력>",
         "questions": {"<질문ID>": {"type": "noul"|"choice"|"score", "instructions": "...", "criteria": ...}}}

  응답  {"answers": {"<질문ID>": {...}}, "prompt_feedback": {...}, "usage": {...}}
        noul   → {"noul": P(true) ∈ [0.01, 0.99], "confidence": max(p, 1-p)}
        choice → {"choice": "<옵션ID>", "probabilities": {옵션ID: p}, "confidence": p_max}
        score  → {"score": Σ k·p_k (연속값), "probabilities": {"0": p, ...},
                  "legend": {...}, "confidence": p_max}

하나의 업무(행정 요청)마다 **독립된 요청 1건**을 보내고, 그 안에 여러 판단 질문을 담습니다.
서로 다른 업무를 한 입력에 섞지 않습니다.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime, timezone
from typing import Any, Optional

from .config import Settings
from .schemas import (
    ChoiceResult,
    NoulResult,
    ScoreResult,
    TaskAnswers,
    TaskError,
    TaskIn,
    TaskResult,
)

logger = logging.getLogger("professor_ai.decisions")

# ─────────────────────────────────────────────────────────────────────────────
# 판단 질문 정의 (화면의 '판단 기준' 표시에도 그대로 사용됩니다)
# ─────────────────────────────────────────────────────────────────────────────

CATEGORY_OPTIONS: dict[str, dict[str, str]] = {
    "dept_admin": {
        "label": "학과 행정",
        "criteria": "학과 행정: 학과 회의, 학과 행사, 학과 운영 문서, 학과 구성원 간 행정 요청.",
    },
    "course_admin": {
        "label": "수업 행정",
        "criteria": "수업 행정: 강의계획서, 수업 일정, 강의 운영 자료, 교육과정 관련 서류.",
    },
    "research_admin": {
        "label": "연구 행정",
        "criteria": "연구 행정: 연구비 증빙, 연구 과제 서류, 연구 협약 관련 업무, 연구 보고서 제출.",
    },
    "student_support": {
        "label": "학생 지원",
        "criteria": "학생 지원: 수강신청, 졸업 요건, 학적 관련 문의, 학생의 지원 요청.",
    },
    "facility_it": {
        "label": "시설·IT",
        "criteria": "시설·IT: 강의실 시설, 컴퓨터 및 프로젝터, 네트워크, LMS 등 기술 문제.",
    },
    "other_review": {
        "label": "기타·검토 필요",
        "criteria": (
            "기타·검토 필요: 분류가 모호한 요청, 여러 유형에 동시에 해당하는 업무, "
            "어떤 업무인지 판단할 구체적인 내용이 부족한 요청."
        ),
    },
}

URGENCY_LEVELS: list[dict[str, str]] = [
    {
        "label": "여유 있음",
        "criteria": "0단계(여유 있음): 즉시 처리할 필요가 없음. 정해진 기한이 충분히 남아 있음. 지연 시 영향이 작음.",
    },
    {
        "label": "일반 업무",
        "criteria": "1단계(일반 업무): 통상적인 일정에 따라 처리 가능. 즉각적인 조치가 필요하지 않음.",
    },
    {
        "label": "빠른 확인 필요",
        "criteria": "2단계(빠른 확인 필요): 비교적 가까운 기한. 일정 지연 가능성. 수업이나 연구 일정에 영향을 줄 수 있음.",
    },
    {
        "label": "긴급 검토 필요",
        "criteria": "3단계(긴급 검토 필요): 기한이 임박했거나 이미 지남. 수업 운영이나 학과 업무가 중단될 가능성이 있음. 즉시 확인이 필요함.",
    },
]

_CONTEXT = (
    "입력은 대학 교수 또는 학과 행정 담당자가 받은 행정업무 요청 한 건입니다. "
    "입력 맨 앞에 [기준일]이 있으면 그 날짜를 오늘로 보고, 요청에 적힌 날짜까지 남은 기간을 계산해서 판단하세요. "
)

QUESTIONS: dict[str, dict[str, Any]] = {
    "info_sufficient": {
        "type": "noul",
        "title": "업무 처리에 필요한 정보가 충분한가요?",
        "instructions": (
            _CONTEXT
            + "이 요청에 업무 처리를 시작하는 데 필요한 정보가 충분히 포함되어 있는지 판단하세요. "
            "다음을 모두 고려하세요: 업무 내용이 명확한가? 대상(무엇을, 누구에게)이 명확한가? "
            "작업을 시작하는 데 필요한 정보가 충분한가? 기한이 필요한 업무인데 기한 정보가 누락되어 있지는 않은가?"
        ),
        "criteria": {
            "true_description": "업무 내용과 대상이 명확하고, 바로 처리를 시작할 수 있을 만큼 정보가 충분함.",
            "false_description": "업무 내용·대상·기한 등 처리에 필요한 핵심 정보가 빠져 있어 추가 확인이 필요함.",
        },
    },
    "deadline_or_impact_stated": {
        "type": "noul",
        "title": "구체적인 기한이나 영향 정보가 있나요?",
        "instructions": (
            _CONTEXT
            + "이 요청에 구체적인 기한(예: 날짜, 요일, '내일 오전', '다음 주 수요일')이나 "
            "지연 시 발생하는 구체적인 영향(예: 수업 중단, 진행 중인 수업의 오류)이 명시되어 있는지 판단하세요. "
            "'최대한 빨리', '급함'처럼 근거 없는 표현만 있는 경우는 해당하지 않습니다."
        ),
        "criteria": {
            "true_description": "구체적인 기한 또는 구체적인 영향이 명시되어 있음.",
            "false_description": "구체적인 기한이나 영향 정보가 없거나 막연한 표현뿐임.",
        },
    },
    "ambiguous": {
        "type": "noul",
        "title": "요청 내용이 모호한가요?",
        "instructions": (
            _CONTEXT
            + "이 요청이 무엇을 해 달라는 것인지 모호하여 여러 방식으로 해석될 수 있는지 판단하세요."
        ),
        "criteria": {
            "true_description": "무엇을 요청하는지 모호하거나 여러 해석이 가능함.",
            "false_description": "요청 내용이 한 가지 의미로 분명하게 이해됨.",
        },
    },
    "sensitive_info": {
        "type": "noul",
        "title": "개인정보나 민감한 정보가 포함되었을 가능성이 있나요?",
        "instructions": (
            _CONTEXT
            + "이 요청 본문에 개인정보나 민감한 정보가 실제로 포함되어 있을 가능성을 판단하세요. "
            "예: 학생 이름과 학번 등 개인을 식별할 수 있는 정보, 연락처(전화번호·이메일·주소), "
            "성적 정보, 건강 정보, 비공개 연구자료의 구체적 내용. "
            "단순히 '학생 문의'처럼 사람을 언급하기만 한 경우는 해당하지 않습니다."
        ),
        "criteria": {
            "true_description": "개인을 식별할 수 있는 정보나 민감한 정보가 포함되어 있을 가능성이 있음.",
            "false_description": "개인정보나 민감한 정보가 포함되어 있지 않음.",
        },
    },
    "category": {
        "type": "choice",
        "title": "이 요청은 어떤 종류의 업무인가요?",
        "instructions": (
            _CONTEXT
            + "이 요청에 가장 적합한 업무 유형 하나를 고르세요. "
            "분류가 모호하거나, 여러 유형에 동시에 해당하거나, 구체적인 내용이 부족하면 "
            "'기타·검토 필요'를 고르세요. 억지로 다른 유형에 맞추지 마세요."
        ),
        "criteria": {k: v["criteria"] for k, v in CATEGORY_OPTIONS.items()},
    },
    "urgency": {
        "type": "score",
        "title": "이 업무는 얼마나 시급한가요?",
        "instructions": (
            _CONTEXT
            + "아래 0~3단계 기준표에 따라 이 업무의 시급성을 평가하세요. "
            "요청에 적힌 기한과 영향만 근거로 삼고, 구체적인 근거 없이 높은 단계를 주지 마세요."
        ),
        "criteria": [lvl["criteria"] for lvl in URGENCY_LEVELS],
    },
}


def build_api_questions() -> dict[str, dict[str, Any]]:
    """화면 표시용 필드(title)를 뺀, API에 보낼 질문 dict."""
    return {
        qid: {k: v for k, v in q.items() if k in {"type", "instructions", "criteria"}}
        for qid, q in QUESTIONS.items()
    }


def criteria_catalog() -> dict[str, Any]:
    """프런트엔드가 '판단 기준'을 보여줄 때 사용하는 공개 정보 (API 키 등 비밀 없음)."""
    return {
        "questions": {
            qid: {
                "type": q["type"],
                "title": q["title"],
                "instructions": q["instructions"],
                "criteria": q["criteria"],
            }
            for qid, q in QUESTIONS.items()
        },
        "categories": {k: v["label"] for k, v in CATEGORY_OPTIONS.items()},
        "urgency_levels": [lvl["label"] for lvl in URGENCY_LEVELS],
    }


# ─────────────────────────────────────────────────────────────────────────────
# 응답 해석
# ─────────────────────────────────────────────────────────────────────────────


class DecisionParseError(Exception):
    """API 응답에 필요한 답이 빠졌거나 형식이 다른 경우."""


def _get(obj: Any, key: str) -> Any:
    if isinstance(obj, dict):
        return obj.get(key)
    return getattr(obj, key, None)


def _to_dict(obj: Any) -> dict[str, Any]:
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    return dict(obj)


def parse_answers(response: Any) -> TaskAnswers:
    """SDK 응답(CreateDecisionResponse 또는 dict)을 앱 스키마로 변환. 값은 가공하지 않습니다."""
    feedback = _get(response, "prompt_feedback")
    if feedback is not None and _get(feedback, "block_reason"):
        raise DecisionParseError("blocked")

    answers = _get(response, "answers") or {}
    parsed: dict[str, Any] = {}
    for qid, q in QUESTIONS.items():
        raw = answers.get(qid) if isinstance(answers, dict) else None
        if raw is None:
            raise DecisionParseError(f"missing:{qid}")
        data = _to_dict(raw)
        if data.get("type") != q["type"]:
            raise DecisionParseError(f"type_mismatch:{qid}")
        try:
            if q["type"] == "noul":
                parsed[qid] = NoulResult(noul=data["noul"], confidence=data["confidence"])
            elif q["type"] == "choice":
                parsed[qid] = ChoiceResult(
                    choice=data["choice"],
                    probabilities=data["probabilities"],
                    confidence=data["confidence"],
                )
            else:
                parsed[qid] = ScoreResult(
                    score=data["score"],
                    probabilities={str(k): v for k, v in data["probabilities"].items()},
                    legend={str(k): v for k, v in (data.get("legend") or {}).items()},
                    confidence=data["confidence"],
                )
        except (KeyError, TypeError, ValueError) as exc:
            raise DecisionParseError(f"invalid:{qid}") from exc
    return TaskAnswers(**parsed)


# ─────────────────────────────────────────────────────────────────────────────
# 오류 → 쉬운 한국어
# ─────────────────────────────────────────────────────────────────────────────

ERROR_MESSAGES: dict[str, tuple[str, bool]] = {
    "no_api_key": (
        "AI 서비스에 연결할 API 키가 설정되지 않았습니다. 관리자에게 서버의 GEMINI_API_KEY 설정을 요청해 주세요.",
        False,
    ),
    "auth_failed": (
        "API 키 인증에 실패했습니다. 키가 올바른지, Gemini API 사용 권한이 있는지 확인해 주세요.",
        False,
    ),
    "rate_limited": (
        "AI 서비스 사용 한도에 도달했습니다. 잠시 후 실패한 업무만 다시 시도해 주세요.",
        True,
    ),
    "timeout": ("AI 서비스의 응답이 지연되고 있습니다. 잠시 후 다시 시도해 주세요.", True),
    "network": (
        "AI 서비스에 연결하지 못했습니다. API 키와 인터넷 연결 상태를 확인해 주세요.",
        True,
    ),
    "model_not_found": (
        "설정된 AI 모델을 찾을 수 없습니다. 모델 이름과 API 버전 설정을 확인해 주세요.",
        False,
    ),
    "bad_request": (
        "AI 서비스가 요청을 처리하지 못했습니다. 입력 내용을 조금 바꿔 다시 시도해 주세요.",
        True,
    ),
    "blocked": (
        "AI 서비스의 안전 필터에 의해 이 업무는 분석되지 않았습니다. 담당자가 직접 확인해 주세요.",
        False,
    ),
    "incomplete_response": (
        "AI 응답에 일부 판단 결과가 빠져 있습니다. 다시 시도해 주세요.",
        True,
    ),
    "server_error": (
        "AI 서비스에 일시적인 문제가 발생했습니다. 잠시 후 다시 시도해 주세요.",
        True,
    ),
    "unknown": ("알 수 없는 오류로 분석하지 못했습니다. 다시 시도해 주세요.", True),
}


def make_error(code: str) -> TaskError:
    message, retryable = ERROR_MESSAGES.get(code, ERROR_MESSAGES["unknown"])
    return TaskError(code=code, message=message, retryable=retryable)


def classify_exception(exc: BaseException) -> str:
    """SDK 예외를 오류 코드로 분류. 요청 원문은 절대 다루지 않습니다."""
    if isinstance(exc, DecisionParseError):
        return "blocked" if str(exc) == "blocked" else "incomplete_response"
    if isinstance(exc, asyncio.TimeoutError):
        return "timeout"

    name = type(exc).__name__
    status = getattr(exc, "status_code", None)
    body = str(getattr(exc, "body", "") or "")

    if name == "APITimeoutError":
        return "timeout"
    if name == "APIConnectionError":
        return "network"
    if status is not None:
        # Google은 잘못된 키에 400 + API_KEY_INVALID 를 돌려줍니다.
        if status in (401, 403) or "API_KEY_INVALID" in body or "PERMISSION_DENIED" in body:
            return "auth_failed"
        if status == 429:
            return "rate_limited"
        if status == 404:
            return "model_not_found"
        if status == 408:
            return "timeout"
        if 400 <= status < 500:
            return "bad_request"
        if status >= 500:
            return "server_error"
    # httpx 계열 직접 예외
    if "Timeout" in name:
        return "timeout"
    if "Connect" in name or "Network" in name:
        return "network"
    return "unknown"


# ─────────────────────────────────────────────────────────────────────────────
# 호출
# ─────────────────────────────────────────────────────────────────────────────


_WEEKDAYS = "월화수목금토일"


def build_input(text: str, reference_date: Optional[date]) -> str:
    """업무 한 건의 공유 입력. 기준일이 있으면 맨 앞에 붙입니다(날짜가 적힌 요청의 시급성 판단용)."""
    if reference_date is None:
        return text
    d = reference_date
    return f"[기준일] {d.year}년 {d.month}월 {d.day}일 ({_WEEKDAYS[d.weekday()]})\n[업무 요청]\n{text}"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DecisionsService:
    def __init__(self, settings: Settings, client: Optional[Any] = None):
        self.settings = settings
        self._client = client
        self._semaphore = asyncio.Semaphore(settings.max_concurrency)

    def _get_client(self) -> Any:
        if self._client is None:
            from google import genai

            self._client = genai.Client(
                api_key=self.settings.gemini_api_key,
                http_options={"api_version": self.settings.gemini_api_version},
            )
        return self._client

    async def analyze_one(self, task: TaskIn, reference_date: Optional[date] = None) -> TaskResult:
        ref = reference_date.isoformat() if reference_date else None
        if not self.settings.api_key_configured and self._client is None:
            return TaskResult(
                id=task.id,
                text=task.text,
                status="error",
                source="gemini",
                error=make_error("no_api_key"),
                reference_date=ref,
                analyzed_at=_now(),
            )

        async with self._semaphore:
            try:
                client = self._get_client()
                response = await asyncio.wait_for(
                    client.aio.decisions.create(
                        model=self.settings.gemini_model,
                        input=build_input(task.text, reference_date),
                        questions=build_api_questions(),
                        timeout=self.settings.request_timeout_seconds,
                    ),
                    # SDK 자체 재시도(429·5xx)까지 고려한 전체 상한
                    timeout=self.settings.request_timeout_seconds * 3,
                )
                answers = parse_answers(response)
            except Exception as exc:  # noqa: BLE001 — 모든 오류를 사용자 메시지로 변환
                code = classify_exception(exc)
                # 요청 원문·예외 본문은 로그에 남기지 않습니다(상태 코드만 기록).
                logger.warning(
                    "decision failed code=%s exc=%s status=%s",
                    code,
                    type(exc).__name__,
                    getattr(exc, "status_code", "-"),
                )
                return TaskResult(
                    id=task.id,
                    text=task.text,
                    status="error",
                    source="gemini",
                    error=make_error(code),
                    model=self.settings.gemini_model,
                    reference_date=ref,
                    analyzed_at=_now(),
                )

        return TaskResult(
            id=task.id,
            text=task.text,
            status="ok",
            source="gemini",
            answers=answers,
            model=self.settings.gemini_model,
            reference_date=ref,
            analyzed_at=_now(),
        )

    async def analyze_many(self, tasks: list[TaskIn], reference_date: Optional[date] = None) -> list[TaskResult]:
        # 업무마다 독립 요청. 세마포어로 동시 처리 수를 제한합니다.
        return list(await asyncio.gather(*(self.analyze_one(t, reference_date) for t in tasks)))
