import logging
from dataclasses import dataclass
from time import perf_counter

from openai import APIError, OpenAI
from openai.types.responses import Response, ResponseUsage
from pydantic import ValidationError

from fde_accelerator.classifier import Intent, classify_ticket
from fde_accelerator.config import get_classification_prompt
from fde_accelerator.models import Category, Classification, IntentPrediction, Ticket

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LLMResult:
    classification: Classification
    inference_ms: float
    usage: ResponseUsage | None
    fallback_reason: str | None


class LLMTicketClassifier:
    def __init__(self, client: OpenAI, model: str, *, prompt: str | None = None):
        self.client = client
        self.model = model
        self.prompt = get_classification_prompt() if prompt is None else prompt

    def _request(self, ticket: Ticket) -> Response:
        return self.client.responses.create(
            model=self.model,
            instructions=self.prompt,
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

    def classify(self, ticket: Ticket) -> Classification:
        return self.classify_with_details(ticket).classification

    def classify_with_details(self, ticket: Ticket) -> LLMResult:
        """Return request-local measurements without changing the HTTP response."""
        usage = None
        intents: tuple[Intent, ...] = ()
        reason: str | None = None
        start = perf_counter()
        elapsed = 0.0
        try:
            try:
                response = self._request(ticket)
            finally:
                elapsed = perf_counter() - start
            usage = getattr(response, "usage", None)
            status = getattr(response, "status", None)
            if status in ("failed", "incomplete", "cancelled"):
                reason = status
            else:
                intents = IntentPrediction.model_validate_json(
                    response.output_text
                ).intents

        except APIError as exc:
            reason = type(exc).__name__
            self._log_exc_reason(reason)
        except ValidationError as exc:
            reason = exc.errors(
                include_url=False,
                include_context=False,
                include_input=False,
            )[0]["type"]
            self._log_exc_reason(reason)

        result = classify_ticket(ticket, intents=intents)
        if not intents or "unknown" in intents:
            result = result.model_copy(update={"requires_human_review": True})
        return LLMResult(result, elapsed * 1000, usage, reason)

    def predict_category(self, ticket: Ticket) -> Category:
        return self.classify(ticket).category

    def _log_exc_reason(self, reason: str) -> None:
        logger.warning("Using ticket rules with human review after %s", reason)
