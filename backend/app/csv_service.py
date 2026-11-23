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


def parse_tasks_csv(
    data: bytes, *, max_tasks: int, max_length: int
) -> tuple[list[ParsedTask], str, list[str]]:
    if not data or not data.strip():
        raise CsvError("빈 파일입니다. 업무 내용이 들어 있는 CSV 파일을 올려 주세요.")
    if b"\x00" in data[:4096]:
        raise CsvError("CSV 형식의 텍스트 파일이 아닙니다. 엑셀 파일(.xlsx)이라면 CSV로 저장한 뒤 올려 주세요.")

    text, encoding = decode_bytes(data)
    try:
        sample = text[:4096]
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel

    reader = csv.reader(io.StringIO(text), dialect)
    try:
        rows = [r for r in reader]
    except csv.Error as exc:
        raise CsvError("CSV 파일 형식이 올바르지 않습니다. 따옴표나 쉼표가 깨진 줄이 없는지 확인해 주세요.") from exc

    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        raise CsvError("빈 파일입니다. 업무 내용이 들어 있는 CSV 파일을 올려 주세요.")

    header = [_norm(h) for h in rows[0]]
    text_key, id_key = _norm(TEXT_COLUMN), _norm(ID_COLUMN)
    if text_key not in header:
        raise CsvError(
            f"'{TEXT_COLUMN}' 열을 찾을 수 없습니다. 첫 줄(머리글)에 '{TEXT_COLUMN}' 열이 있어야 합니다. 예시 CSV 파일을 내려받아 형식을 확인해 주세요."
        )
    t_idx = header.index(text_key)
    i_idx = header.index(id_key) if id_key in header else None

    body = rows[1:]
    warnings: list[str] = []
    tasks: list[ParsedTask] = []
    seen: set[str] = set()
    skipped_empty = 0

    for line_no, row in enumerate(body, start=2):
        content = row[t_idx].strip() if t_idx < len(row) else ""
        if not content:
            skipped_empty += 1
            continue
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
            raise CsvError(
                f"한 번에 최대 {max_tasks}건까지 분석할 수 있습니다. 파일을 나누어 올려 주세요."
            )

    if not tasks:
        raise CsvError(f"'{TEXT_COLUMN}' 열에 내용이 있는 줄이 없습니다.")
    if skipped_empty:
        warnings.append(f"업무 내용이 비어 있는 {skipped_empty}개 줄은 건너뛰었습니다.")
    if i_idx is None:
        warnings.append("ID 열이 없어 ID를 자동으로 만들었습니다(T001, T002 …).")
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
