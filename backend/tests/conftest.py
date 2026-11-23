import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.decisions import DecisionsService
from app.main import create_app


def good_response(**over):
    answers = {
        "info_sufficient": {"type": "noul", "noul": 0.9, "confidence": 0.9},
        "deadline_or_impact_stated": {"type": "noul", "noul": 0.8, "confidence": 0.8},
        "ambiguous": {"type": "noul", "noul": 0.1, "confidence": 0.9},
        "sensitive_info": {"type": "noul", "noul": 0.05, "confidence": 0.95},
        "category": {"type": "choice", "choice": "dept_admin", "confidence": 0.82,
                     "probabilities": {"dept_admin": 0.82, "course_admin": 0.05, "research_admin": 0.03,
                                       "student_support": 0.03, "facility_it": 0.02, "other_review": 0.05}},
        "urgency": {"type": "score", "score": 1.87, "confidence": 0.61,
                    "probabilities": {"0": 0.02, "1": 0.2, "2": 0.61, "3": 0.17},
                    "legend": {"0": "a", "1": "b", "2": "c", "3": "d"}},
    }
    answers.update(over)
    return {"answers": answers}


class FakeDecisions:
    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        b = self.behaviour(kwargs) if callable(self.behaviour) else self.behaviour
        if isinstance(b, BaseException):
            raise b
        return b


class FakeClient:
    def __init__(self, behaviour):
        self.decisions = FakeDecisions(behaviour)
        self.aio = self


def make_client(behaviour=None, **settings_over):
    settings = Settings(gemini_api_key="test-key", **settings_over)
    fake = FakeClient(behaviour if behaviour is not None else good_response())
    service = DecisionsService(settings, client=fake)
    return TestClient(create_app(settings, service)), fake


@pytest.fixture
def client_and_fake():
    return make_client()
