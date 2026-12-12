from typing import Annotated

import uvicorn
from fastapi import Depends, FastAPI

from fde_accelerator.dependencies import TicketClassifier, get_ticket_classifier
from fde_accelerator.models import Classification, Ticket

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


def main() -> None:
    uvicorn.run(app, host="127.0.0.1", port=8000)
