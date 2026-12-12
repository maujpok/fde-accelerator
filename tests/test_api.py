from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "ticket-classifier",
    }


def test_classify_fraud_ticket():
    response = client.post(
        "/tickets/classify",
        json={
            "id": 1,
            "message": "Someone stole my credit card",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data == {
        "ticket_id": 1,
        "category": "fraud",
        "priority": "critical",
        "department": "finance",
        "requires_human_review": True,
    }


def test_reject_empty_message():
    response = client.post(
        "/tickets/classify",
        json={
            "id": 2,
            "message": "",
        },
    )
    assert response.status_code == 422


def test_reject_whitespace_message():
    response = client.post(
        "/tickets/classify",
        json={
            "id": 3,
            "message": "   ",
        },
    )
    assert response.status_code == 422


def test_negative_ticket_id():
    response = client.post(
        "/tickets/classify",
        json={
            "id": -1,
            "message": "This is a valid message",
        },
    )
    assert response.status_code == 422


def test_invalid_ticket_id_type():
    response = client.post(
        "/tickets/classify",
        json={
            "id": "invalid",
            "message": "This is a valid message",
        },
    )
    assert response.status_code == 422


def test_fraud_billing_combination():
    response = client.post(
        "/tickets/classify",
        json={
            "id": 4,
            "message": "I was charged twice after someone stole my credit card",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data == {
        "ticket_id": 4,
        "category": "fraud",
        "priority": "critical",
        "department": "finance",
        "requires_human_review": True,
    }
