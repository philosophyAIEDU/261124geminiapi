"""CSV 업로드 해석과 안전한 CSV 내보내기."""

from __future__ import annotations

import csv
import io
import re

from .schemas import ExportRow, ParsedTask

TEXT_COLUMN = "업무 내용"
ID_COLUMN = "ID"

# 엑셀에서 저장한 한국어 CSV는 UTF-8(BOM) 또는 CP949(EUC-KR)인 경우가 대부분입니다.
_ENCODINGS = ("utf-8-sig", "cp949")


class CsvError(Exception):
    """사용자에게 그대로 보여줄 수 있는 쉬운 한국어 메시지를 담습니다."""


def _norm(header: str) -> str:
    return re.sub(r"\s+", "", (header or "").replace("﻿", "")).lower()


def decode_bytes(data: bytes) -> tuple[str, str]:
    for enc in _ENCODINGS:
        try:
            return data.decode(enc), ("UTF-8" if enc == "utf-8-sig" else "CP949(EUC-KR)")
        except UnicodeDecodeError:
            continue
    raise CsvError(
        "파일의 한국어 인코딩을 읽을 수 없습니다. 엑셀에서 '다른 이름으로 저장 → CSV UTF-8(쉼표로 분리)'로 저장한 뒤 다시 올려 주세요."
    )


# 열 이름에 이런 말이 들어 있으면 개인정보가 담겼을 수 있는 열로 봅니다(선택 시 경고).
_SENSITIVE_HINTS = ("보낸사람", "받는사람", "참조", "주소", "메일", "email", "e-mail", "작성자", "이름", "성명",
                    "학번", "연락처", "전화", "휴대", "핸드폰", "주민", "생년", "사번", "담당자")
# 업무 내용으로 쓰기 좋은 열 이름 (처음부터 선택해 둠)
_SUGGEST_HINTS = ("제목", "본문", "내용", "요청", "업무", "할일", "처리기한", "기한", "마감", "강좌", "과목", "건명")


class ColumnChoiceNeeded(Exception):
    """'업무 내용' 열이 없어 사용자가 열을 골라야 하는 경우."""

    def __init__(self, headers: list[str], sample_rows: list[list[str]], suggested: list[str], sensitive: list[str]):
        super().__init__("column choice needed")
        self.headers, self.sample_rows, self.suggested, self.sensitive = headers, sample_rows, suggested, sensitive


def _display_headers(raw: list[str]) -> list[str]:
    out = []
    for i, h in enumerate(raw):
        h = (h or "").replace("\ufeff", "").strip()
        out.append(h or f"{i + 1}번째 열")
    return out


def classify_headers(headers: list[str]) -> tuple[list[str], list[str]]:
    sensitive = [h for h in headers if any(k in _norm(h) for k in _SENSITIVE_HINTS)]
    suggested = [h for h in headers if h not in sensitive and any(k in _norm(h) for k in _SUGGEST_HINTS)]
    return suggested, sensitive


