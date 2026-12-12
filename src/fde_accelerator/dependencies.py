import os
from functools import lru_cache
from typing import Protocol

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import HttpUrl, ValidationError

from fde_accelerator.classifier import classify_ticket
from fde_accelerator.llm_classifier import LLMTicketClassifier
from fde_accelerator.models import Classification, Ticket

load_dotenv(".env")


class TicketClassifier(Protocol):
    def classify(self, ticket: Ticket) -> Classification: ...


class RuleBasedTicketClassifier:
    def classify(self, ticket: Ticket) -> Classification:
        return classify_ticket(ticket)


def _required_setting(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"{name} is required when CLASSIFIER_PROVIDER=llm")
    return value


@lru_cache(maxsize=1)
def _get_client(api_key: str, base_url: str | None) -> OpenAI:
    return OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=30.0,
        max_retries=0,
    )


def get_ticket_classifier() -> TicketClassifier:
    provider = os.getenv("CLASSIFIER_PROVIDER", "rules").strip().lower()
    if provider == "rules":
        return RuleBasedTicketClassifier()
    if provider != "llm":
        raise ValueError(
            f"Unknown CLASSIFIER_PROVIDER {provider!r}. Expected 'rules' or 'llm'."
        )

    api_key = _required_setting("OPENAI_API_KEY")
    model = _required_setting("OPENAI_MODEL")
    base_url = os.getenv("OPENAI_BASE_URL")
    if base_url is not None:
        try:
            base_url = str(HttpUrl(base_url.strip()))
        except ValidationError:
            raise ValueError(
                "OPENAI_BASE_URL must be a valid HTTP or HTTPS URL"
            ) from None

    return LLMTicketClassifier(client=_get_client(api_key, base_url), model=model)
