import pytest

from fde_accelerator.classifier import classify_ticket
from fde_accelerator.models import Classification, Ticket


@pytest.mark.parametrize(
    ("message", "category", "priority", "department", "requires_human_review"),
    [
        ("I was charged twice", "billing", "medium", "finance", True),
        ("My application crashes", "technical", "high", "engineering", True),
        ("Someone stole my credit card", "fraud", "critical", "finance", True),
        ("I cannot log into my account", "technical", "high", "support", False),
        ("How can I update my address?", "general", "low", "support", False),
        ("I found an unauthorized transaction", "fraud", "critical", "finance", True),
    ],
    ids=[
        "charged-twice",
        "app-crash",
        "stolen-card",
        "cannot-log-in",
        "update-address",
        "unauthorized-transaction",
    ],
)
def test_classifies_known_messages(
    message, category, priority, department, requires_human_review
):
    result = classify_ticket(Ticket(id=42, message=message))

    assert result == Classification(
        ticket_id=42,
        category=category,
        priority=priority,
        department=department,
        requires_human_review=requires_human_review,
    )


@pytest.mark.parametrize("ticket_id", [1, 999])
def test_result_carries_the_ticket_id(ticket_id):
    result = classify_ticket(Ticket(id=ticket_id, message="I was charged twice"))

    assert result.ticket_id == ticket_id


@pytest.mark.parametrize(
    "message",
    ["I WAS CHARGED TWICE", "i was charged twice", "I Was Charged Twice"],
)
def test_matching_ignores_case(message):
    assert classify_ticket(Ticket(id=1, message=message)).category == "billing"


@pytest.mark.parametrize(
    ("message", "category"),
    [
        ("Hi team, I was charged twice for my subscription.", "billing"),
        ("Since the update, my application crashes on startup", "technical"),
        ("Help! Someone stole my credit card yesterday", "fraud"),
    ],
)
def test_matches_phrase_inside_a_longer_message(message, category):
    assert classify_ticket(Ticket(id=1, message=message)).category == category


@pytest.mark.parametrize(
    "message",
    ["I  was charged   twice", "I was\ncharged twice", "  I was charged twice  "],
)
def test_matching_ignores_extra_whitespace(message):
    assert classify_ticket(Ticket(id=1, message=message)).category == "billing"


def test_fraud_takes_precedence_over_billing():
    ticket = Ticket(
        id=1, message="I was charged twice and someone stole my credit card"
    )

    result = classify_ticket(ticket)

    assert result.category == "fraud"
    assert result.priority == "critical"


@pytest.mark.parametrize(
    "message",
    ["What are your opening hours?", "Thanks for the quick help!"],
)
def test_unrecognized_message_is_sent_to_human_review(message):
    result = classify_ticket(Ticket(id=9, message=message))

    assert result == Classification(
        ticket_id=9,
        category="general",
        priority="medium",
        department="support",
        requires_human_review=True,
    )
