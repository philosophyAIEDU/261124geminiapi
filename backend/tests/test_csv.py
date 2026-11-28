import pytest

from app.csv_service import ColumnChoiceNeeded, CsvError, parse_tasks_csv, sanitize_cell

P = dict(max_tasks=100, max_length=2000)


def test_utf8_bom():
    tasks, enc, _ = parse_tasks_csv("﻿ID,업무 내용\n001,가\n002,나\n".encode("utf-8"), **P)
    assert [t.id for t in tasks] == ["001", "002"] and enc == "UTF-8"


def test_cp949_and_auto_id():
    tasks, enc, warn = parse_tasks_csv("업무 내용\n강의계획서 제출\n\n프로젝터 고장\n".encode("cp949"), **P)
    assert enc.startswith("CP949") and [t.id for t in tasks] == ["T001", "T002"]
    assert any("자동" in w for w in warn)


def test_header_whitespace_and_quotes():
    tasks, _, _ = parse_tasks_csv('id,업무내용\n1,"쉼표, 포함, 내용"\n'.encode(), **P)
    assert tasks[0].text == "쉼표, 포함, 내용"


def test_duplicate_ids():
    tasks, _, warn = parse_tasks_csv("ID,업무 내용\n1,a\n1,b\n".encode(), **P)
    assert [t.id for t in tasks] == ["1", "1-2"] and warn


@pytest.mark.parametrize("data,msg", [
    (b"", "빈 파일"),
    ("ID,업무 내용\n1,\n".encode(), "줄이 없"),
    (b"\xff\xfe\x00\x00garbage", "CSV"),
])
def test_errors(data, msg):
    with pytest.raises(CsvError) as e:
        parse_tasks_csv(data, **P)
    assert msg in str(e.value)


def test_bad_encoding():
    with pytest.raises(CsvError) as e:
        parse_tasks_csv("업무 내용\n가\n".encode("utf-8") + b"\x80\xff\x81", **P)
    assert "인코딩" in str(e.value)


def test_max_tasks():
    rows = "업무 내용\n" + "\n".join(f"업무{i}" for i in range(101))
    with pytest.raises(CsvError):
        parse_tasks_csv(rows.encode(), **P)
    tasks, _, _ = parse_tasks_csv(("업무 내용\n" + "\n".join(f"업무{i}" for i in range(100))).encode(), **P)
    assert len(tasks) == 100


@pytest.mark.parametrize("v,exp", [("=1+1", "'=1+1"), ("+x", "'+x"), ("@SUM", "'@SUM"), ("-2", "'-2"),
                                   ("일반", "일반"), (0.5, "0.5000"), (None, "")])
def test_sanitize(v, exp):
    assert sanitize_cell(v) == exp


MAIL = ("받은 날짜,보낸 사람,보낸 사람 주소,제목,본문\n"
        "2026-11-30,교무처,edu@univ.example,강의계획서 입력 안내,12월 4일까지 입력해 주세요\n"
        "2026-11-30,학생,s@univ.example,,\n").encode("utf-8")


def test_missing_column_asks_for_choice_with_hints():
    with pytest.raises(ColumnChoiceNeeded) as e:
        parse_tasks_csv(MAIL, **P)
    need = e.value
    assert need.headers == ["받은 날짜", "보낸 사람", "보낸 사람 주소", "제목", "본문"]
    assert set(need.sensitive) == {"보낸 사람", "보낸 사람 주소"}
    assert need.suggested == ["제목", "본문"]
    assert need.sample_rows[0][3] == "강의계획서 입력 안내"


def test_chosen_columns_are_labelled_and_joined():
    tasks, _, warn = parse_tasks_csv(MAIL, columns=["제목", "본문"], **P)
    assert tasks[0].text == "제목: 강의계획서 입력 안내 / 본문: 12월 4일까지 입력해 주세요"
    assert len(tasks) == 1 and any("건너뛰" in w for w in warn)
    assert not any("개인정보" in w for w in warn)


def test_single_chosen_column_is_plain_and_sensitive_warns():
    tasks, _, _ = parse_tasks_csv(MAIL, columns=["제목"], **P)
    assert tasks[0].text == "강의계획서 입력 안내"
    _, _, warn = parse_tasks_csv(MAIL, columns=["보낸 사람 주소", "제목"], **P)
    assert any("개인정보" in w for w in warn)


def test_unknown_column_and_xlsx_bytes():
    with pytest.raises(CsvError):
        parse_tasks_csv(MAIL, columns=["없는 열"], **P)
    with pytest.raises(CsvError) as e:
        parse_tasks_csv(b"PK\x03\x04 fake xlsx", **P)
    assert "CSV UTF-8" in str(e.value)


def test_number_column_used_as_id():
    data = "번호,제목\n41,기말 과제 업로드 오류\n40,기말고사 범위\n".encode()
    tasks, _, warn = parse_tasks_csv(data, columns=["제목"], **P)
    assert [t.id for t in tasks] == ["41", "40"] and not any("자동" in w for w in warn)
