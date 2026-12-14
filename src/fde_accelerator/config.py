import os
from dataclasses import dataclass, field

from dotenv import load_dotenv
from pydantic import HttpUrl, ValidationError

from fde_accelerator.prompts import PROMPTS

load_dotenv(".env")

DEFAULT_PROMPT_VERSION = "v2"
LLM_TIMEOUT_SECONDS = 30.0
LLM_MAX_RETRIES = 0


@dataclass(frozen=True)
class LLMSettings:
    api_key: str = field(repr=False)
    base_url: str | None = field(repr=False)
    model: str
    prompt_version: str

    @property
    def prompt(self) -> str:
        return PROMPTS[self.prompt_version]


def get_classifier_provider() -> str:
    provider = os.getenv("CLASSIFIER_PROVIDER", "rules").strip().lower()
    if provider not in ("rules", "llm"):
        raise ValueError("Invalid CLASSIFIER_PROVIDER. Expected 'rules' or 'llm'.")
    return provider


def get_prompt_version(override: str | None = None) -> str:
    # Existing Day 3 .env files used the longer name.
    if override is None:
        override = os.getenv("PROMPT_VERSION")
    if override is None:
        override = os.getenv("CLASSIFICATION_PROMPT_VERSION", DEFAULT_PROMPT_VERSION)
    version = override.strip().lower()
    if version not in PROMPTS:
        raise ValueError(
            f"Invalid PROMPT_VERSION. Expected one of {', '.join(PROMPTS)}."
        )
    return version


def get_classification_prompt() -> str:
    return PROMPTS[get_prompt_version()]


def _required_setting(name: str, override: str | None = None) -> str:
    value = (os.getenv(name, "") if override is None else override).strip()
    if not value:
        raise ValueError(f"{name} is required when CLASSIFIER_PROVIDER=llm")
    return value


def get_llm_settings(
    *, model: str | None = None, prompt_version: str | None = None
) -> LLMSettings:
    version = get_prompt_version(prompt_version)
    api_key = _required_setting("OPENAI_API_KEY")
    model = _required_setting("OPENAI_MODEL", model)
    base_url = os.getenv("OPENAI_BASE_URL")
    if base_url is not None:
        try:
            base_url = str(HttpUrl(base_url.strip()))
        except ValidationError:
            raise ValueError(
                "OPENAI_BASE_URL must be a valid HTTP or HTTPS URL"
            ) from None

    return LLMSettings(
        api_key=api_key, base_url=base_url, model=model, prompt_version=version
    )
