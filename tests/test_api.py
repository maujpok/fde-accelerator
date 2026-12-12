from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from fde_accelerator.api import app
from fde_accelerator.dependencies import TicketClassifier, get_ticket_classifier
from fde_accelerator.models import Classification, Ticket

client = TestClient(app)


@pytest.fixture(autouse=True)
def use_rules(monkeypatch):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "rules")


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "ticket-classifier",
    }


@pytest.mark.parametrize(
    ("message", "category", "priority", "department", "requires_human_review"),
    [
        ("Someone stole my credit card", "fraud", "critical", "finance", True),
        ("My application crashes", "technical", "high", "engineering", True),
        ("I cannot log into my account", "technical", "high", "support", False),
        ("I was charged twice", "billing", "medium", "finance", True),
        ("How can I update my address?", "general", "low", "support", False),
        ("What are your opening hours?", "general", "medium", "support", True),
        (
            "I was charged twice after someone stole my credit card",
            "fraud",
            "critical",
            "finance",
            True,
        ),
    ],
    ids=[
        "fraud",
        "technical-crash",
        "technical-login",
        "billing",
        "general",
        "fallback",
        "fraud-before-billing",
    ],
)
def test_classify_ticket(
    message, category, priority, department, requires_human_review
):
    response = client.post(
        "/tickets/classify",
        json={"id": 42, "message": message},
    )
    assert response.status_code == 200
    assert response.json() == {
        "ticket_id": 42,
        "category": category,
        "priority": priority,
        "department": department,
        "requires_human_review": requires_human_review,
    }


@pytest.mark.parametrize(
    ("payload", "field", "error_type"),
    [
        ({"id": 1}, "message", "missing"),
        ({"message": "Hello"}, "id", "missing"),
        ({"id": 1, "message": ""}, "message", "string_too_short"),
        ({"id": 1, "message": "   "}, "message", "string_too_short"),
        ({"id": -1, "message": "Hello"}, "id", "greater_than"),
        ({"id": "invalid", "message": "Hello"}, "id", "int_parsing"),
    ],
    ids=[
        "missing-message",
        "missing-id",
        "empty",
        "blank",
        "negative-id",
        "invalid-id",
    ],
)
def test_reject_invalid_ticket(payload, field, error_type):
    response = client.post("/tickets/classify", json=payload)

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", field]
    assert error["type"] == error_type


def test_classify_uses_injected_classifier(monkeypatch):
    classifier = Mock(spec=TicketClassifier)
    expected = Classification(
        ticket_id=7,
        category="general",
        priority="low",
        department="support",
        requires_human_review=False,
    )
    classifier.classify.return_value = expected
    monkeypatch.setitem(
        app.dependency_overrides, get_ticket_classifier, lambda: classifier
    )

    response = client.post(
        "/tickets/classify",
        json={"id": 7, "message": "  I was charged twice  "},
    )

    assert response.status_code == 200
    assert response.json() == expected.model_dump()
    classifier.classify.assert_called_once_with(
        Ticket(id=7, message="I was charged twice")
    )
