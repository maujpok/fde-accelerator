from typing import Protocol

from src.classifier import classify_ticket
from src.models import Classification, Ticket


class TicketClassifier(Protocol):
    def classify(self, ticket: Ticket) -> Classification: ...


class RuleBasedTicketClassifier:
    def classify(self, ticket: Ticket) -> Classification:
        return classify_ticket(ticket)


def get_ticket_classifier() -> TicketClassifier:
    return RuleBasedTicketClassifier()
