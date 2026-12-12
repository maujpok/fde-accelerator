import pytest
from pydantic import ValidationError

from fde_accelerator.models import Classification, Ticket


def classification_data(**overrides):
    data = {
        "ticket_id": 1,
        "category": "billing",
        "priority": "medium",
        "department": "finance",
        "requires_human_review": True,
    }
    data.update(overrides)
    return data


class TestTicket:
    def test_accepts_valid_data(self):
        ticket = Ticket(id=1, message="Hello")

        assert ticket.id == 1
        assert ticket.message == "Hello"

    def test_trims_message_before_checking_max_length(self):
        message = "x" * 1000
        assert Ticket(id=1, message=f" {message} ").message == message

    @pytest.mark.parametrize(
        "message", ["", " \t\n ", "x" * 1001], ids=["empty", "blank", "too-long"]
    )
    def test_rejects_invalid_message(self, message):
        with pytest.raises(ValidationError):
            Ticket(id=1, message=message)

    def test_requires_id_and_message(self):
        with pytest.raises(ValidationError) as exc_info:
            Ticket()

        missing = {error["loc"][0] for error in exc_info.value.errors()}
        assert missing == {"id", "message"}

    def test_rejects_non_integer_id(self):
        with pytest.raises(ValidationError):
            Ticket(id="abc", message="Hello")

    @pytest.mark.parametrize("ticket_id", [0, -1])
    def test_rejects_non_positive_id(self, ticket_id):
        with pytest.raises(ValidationError):
            Ticket(id=ticket_id, message="Hello")


class TestClassification:
    def test_accepts_valid_data(self):
        classification = Classification(**classification_data())

        assert classification.model_dump() == classification_data()

    @pytest.mark.parametrize("category", ["billing", "technical", "fraud", "general"])
    def test_accepts_every_allowed_category(self, category):
        assert (
            Classification(**classification_data(category=category)).category
            == category
        )

    @pytest.mark.parametrize("priority", ["low", "medium", "high", "critical"])
    def test_accepts_every_allowed_priority(self, priority):
        assert (
            Classification(**classification_data(priority=priority)).priority
            == priority
        )

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("category", "sales"),
            ("category", "Billing"),
            ("priority", "urgent"),
            ("priority", "HIGH"),
            ("requires_human_review", "maybe"),
        ],
    )
    def test_rejects_invalid_values(self, field, value):
        with pytest.raises(ValidationError) as exc_info:
            Classification(**classification_data(**{field: value}))

        assert exc_info.value.errors()[0]["loc"] == (field,)
