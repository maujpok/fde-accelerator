from src.models import Ticket
from src.classifier import classify_ticket


tickets = [
    Ticket(
        id=1,
        message="I was charged twice"
    ),
    Ticket(
        id=2,
        message="My application crashes"
    ),
    Ticket(
        id=3,
        message="Someone stole my credit card"
    ),
    Ticket(
        id=4,
        message="How can I update my address?"
    )
]


for ticket in tickets:
    result = classify_ticket(ticket)
    print(result.model_dump_json(indent=2))