from dataclasses import dataclass

from fde_accelerator.models import Category, Classification, Priority, Ticket


@dataclass(frozen=True)
class Rule:
    phrases: tuple[str, ...]
    category: Category
    priority: Priority
    department: str
    requires_human_review: bool


# Checked top to bottom, so the most severe rules go first.
RULES: tuple[Rule, ...] = (
    Rule(
        phrases=("someone stole my credit card", "i found an unauthorized transaction"),
        category="fraud",
        priority="critical",
        department="finance",
        requires_human_review=True,
    ),
    Rule(
        phrases=("my application crashes",),
        category="technical",
        priority="high",
        department="engineering",
        requires_human_review=True,
    ),
    Rule(
        phrases=("i cannot log into my account",),
        category="technical",
        priority="high",
        department="support",
        requires_human_review=False,
    ),
    Rule(
        phrases=("i was charged twice",),
        category="billing",
        priority="medium",
        department="finance",
        requires_human_review=True,
    ),
    Rule(
        phrases=("how can i update my address",),
        category="general",
        priority="low",
        department="support",
        requires_human_review=False,
    ),
)

# Anything the rules don't recognise goes to a person instead of crashing.
FALLBACK = Rule(
    phrases=(),
    category="general",
    priority="medium",
    department="support",
    requires_human_review=True,
)


def classify_ticket(ticket: Ticket) -> Classification:
    message = " ".join(ticket.message.lower().split())
    rule = next(
        (rule for rule in RULES if any(phrase in message for phrase in rule.phrases)),
        FALLBACK,
    )
    return Classification(
        ticket_id=ticket.id,
        category=rule.category,
        priority=rule.priority,
        department=rule.department,
        requires_human_review=rule.requires_human_review,
    )
