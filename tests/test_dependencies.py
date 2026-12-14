from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from fde_accelerator import dependencies
from fde_accelerator.api import app
from fde_accelerator.dependencies import (
    RuleBasedTicketClassifier,
    get_ticket_classifier,
)
from fde_accelerator.llm_classifier import LLMTicketClassifier
from fde_accelerator.models import Ticket
from fde_accelerator.prompts import (
    classification_prompt_v1,
    classification_prompt_v2,
    classification_prompt_v3,
)


@pytest.fixture(autouse=True)
def openai_client(monkeypatch):
    for name in (
        "CLASSIFIER_PROVIDER",
        "PROMPT_VERSION",
        "CLASSIFICATION_PROMPT_VERSION",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "OPENAI_BASE_URL",
    ):
        monkeypatch.delenv(name, raising=False)
    factory = Mock()
    monkeypatch.setattr(dependencies, "OpenAI", factory)
    dependencies._get_client.cache_clear()
    yield factory
    dependencies._get_client.cache_clear()


@pytest.fixture
def llm_env(monkeypatch):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "llm")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")


@pytest.mark.parametrize("provider", [None, "rules"])
def test_rules_need_no_credentials(provider, monkeypatch, openai_client):
    monkeypatch.setenv("PROMPT_VERSION", "unused")
    if provider is not None:
        monkeypatch.setenv("CLASSIFIER_PROVIDER", provider)
    assert isinstance(get_ticket_classifier(), RuleBasedTicketClassifier)
    openai_client.assert_not_called()


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        (None, classification_prompt_v2.CLASSIFICATION_PROMPT),
        ("v1", classification_prompt_v1.CLASSIFICATION_PROMPT),
        (" V2 ", classification_prompt_v2.CLASSIFICATION_PROMPT),
        ("v3", classification_prompt_v3.CLASSIFICATION_PROMPT),
    ],
)
def test_llm_sends_selected_prompt(
    llm_env, monkeypatch, openai_client, version, expected
):
    if version is not None:
        monkeypatch.setenv("PROMPT_VERSION", version)
    create = openai_client.return_value.responses.create
    create.return_value.output_text = '{"intents":["billing"]}'
    ticket = Ticket(id=1, message="My subscription was billed twice.")

    get_ticket_classifier().classify(ticket)

    assert create.call_args.kwargs["instructions"] == expected
    assert create.call_args.kwargs["input"] == ticket.message


@pytest.mark.parametrize("version", ["", "   ", "v99"])
def test_llm_rejects_invalid_prompt_before_creating_client(
    llm_env, monkeypatch, openai_client, version
):
    monkeypatch.setenv("PROMPT_VERSION", version)
    with pytest.raises(ValueError, match="PROMPT_VERSION"):
        get_ticket_classifier()
    openai_client.assert_not_called()


@pytest.mark.parametrize("provider", ["", "unknown"])
def test_unknown_provider_is_an_error(provider, monkeypatch, openai_client):
    monkeypatch.setenv("CLASSIFIER_PROVIDER", provider)
    with pytest.raises(ValueError, match="CLASSIFIER_PROVIDER"):
        get_ticket_classifier()
    openai_client.assert_not_called()


@pytest.mark.parametrize("name", ["OPENAI_API_KEY", "OPENAI_MODEL"])
@pytest.mark.parametrize("value", [None, "   "])
def test_llm_requires_settings(llm_env, monkeypatch, openai_client, name, value):
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=name):
        get_ticket_classifier()
    openai_client.assert_not_called()


@pytest.mark.parametrize("url", ["", "not-a-url", "ftp://example.com"])
def test_llm_rejects_invalid_endpoint(llm_env, monkeypatch, openai_client, url):
    monkeypatch.setenv("OPENAI_BASE_URL", url)
    with pytest.raises(ValueError, match="OPENAI_BASE_URL"):
        get_ticket_classifier()
    openai_client.assert_not_called()


def test_llm_reuses_client_for_same_connection(llm_env, monkeypatch, openai_client):
    first = get_ticket_classifier()
    assert isinstance(first, LLMTicketClassifier)
    assert first.model == "test-model"

    monkeypatch.setenv("OPENAI_MODEL", "second-model")
    monkeypatch.setenv("PROMPT_VERSION", "v1")
    second = get_ticket_classifier()
    assert second.client is first.client
    assert first.prompt == classification_prompt_v2.CLASSIFICATION_PROMPT
    assert second.prompt == classification_prompt_v1.CLASSIFICATION_PROMPT
    assert second.model == "second-model"
    openai_client.assert_called_once_with(
        api_key="test-key", base_url=None, timeout=30.0, max_retries=0
    )

    monkeypatch.setenv("OPENAI_API_KEY", "rotated-key")
    get_ticket_classifier()
    assert openai_client.call_count == 2
    assert openai_client.call_args.kwargs["api_key"] == "rotated-key"


def test_api_selects_llm_and_reuses_client(llm_env, monkeypatch, openai_client):
    url = "http://localhost:11434/v1"
    monkeypatch.setenv("OPENAI_BASE_URL", url)
    create = openai_client.return_value.responses.create
    create.return_value.output_text = '{"intents": ["app_crash"]}'

    with TestClient(app) as http:
        for ticket_id in (1, 2):
            response = http.post(
                "/tickets/classify",
                json={"id": ticket_id, "message": "La app se cierra sola"},
            )
            assert response.status_code == 200
            assert response.json()["department"] == "engineering"

    openai_client.assert_called_once_with(
        api_key="test-key", base_url=url, timeout=30.0, max_retries=0
    )
    assert create.call_count == 2
    assert create.call_args.kwargs["model"] == "test-model"


def test_legacy_version_is_used_only_without_prompt_version(llm_env, monkeypatch):
    monkeypatch.setenv("CLASSIFICATION_PROMPT_VERSION", "v1")
    assert (
        get_ticket_classifier().prompt == classification_prompt_v1.CLASSIFICATION_PROMPT
    )
    monkeypatch.setenv("PROMPT_VERSION", "v3")
    assert (
        get_ticket_classifier().prompt == classification_prompt_v3.CLASSIFICATION_PROMPT
    )
    monkeypatch.setenv("PROMPT_VERSION", "")
    with pytest.raises(ValueError, match="PROMPT_VERSION"):
        get_ticket_classifier()
