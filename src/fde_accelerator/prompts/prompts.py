from . import (
    classification_prompt_v1,
    classification_prompt_v2,
    classification_prompt_v3,
)

PROMPTS = {
    "v1": classification_prompt_v1.CLASSIFICATION_PROMPT,
    "v2": classification_prompt_v2.CLASSIFICATION_PROMPT,
    "v3": classification_prompt_v3.CLASSIFICATION_PROMPT,
}
