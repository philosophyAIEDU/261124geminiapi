import io
import logging

from tests.conftest import make_client


def test_health_does_not_leak_key(client_and_fake):
    c, _ = client_and_fake
    body = c.get("/api/health").text
    assert "test-key" not in body
    assert c.get("/api/health").json()["api_version"] == "v1beta"


def test_mock_mode_labelled(client_and_fake):
    c, fake = client_and_fake
    r = c.post("/api/analyze", json={"mode": "mock", "tasks": [{"id": "3", "text": "내일 오전 강의에서 사용할 프로젝터가 작동하지 않습니다."}]})
    res = r.json()["results"][0]
    assert res["source"] == "mock" and res["answers"]["category"]["choice"] == "facility_it"
    assert fake.decisions.calls == []  # 모의 분석은 외부 API를 호출하지 않음


def test_mock_mode_can_be_disabled():
    c, _ = make_client(enable_demo_mode=False)
    r = c.post("/api/analyze", json={"mode": "mock", "tasks": [{"id": "1", "text": "x"}]})
    assert r.status_code == 403


def test_validation_does_not_echo_input(client_and_fake):
    c, _ = client_and_fake
    r = c.post("/api/analyze", json={"tasks": [{"id": "", "text": "비밀원문"}]})
    assert r.status_code == 422 and "비밀원문" not in r.text


def test_limits(client_and_fake):
    c, _ = client_and_fake
    r = c.post("/api/analyze", json={"tasks": [{"id": "1", "text": "가" * 2001}]})
    assert r.status_code == 400
    r = c.post("/api/analyze", json={"tasks": [{"id": str(i), "text": "x"} for i in range(101)]})
    assert r.status_code == 400


def test_rate_limit():
    c, _ = make_client(rate_limit_tasks_per_minute=3)
    t = {"tasks": [{"id": "1", "text": "a"}, {"id": "2", "text": "b"}]}
    assert c.post("/api/analyze", json=t).status_code == 200
    assert c.post("/api/analyze", json=t).status_code == 429


def test_access_code():
    c, _ = make_client(app_access_code="secret")
    t = {"tasks": [{"id": "1", "text": "a"}]}
    assert c.post("/api/analyze", json=t).status_code == 401
    assert c.post("/api/analyze", json=t, headers={"X-Access-Code": "secret"}).status_code == 200
    assert c.get("/api/health").json()["auth_required"] is True


def test_no_raw_text_in_logs(client_and_fake, caplog):
    c, _ = client_and_fake
    with caplog.at_level(logging.DEBUG):
        c.post("/api/analyze", json={"tasks": [{"id": "1", "text": "로그금지원문"}]})
    assert "로그금지원문" not in caplog.text


def test_csv_upload_endpoint(client_and_fake):
    c, _ = client_and_fake
    data = "﻿ID,업무 내용\n001,학과 회의 자료\n".encode("utf-8")
    r = c.post("/api/csv/parse", files={"file": ("a.csv", io.BytesIO(data), "text/csv")})
    assert r.status_code == 200 and r.json()["tasks"][0]["text"] == "학과 회의 자료"
    r = c.post("/api/csv/parse", files={"file": ("a.xlsx", io.BytesIO(data), "text/csv")})
    assert r.status_code == 400
    big = b"a" * (1_048_576 + 10)
    r = c.post("/api/csv/parse", files={"file": ("a.csv", io.BytesIO(big), "text/csv")})
    assert r.status_code == 413


def test_export_and_sample(client_and_fake):
    c, _ = client_and_fake
    r = c.post("/api/export", json={"rows": [{"id": "1", "text": "=HYPERLINK(\"x\")", "ai_category": "학과 행정"}]})
    body = r.content.decode("utf-8")
    assert body.startswith("﻿") and "'=HYPERLINK" in body
    s = c.get("/api/sample-csv").content.decode("utf-8-sig")
    assert s.splitlines()[0] == "ID,업무 내용" and len(s.splitlines()) == 11


def test_csv_column_choice_flow(client_and_fake):
    c, _ = client_and_fake
    data = "작성일,작성자,학번,제목,내용\n11-30,홍길동,2025000001,과제 제출 오류,LMS에 업로드가 안 됩니다\n".encode("utf-8")
    r = c.post("/api/csv/parse", files={"file": ("lms.csv", io.BytesIO(data), "text/csv")})
    j = r.json()
    assert r.status_code == 200 and j["needs_column_choice"] and j["tasks"] == []
    assert {"작성자", "학번"} <= set(j["sensitive_columns"]) and j["suggested_columns"] == ["제목", "내용"]
    r = c.post("/api/csv/parse", files={"file": ("lms.csv", io.BytesIO(data), "text/csv")}, data={"columns": '["제목","내용"]'})
    j = r.json()
    assert not j["needs_column_choice"] and j["tasks"][0]["text"] == "제목: 과제 제출 오류 / 내용: LMS에 업로드가 안 됩니다"
    assert "홍길동" not in r.text.split('"tasks"')[1].split('"warnings"')[0]
    r = c.post("/api/csv/parse", files={"file": ("lms.csv", io.BytesIO(data), "text/csv")}, data={"columns": "not json"})
    assert r.status_code == 400


def test_reference_date_is_sent_as_input_prefix(client_and_fake):
    c, fake = client_and_fake
    r = c.post("/api/analyze", json={"reference_date": "2026-11-30", "tasks": [{"id": "1", "text": "12월 2일까지 제출"}]})
    assert r.json()["results"][0]["reference_date"] == "2026-11-30"
    sent = fake.decisions.calls[0]["input"]
    assert sent.startswith("[기준일] 2026년 11월 30일 (월)") and sent.endswith("12월 2일까지 제출")
    r = c.post("/api/analyze", json={"tasks": [{"id": "2", "text": "그냥 업무"}]})
    assert fake.decisions.calls[1]["input"] == "그냥 업무"
    assert c.post("/api/analyze", json={"reference_date": "1900-01-01", "tasks": [{"id": "3", "text": "x"}]}).status_code == 400
