"""Evaluate the final classification from the same providers used by FastAPI."""

from dataclasses import dataclass
from math import ceil, isfinite
from statistics import fmean
from time import perf_counter
from typing import get_args

from pydantic import Field, TypeAdapter

from fde_accelerator.dependencies import TicketClassifier
from fde_accelerator.llm_classifier import LLMTicketClassifier
from fde_accelerator.models import Category, Ticket, TicketID

LABELS = get_args(Category)


class Example(Ticket):
    expected_category: Category
    group: str = Field(min_length=1)
    duplicate_of: TicketID | None = None


def load_examples(data: bytes) -> list[Example]:
    examples = TypeAdapter(list[Example]).validate_json(data)
    seen = {}
    if not examples:
        raise ValueError("The evaluation dataset is empty")
    for case in examples:
        if case.id in seen:
            raise ValueError(f"Duplicate ticket ID {case.id}")
        if case.duplicate_of is not None:
            original = seen.get(case.duplicate_of)
            if original is None or original.expected_category != case.expected_category:
                raise ValueError(f"Invalid duplicate reference on ticket {case.id}")
        seen[case.id] = case
    return examples


@dataclass(frozen=True)
class Pricing:
    input_usd_per_million: float
    output_usd_per_million: float

    def __post_init__(self):
        for rate in (self.input_usd_per_million, self.output_usd_per_million):
            if not isfinite(rate) or rate < 0:
                raise ValueError("Prices must be finite, nonnegative USD amounts")

    def estimate(self, usage: dict) -> float:
        return (
            usage["input_tokens"] * self.input_usd_per_million
            + usage["output_tokens"] * self.output_usd_per_million
        ) / 1_000_000


def calculate_fraud_metrics(rows: list[dict[str, str]]) -> dict[str, int | float]:
    """Treat fraud as the positive class and score undefined ratios as zero."""
    tp = tn = fp = fn = 0
    for row in rows:
        actual_fraud = row["expected"] == "fraud"
        predicted_fraud = row["predicted"] == "fraud"

        if actual_fraud and predicted_fraud:
            tp += 1
        elif actual_fraud:
            fn += 1
        elif predicted_fraud:
            fp += 1
        else:
            tn += 1

    def ratio(numerator: int, denominator: int) -> float:
        return numerator / denominator if denominator else 0.0

    return {
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "accuracy": ratio(tp + tn, len(rows)),
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "fnr": ratio(fn, tp + fn),
    }


def calculate_metrics(rows: list[dict]) -> dict:
    """Rows are expected labels, columns are predictions. Undefined ratios score zero."""
    matrix = {label: dict.fromkeys(LABELS, 0) for label in LABELS}
    for row in rows:
        matrix[row["expected_category"]][row["category"]] += 1

    by_class = {}
    for label in LABELS:
        tp = matrix[label][label]
        support = sum(matrix[label].values())
        predicted = sum(counts[label] for counts in matrix.values())
        false_negative_rate = (support - tp) / support if support else 0.0
        by_class[label] = {
            "support": support,
            "precision": tp / predicted if predicted else 0.0,
            "recall": tp / support if support else 0.0,
            "f1": 2 * tp / (support + predicted) if support + predicted else 0.0,
            "false_negative_rate": false_negative_rate,
        }

    correct = sum(matrix[label][label] for label in LABELS)
    macro = {
        metric: fmean(scores[metric] for scores in by_class.values())
        for metric in ("precision", "recall", "f1")
    }
    return {
        "count": len(rows),
        "correct": correct,
        "accuracy": correct / len(rows),
        **macro,
        "fraud_recall": by_class["fraud"]["recall"],
        "per_class": by_class,
        "confusion_matrix": matrix,
    }


def _run_case(
    classifier: TicketClassifier, case: Example, pricing: Pricing | None
) -> dict:
    ticket = Ticket(id=case.id, message=case.message)
    usage = inference_ms = reason = None
    start = perf_counter()
    if isinstance(classifier, LLMTicketClassifier):
        details = classifier.classify_with_details(ticket)
        result = details.classification
        inference_ms = details.inference_ms
        reason = details.fallback_reason
        if details.usage is not None:
            usage = {
                "input_tokens": details.usage.input_tokens,
                "output_tokens": details.usage.output_tokens,
                "total_tokens": details.usage.total_tokens,
            }
    else:
        result = classifier.classify(ticket)
    return {
        **result.model_dump(),
        "group": case.group,
        "duplicate_of": case.duplicate_of,
        "expected_category": case.expected_category,
        "correct": result.category == case.expected_category,
        "classification_ms": (perf_counter() - start) * 1000,
        "inference_ms": inference_ms,
        "fallback_reason": reason,
        "usage": usage,
        "estimated_cost_usd": pricing.estimate(usage) if pricing and usage else None,
    }


def _latency(values: list[float]) -> dict | None:
    if not values:
        return None
    return {"mean": fmean(values), "p95": sorted(values)[ceil(len(values) * 0.95) - 1]}


def evaluate(
    classifier: TicketClassifier,
    examples: list[Example],
    pricing: Pricing | None = None,
) -> dict:
    rows = [_run_case(classifier, case, pricing) for case in examples]
    usage = [row["usage"] for row in rows if row["usage"] is not None]
    totals = None
    if usage:
        totals = {key: sum(item[key] for item in usage) for key in usage[0]}
    # A missing usage record makes the full run's cost unknown.
    cost = (
        pricing.estimate(totals)
        if pricing and totals and len(usage) == len(rows)
        else None
    )
    groups = {}
    for group in sorted({row["group"] for row in rows}):
        subset = [row for row in rows if row["group"] == group]
        groups[group] = {
            "count": len(subset),
            "accuracy": fmean(r["correct"] for r in subset),
        }
    return {
        "metrics": calculate_metrics(rows),
        "unique_metrics": calculate_metrics(
            [r for r in rows if r["duplicate_of"] is None]
        ),
        "groups": groups,
        "fallback_count": sum(r["fallback_reason"] is not None for r in rows),
        "usage": totals,
        "usage_reported_count": len(usage),
        "estimated_cost_usd": cost,
        "classification_ms": _latency([r["classification_ms"] for r in rows]),
        "inference_ms": _latency(
            [r["inference_ms"] for r in rows if r["inference_ms"] is not None]
        ),
        "results": rows,
    }
