import os


def get_classifier_provider() -> str:
    provider = os.getenv("CLASSIFIER_PROVIDER", "rules").strip().lower()
    if provider not in ["rules", "llm"]:
        raise ValueError(f"Invalid classifier provider: {provider}")
    return provider
