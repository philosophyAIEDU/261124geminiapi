import pytest

from app.csv_service import CsvError, parse_tasks_csv, sanitize_cell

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
    ("ID,내용\n1,a\n".encode(), "업무 내용"),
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
