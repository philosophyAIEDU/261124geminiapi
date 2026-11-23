import httpx
import pytest

from app.decisions import QUESTIONS, build_api_questions, classify_exception, parse_answers, DecisionParseError
from tests.conftest import good_response, make_client


def test_api_question_shape_matches_sdk_contract():
    qs = build_api_questions()
    assert set(qs) == set(QUESTIONS)
    for q in qs.values():
        assert set(q) == {"type", "instructions", "criteria"}  # 'title' 등 화면용 필드는 보내지 않음
    assert qs["category"]["type"] == "choice" and len(qs["category"]["criteria"]) == 6
    assert qs["urgency"]["type"] == "score" and len(qs["urgency"]["criteria"]) == 4
    assert set(qs["info_sufficient"]["criteria"]) == {"true_description", "false_description"}


def test_parse_keeps_continuous_score():
    a = parse_answers(good_response())
    assert a.urgency.score == pytest.approx(1.87)  # 정수로 바꾸지 않음
    assert a.category.choice == "dept_admin"
    assert a.info_sufficient.noul == 0.9


def test_parse_accepts_sdk_model_objects():
    from google.genai._gaos.types.decisions.createdecisionresponse import CreateDecisionResponse
    resp = CreateDecisionResponse.model_validate(good_response())
    assert parse_answers(resp).urgency.probabilities["2"] == pytest.approx(0.61)


def test_missing_answer_and_block():
    r = good_response(); del r["answers"]["urgency"]
    with pytest.raises(DecisionParseError):
        parse_answers(r)
    with pytest.raises(DecisionParseError) as e:
        parse_answers({"prompt_feedback": {"block_reason": "safety"}})
    assert classify_exception(e.value) == "blocked"


class FakeStatusErr(Exception):
    def __init__(self, status, body=""):
        self.status_code = status; self.body = body


@pytest.mark.parametrize("exc,code", [
    (FakeStatusErr(400, "{'reason': 'API_KEY_INVALID'}"), "auth_failed"),
    (FakeStatusErr(403), "auth_failed"),
    (FakeStatusErr(429), "rate_limited"),
    (FakeStatusErr(404), "model_not_found"),
    (FakeStatusErr(503), "server_error"),
    (FakeStatusErr(400, "bad"), "bad_request"),
    (httpx.ConnectError("x"), "network"),
    (httpx.ReadTimeout("x"), "timeout"),
])
def test_classify(exc, code):
    assert classify_exception(exc) == code


def test_classify_real_sdk_errors():
    from google.genai import _interactions_errors as E
    req = httpx.Request("POST", "https://x")
    assert classify_exception(E.APITimeoutError(request=req)) == "timeout"
    assert classify_exception(E.APIConnectionError(message="m", request=req)) == "network"


def test_partial_failure_keeps_successes():
    def behaviour(kw):
        return FakeStatusErr(429) if "실패" in kw["input"] else good_response()
    client, fake = make_client(behaviour)
    r = client.post("/api/analyze", json={"tasks": [{"id": "1", "text": "성공 업무"}, {"id": "2", "text": "실패 업무"}]})
    assert r.status_code == 200
    res = {x["id"]: x for x in r.json()["results"]}
    assert res["1"]["status"] == "ok" and res["1"]["source"] == "gemini"
    assert res["2"]["status"] == "error" and res["2"]["error"]["code"] == "rate_limited"
    assert res["2"]["error"]["retryable"] is True
    # 업무마다 독립 요청, 모델과 질문 구조 확인
    assert len(fake.decisions.calls) == 2
    call = fake.decisions.calls[0]
    assert call["model"] == "gemini-decision-1" and set(call["questions"]) == set(QUESTIONS)


def test_no_api_key_reports_error_not_success():
    from fastapi.testclient import TestClient
    from app.config import Settings
    from app.main import create_app
    c = TestClient(create_app(Settings(gemini_api_key="")))
    r = c.post("/api/analyze", json={"tasks": [{"id": "1", "text": "업무"}]})
    assert r.json()["results"][0]["error"]["code"] == "no_api_key"
    assert c.get("/api/health").json()["api_key_configured"] is False
