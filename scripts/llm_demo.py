from openai import OpenAI

from fde_accelerator.config import (
    LLM_MAX_RETRIES,
    LLM_TIMEOUT_SECONDS,
    get_llm_settings,
)


def main() -> None:
    settings = get_llm_settings()
    client = OpenAI(
        api_key=settings.api_key,
        base_url=settings.base_url,
        timeout=LLM_TIMEOUT_SECONDS,
        max_retries=LLM_MAX_RETRIES,
    )
    response = client.responses.create(
        model=settings.model,
        instructions="""
        Eres un Senior Python Engineer especializado en FastAPI.
        Responde siempre en español.
        Utiliza exclusivamente ejemplos de Python.
        Limita tu respuesta a 150 palabras.
        """,
        input="Explain dependency injection.",
    )

    print(response.output_text)
    print(response.usage)


if __name__ == "__main__":
    main()
