from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from fde_accelerator.classifier import Intent

Category = Literal["billing", "technical", "fraud", "general"]
Priority = Literal["low", "medium", "high", "critical"]

TicketID = Annotated[int, Field(gt=0)]
TicketMessage = Annotated[
    str,
    StringConstraints(
        min_length=1,
        max_length=1000,
        strip_whitespace=True,
    ),
]


class Ticket(BaseModel):
    id: TicketID
    message: TicketMessage


class Classification(BaseModel):
    ticket_id: TicketID
    category: Category
    priority: Priority
    department: str
    requires_human_review: bool


class IntentPrediction(BaseModel, extra="forbid"):
    intents: tuple[Intent, ...]
