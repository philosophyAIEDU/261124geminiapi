"""모의 분석 (API 키 없이 화면을 체험하기 위한 기능).

⚠️ 실제 Gemini Decisions API 판단이 아닙니다.
간단한 키워드 규칙으로 '실제 API와 같은 모양'의 응답을 만들 뿐이며,
결과에는 항상 source="mock" 이 붙어 화면과 CSV에 '모의 결과'로 표시됩니다.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Optional

from .decisions import CATEGORY_OPTIONS, parse_answers
from .schemas import TaskIn, TaskResult

_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "dept_admin": ["학과 회의", "학과 행사", "학과", "회의 자료", "참석 여부"],
    "course_admin": ["강의계획서", "수업 일정", "강의 자료", "교육과정", "시간표"],
    "research_admin": ["연구비", "증빙", "영수증", "연구 과제", "협약", "연구 보고서", "공동연구"],
    "student_support": ["수강신청", "졸업", "학적", "학생 문의", "휴학", "복학"],
    "facility_it": ["프로젝터", "강의실", "LMS", "네트워크", "와이파이", "컴퓨터", "재생 오류"],
}

_URGENT_WORDS = ["내일", "오늘", "지금", "현재 진행 중", "작동하지 않", "고장", "중단", "이미 지난"]
_SOON_WORDS = ["다음 주", "이번 주", "보완 요청", "오류", "기한까지", "마감"]
_DEADLINE_WORDS = ["내일", "오늘", "다음 주", "이번 주", "월요일", "화요일", "수요일", "목요일",
                   "금요일", "다음 달", "현재 진행 중", "오전", "오후", "일까지"]
_VAGUE_WORDS = ["구체적인 설명은 없", "최대한 빨리", "중요한 자료", "확인해 달라"]
_SENSITIVE_WORDS = ["학번", "연락처", "전화번호", "010-", "@", "성적", "주민", "주소"]


def _contains(text: str, words: list[str]) -> bool:
    return any(w in text for w in words)


def _noul(p: float) -> dict:
    p = min(0.99, max(0.01, p))
    return {"type": "noul", "noul": round(p, 4), "confidence": round(max(p, 1 - p), 4)}


def mock_answers(text: str) -> dict:
    vague = _contains(text, _VAGUE_WORDS) or len(text.strip()) < 12

    hits = {cid: sum(1 for w in words if w in text) for cid, words in _CATEGORY_KEYWORDS.items()}
    best = max(hits, key=hits.get)
    if vague or hits[best] == 0:
        best = "other_review"
    probs = {cid: 0.03 for cid in CATEGORY_OPTIONS}
    probs[best] = 0.62 if best == "other_review" else 0.78
    if best != "other_review":
        probs["other_review"] = 0.07
    total = sum(probs.values())
    probs = {k: round(v / total, 4) for k, v in probs.items()}

    if _contains(text, _URGENT_WORDS):
        levels = [0.01, 0.04, 0.13, 0.82]
    elif _contains(text, _SOON_WORDS):
        levels = [0.03, 0.12, 0.78, 0.07]
    elif vague:
        levels = [0.1, 0.3, 0.35, 0.25]
    else:
        levels = [0.08, 0.81, 0.09, 0.02]
    score = sum(i * p for i, p in enumerate(levels))

    deadline = _contains(text, _DEADLINE_WORDS) or bool(re.search(r"\d{1,2}월\s*\d{1,2}일", text))
    info = 0.25 if vague else (0.88 if deadline else 0.83)

    return {
        "answers": {
            "info_sufficient": _noul(info),
            "deadline_or_impact_stated": _noul(0.85 if deadline else 0.2),
            "ambiguous": _noul(0.8 if vague else 0.15),
            "sensitive_info": _noul(0.75 if _contains(text, _SENSITIVE_WORDS) else 0.06),
            "category": {
                "type": "choice",
                "choice": max(probs, key=probs.get),
                "probabilities": probs,
                "confidence": max(probs.values()),
            },
            "urgency": {
                "type": "score",
                "score": round(score, 4),
                "probabilities": {str(i): p for i, p in enumerate(levels)},
                "legend": {},
                "confidence": max(levels),
            },
        }
    }


def mock_analyze(task: TaskIn, reference_date: Optional[date] = None) -> TaskResult:
    return TaskResult(
        id=task.id,
        text=task.text,
        status="ok",
        source="mock",
        answers=parse_answers(mock_answers(task.text)),
        model="mock-keyword-rules",
        reference_date=reference_date.isoformat() if reference_date else None,
        analyzed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
