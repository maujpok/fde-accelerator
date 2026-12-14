from functools import lru_cache
from typing import Protocol

from openai import OpenAI

from fde_accelerator.classifier import classify_ticket
from fde_accelerator.config import (
    LLM_MAX_RETRIES,
    LLM_TIMEOUT_SECONDS,
    LLMSettings,
    get_classifier_provider,
    get_llm_settings,
)
from fde_accelerator.llm_classifier import LLMTicketClassifier
from fde_accelerator.models import Classification, Ticket


class TicketClassifier(Protocol):
    def classify(self, ticket: Ticket) -> Classification: ...


class RuleBasedTicketClassifier:
    def classify(self, ticket: Ticket) -> Classification:
        return classify_ticket(ticket)


@lru_cache(maxsize=1)
def _get_client(api_key: str, base_url: str | None) -> OpenAI:
    return OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=LLM_TIMEOUT_SECONDS,
        max_retries=LLM_MAX_RETRIES,
    )


def build_llm_classifier(settings: LLMSettings) -> LLMTicketClassifier:
    return LLMTicketClassifier(
        client=_get_client(settings.api_key, settings.base_url),
        model=settings.model,
        prompt=settings.prompt,
    )


def get_ticket_classifier() -> TicketClassifier:
    if get_classifier_provider() == "rules":
        return RuleBasedTicketClassifier()
    return build_llm_classifier(get_llm_settings())
