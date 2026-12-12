from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["billing", "technical", "fraud", "general"]
Priority = Literal["low", "medium", "high", "critical"]


class Ticket(BaseModel):
    id: int
    message: str = Field(min_length=1)


class Classification(BaseModel):
    ticket_id: int
    category: Category
    priority: Priority
    department: str
    requires_human_review: bool
