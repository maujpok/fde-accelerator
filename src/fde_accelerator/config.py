import os

from fde_accelerator.prompts import PROMPTS


def get_classifier_provider() -> str:
    provider = os.getenv("CLASSIFIER_PROVIDER", "rules").strip().lower()
    if provider not in ["rules", "llm"]:
        raise ValueError(
            f"Invalid CLASSIFIER_PROVIDER {provider!r}. Expected 'rules' or 'llm'."
        )
    return provider


def get_classification_prompt() -> str:
    version = os.getenv("CLASSIFICATION_PROMPT_VERSION", "v2").strip().lower()
    if version not in PROMPTS:
        raise ValueError(
            f"Invalid CLASSIFICATION_PROMPT_VERSION {version!r}. "
            f"Expected one of {', '.join(PROMPTS)}."
        )
    return PROMPTS[version]
