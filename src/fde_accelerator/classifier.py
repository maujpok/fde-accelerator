from dataclasses import dataclass
from typing import Literal

from fde_accelerator.models import Category, Classification, Priority, Ticket

Intent = Literal[
    "fraud",
    "app_crash",
    "login_issue",
    "billing",
    "address_update",
    "unknown",
]
Department = Literal[
    "Finance",
    "Engineering",
    "Support",
    "General",
]


@dataclass(frozen=True)
class Rule:
    intent: Intent
    phrases: tuple[str, ...]
    category: Category
    priority: Priority
    department: str
    requires_human_review: bool


# Checked top to bottom, so the most severe rules go first.
RULES: tuple[Rule, ...] = (
    Rule(
        intent="fraud",
        phrases=("someone stole my credit card", "i found an unauthorized transaction"),
        category="fraud",
        priority="critical",
        department="Finance",
        requires_human_review=True,
    ),
    Rule(
        intent="app_crash",
        phrases=("my application crashes",),
        category="technical",
        priority="high",
        department="Engineering",
        requires_human_review=True,
    ),
    Rule(
        intent="login_issue",
        phrases=("i cannot log into my account",),
        category="technical",
        priority="high",
        department="Support",
        requires_human_review=False,
    ),
    Rule(
        intent="billing",
        phrases=("i was charged twice",),
        category="billing",
        priority="medium",
        department="Finance",
        requires_human_review=True,
    ),
    Rule(
        intent="address_update",
        phrases=("how can i update my address",),
        category="general",
        priority="low",
        department="Support",
        requires_human_review=False,
    ),
)

# Anything the rules don't recognise goes to a person instead of crashing.
FALLBACK = Rule(
    intent="unknown",
    phrases=(),
    category="general",
    priority="medium",
    department="Support",
    requires_human_review=True,
)


def classify_ticket(
    ticket: Ticket, *, intents: tuple[Intent, ...] = ()
) -> Classification:
    message = " ".join(ticket.message.lower().split())
    phrase_rule = next(
        (rule for rule in RULES if any(phrase in message for phrase in rule.phrases)),
        FALLBACK,
    )
    # Only fraud can override an explicit match. For paraphrases, use rule order.
    if phrase_rule is FALLBACK or "fraud" in intents:
        rule = next((rule for rule in RULES if rule.intent in intents), FALLBACK)
    else:
        rule = phrase_rule

    return Classification(
        ticket_id=ticket.id,
        category=rule.category,
        priority=rule.priority,
        department=rule.department,
        requires_human_review=rule.requires_human_review,
    )
