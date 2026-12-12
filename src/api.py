from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from src.dependencies import TicketClassifier, get_ticket_classifier
from src.models import Classification, Ticket

app = FastAPI(
    title="FinPay Ticket Classification API",
    description="Enterprise support ticket classification service",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "ticket-classifier",
    }


@app.post(
    "/tickets/classify",
    response_model=Classification,
    tags=["Tickets"],
)
def classify(
    ticket: Ticket,
    classifier: Annotated[
        TicketClassifier,
        Depends(get_ticket_classifier),
    ],
) -> Classification:
    return classifier.classify(ticket)


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int):
    raise HTTPException(
        status_code=404,
        detail="Ticket not found",
    )
