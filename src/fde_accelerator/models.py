import logging
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator
from pydantic_core import PydanticCustomError

logger = logging.getLogger(__name__)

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
        intents: dict[Intent, None] = dict.fromkeys(value)
        if len(intents) != len(value):
            logger.info("Removed duplicate intents")

        if "unknown" in intents and len(intents) > 1:
            if "fraud" not in intents and "billing" not in intents:
                raise PydanticCustomError(
                    "unknown_combined_error",
                    "unknown can only accompany fraud or billing",
                )
            del intents["unknown"]
            logger.info("Removed redundant unknown intent")

        return tuple(intents)
