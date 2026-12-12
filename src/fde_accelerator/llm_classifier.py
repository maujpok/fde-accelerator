from openai import OpenAI

from fde_accelerator.models import Ticket
from fde_accelerator.prompts import CLASSIFICATION_PROMPT


class LLMTicketClassifier:
    def __init__(self, client: OpenAI, model: str):
        self.client = client
        self.model = model

    def predict_category(self, ticket: Ticket) -> str:
        response = self.client.responses.create(
            model=self.model,
            instructions=CLASSIFICATION_PROMPT,
            input=ticket.message,
            max_output_tokens=128,
            store=False,
        )
        return response.output_text.strip().lower()
