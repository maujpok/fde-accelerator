import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# response = client.responses.create(
#     model=os.environ["OPENAI_MODEL"],
#     instructions="You are a helpful assistant.",
#     input="Explain dependency injection.",
# )
response = client.responses.create(
    model=os.environ["OPENAI_MODEL"],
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