def parse_tasks_csv(
    data: bytes, *, max_tasks: int, max_length: int, columns: list[str] | None = None
) -> tuple[list[ParsedTask], str, list[str]]:
    """CSV를 업무 목록으로 바꿉니다.

    - '업무 내용' 열이 있으면 그 열을 씁니다.
    - columns 를 주면 그 열들을 '열 이름: 값' 형태로 이어 붙여 업무 내용으로 씁니다.
    - 둘 다 아니면 ColumnChoiceNeeded 를 던져 화면에서 열을 고르게 합니다.
    """
    if not data or not data.strip():
        raise CsvError("빈 파일입니다. 업무 내용이 들어 있는 CSV 파일을 올려 주세요.")
    if b"\x00" in data[:4096] or data[:2] == b"PK":
        raise CsvError("CSV 형식의 텍스트 파일이 아닙니다. 엑셀 파일(.xlsx)이라면 'CSV UTF-8'로 저장한 뒤 올려 주세요.")

    text, encoding = decode_bytes(data)
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel

    try:
        rows = [r for r in csv.reader(io.StringIO(text), dialect)]
    except csv.Error as exc:
        raise CsvError("CSV 파일 형식이 올바르지 않습니다. 따옴표나 쉼표가 깨진 줄이 없는지 확인해 주세요.") from exc

    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        raise CsvError("빈 파일입니다. 업무 내용이 들어 있는 CSV 파일을 올려 주세요.")

    headers = _display_headers(rows[0])
    norm = [_norm(h) for h in headers]
    text_key, id_key = _norm(TEXT_COLUMN), _norm(ID_COLUMN)
    body = rows[1:]

    if columns:
        picked: list[int] = []
        for col in columns:
            key = _norm(col)
            if key not in norm:
                raise CsvError(f"선택한 열 '{col}'을(를) 파일에서 찾을 수 없습니다. 파일을 다시 올려 주세요.")
            if norm.index(key) not in picked:
                picked.append(norm.index(key))
    elif text_key in norm:
        picked = [norm.index(text_key)]
    else:
        suggested, sensitive = classify_headers(headers)
        sample = [[(r[i].strip()[:80] if i < len(r) else "") for i in range(len(headers))] for r in body[:3]]
        raise ColumnChoiceNeeded(headers, sample, suggested, sensitive)

    # ID 열: 'ID'가 없으면 목록에 흔한 '번호'·'순번'·'No'를 ID로 씁니다(원본과 맞춰 보기 쉽게).
    i_idx = next((norm.index(k) for k in (id_key, "번호", "순번", "no", "no.") if k in norm and norm.index(k) not in picked), None)
    label_parts = len(picked) > 1

    warnings: list[str] = []
    tasks: list[ParsedTask] = []
    seen: set[str] = set()
    skipped_empty = 0

    for line_no, row in enumerate(body, start=2):
        parts = [(headers[i], row[i].strip()) for i in picked if i < len(row) and row[i].strip()]
        if not parts:
            skipped_empty += 1
            continue
        content = " / ".join(f"{h}: {v}" for h, v in parts) if label_parts else parts[0][1]
        if len(content) > max_length:
            raise CsvError(
                f"{line_no}번째 줄의 업무 내용이 너무 깁니다({len(content):,}자). 한 업무는 {max_length:,}자 이하로 입력해 주세요."
            )
        raw_id = (row[i_idx].strip() if i_idx is not None and i_idx < len(row) else "")[:64]
        task_id = raw_id or f"T{len(tasks) + 1:03d}"
        if task_id in seen:
            base, n = task_id, 2
            while f"{base}-{n}" in seen:
                n += 1
            warnings.append(f"ID '{base}'가 중복되어 '{base}-{n}'(으)로 바꾸었습니다.")
            task_id = f"{base}-{n}"
        seen.add(task_id)
        tasks.append(ParsedTask(id=task_id, text=content))
        if len(tasks) > max_tasks:
            raise CsvError(f"한 번에 최대 {max_tasks}건까지 분석할 수 있습니다. 파일을 나누어 올려 주세요.")

    if not tasks:
        raise CsvError("업무 내용으로 고른 열에 내용이 있는 줄이 없습니다.")
    if skipped_empty:
        warnings.append(f"업무 내용이 비어 있는 {skipped_empty}개 줄은 건너뛰었습니다.")
    if i_idx is None:
        warnings.append("ID 열이 없어 ID를 자동으로 만들었습니다(T001, T002 …).")
    if columns:
        used = [headers[i] for i in picked]
        warnings.append(f"업무 내용으로 쓴 열: {', '.join(used)}")
        _, sensitive = classify_headers(used)
        if sensitive:
            warnings.append(f"개인정보가 들어 있을 수 있는 열을 골랐습니다: {', '.join(sensitive)}. 분석 전에 꼭 확인해 주세요.")
    return tasks, encoding, warnings


# ── 내보내기 ────────────────────────────────────────────────────────────────

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n", "|", "%")


def sanitize_cell(value: object) -> str:
    """CSV Formula Injection 방지: 수식으로 해석될 수 있는 값 앞에 작은따옴표를 붙입니다."""
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.4f}"
    s = str(value)
    if s and s[0] in _FORMULA_PREFIXES:
        return "'" + s
    return s


EXPORT_COLUMNS: list[tuple[str, str]] = [
    ("id", "ID"),
    ("text", "업무 내용"),
    ("source", "분석 방식"),
    ("status", "분석 상태"),
    ("reference_date", "기준일"),
    ("ai_category", "AI 업무 유형"),
    ("ai_category_confidence", "AI 유형 신뢰도"),
    ("ai_info_sufficient", "AI 정보 충분 여부"),
    ("ai_info_probability", "정보 충분 확률(예)"),
    ("ai_urgency_score", "AI 시급성 점수(0~3 연속값)"),
    ("ai_urgency_level", "AI 시급성 단계"),
    ("ai_urgency_confidence", "AI 시급성 신뢰도"),
    ("ai_sensitive_probability", "민감정보 가능성(확률)"),
    ("overall_confidence", "종합 신뢰도(최솟값)"),
    ("review_band", "검토 구분"),
    ("review_reasons", "검토 사유(앱 규칙)"),
    ("human_category", "담당자 수정 업무 유형"),
    ("human_urgency", "담당자 수정 시급성"),
    ("human_reviewed", "검토 완료"),
    ("human_note", "담당자 메모"),
    ("error_message", "오류 안내"),
]


def build_export_csv(rows: list[ExportRow]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    writer.writerow([label for _, label in EXPORT_COLUMNS])
    for row in rows:
        data = row.model_dump()
        writer.writerow([sanitize_cell(data.get(key)) for key, _ in EXPORT_COLUMNS])
    # 엑셀에서 한글이 깨지지 않도록 UTF-8 BOM 포함
    return ("﻿" + buf.getvalue()).encode("utf-8")


def sample_csv_bytes() -> bytes:
    from .sample_data import SAMPLE_TASKS

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow([ID_COLUMN, TEXT_COLUMN])
    for t in SAMPLE_TASKS:
        writer.writerow([t["id"], t["text"]])
    return ("﻿" + buf.getvalue()).encode("utf-8")
