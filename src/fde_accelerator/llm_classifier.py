import logging

from openai import APIError, OpenAI
from pydantic import BaseModel, ValidationError

from fde_accelerator.classifier import Intent, classify_ticket
from fde_accelerator.models import Category, Classification, Ticket
from fde_accelerator.prompts import CLASSIFICATION_PROMPT

logger = logging.getLogger(__name__)


class IntentPrediction(BaseModel, extra="forbid"):
    intents: tuple[Intent, ...]


class LLMTicketClassifier:
    def __init__(self, client: OpenAI, model: str):
        self.client = client
        self.model = model

    def _predict_intents(self, ticket: Ticket) -> tuple[Intent, ...]:
        response = self.client.responses.create(
            model=self.model,
            instructions=CLASSIFICATION_PROMPT,
            input=ticket.message,
            max_output_tokens=128,
            store=False,
            reasoning={"effort": "none"},
            text={
                "format": {
                    "type": "json_schema",
                    "name": "ticket_intents",
                    "strict": True,
                    "schema": IntentPrediction.model_json_schema(),
                }
            },
        )
        return IntentPrediction.model_validate_json(response.output_text).intents

    def classify(self, ticket: Ticket) -> Classification:
        try:
            intents = self._predict_intents(ticket)
        except (APIError, ValidationError) as exc:
            logger.warning("Using ticket rules after %s", type(exc).__name__)
            intents = ()
        return classify_ticket(ticket, intents=intents)

    def predict_category(self, ticket: Ticket) -> Category:
        return self.classify(ticket).category
