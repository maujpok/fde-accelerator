from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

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

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message cannot be empty or whitespace")
        return value


class Classification(BaseModel):
    ticket_id: TicketID
    category: Category
    priority: Priority
    department: str
    requires_human_review: bool
