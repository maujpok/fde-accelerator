from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator
from pydantic_core import PydanticCustomError

Intent = Literal[
    "fraud", "app_crash", "login_issue", "billing", "address_update", "unknown"
]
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
    intents: tuple[Intent, ...] = Field(min_length=1)

    @field_validator("intents")
    @classmethod
    def validate_intent(cls, value: tuple[Intent, ...]) -> tuple[Intent, ...]:
        if len(set(value)) != len(value):
            raise PydanticCustomError(
                "duplicate_error", "intents must not contain duplicates"
            )
        if "unknown" in value and len(value) > 1:
            raise PydanticCustomError(
                "unknown_combined_error",
                "intents must not contain 'unknown' combined with other intents",
            )
        return value
