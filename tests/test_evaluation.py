import json
import runpy
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import httpx2
import pytest
from openai import APITimeoutError

from fde_accelerator import dependencies
from fde_accelerator.evaluation import (
    Pricing,
    calculate_metrics,
    evaluate,
    load_examples,
)
from fde_accelerator.llm_classifier import LLMTicketClassifier
from fde_accelerator.prompts import CLASSIFICATION_PROMPT_V3, PROMPTS

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "evals/tickets.json"
SCRIPT = ROOT / "scripts/evaluate_classifier.py"


def test_original_experiment_keeps_all_examples_and_marks_repeat():
    examples = load_examples(DATASET.read_bytes())
    assert [case.id for case in examples] == list(range(1, 27))
    assert Counter(case.group for case in examples) == {
        "baseline": 10,
        "paraphrases": 6,
        "challenge": 10,
    }
    assert len({case.message.rstrip(".") for case in examples}) == 25
    assert examples[16].duplicate_of == 3
    assert examples[16].message.rstrip(".") == examples[2].message
    assert examples[21].expected_category == "general"
    assert examples[22].expected_category == "fraud"
    assert len(set(PROMPTS.values())) == 3


def test_metrics_use_expected_rows_and_macro_averages():
    scores = calculate_metrics(
        [
            {"expected_category": expected, "category": actual}
            for expected, actual in [
                ("fraud", "fraud"),
                ("fraud", "billing"),
                ("billing", "billing"),
                ("technical", "general"),
                ("general", "general"),
            ]
        ]
    )
    assert scores["accuracy"] == pytest.approx(3 / 5)
    assert scores["confusion_matrix"]["fraud"]["billing"] == 1
    assert scores["confusion_matrix"]["billing"]["fraud"] == 0
    assert scores["fraud_recall"] == 0.5
    assert scores["per_class"]["technical"]["precision"] == 0
    assert scores["precision"] == pytest.approx((1 + 0.5 + 0 + 0.5) / 4)
    assert scores["recall"] == pytest.approx((0.5 + 1 + 0 + 1) / 4)
    assert scores["f1"] == pytest.approx(0.5)


@pytest.fixture
def sdk(monkeypatch):
    factory = Mock()
    monkeypatch.setattr(dependencies, "OpenAI", factory)
    monkeypatch.setenv("CLASSIFIER_PROVIDER", "llm")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-secret")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("PROMPT_VERSION", "v1")
    monkeypatch.setenv("OPENAI_MODEL", "configured-model")
    dependencies._get_client.cache_clear()
    yield factory
    dependencies._get_client.cache_clear()


def run_cli(monkeypatch, output, *args):
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--output", str(output), *args])
    runpy.run_path(str(SCRIPT), run_name="__main__")
    return json.loads(output.read_text())


def test_cli_defaults_to_offline_rules_and_counts_duplicate_once(
    tmp_path, monkeypatch, sdk
):
    report = run_cli(monkeypatch, tmp_path / "rules.json")
    sdk.assert_not_called()
    assert report["provider"] == "rules"
    assert report["metrics"]["count"] == 26
    assert report["unique_metrics"]["count"] == 25
    assert report["metrics"]["correct"] == 6
    assert report["inference_ms"] is None
    assert report["usage"] is None
    assert report["estimated_cost_usd"] is None
    assert report["groups"]["baseline"]["accuracy"] == 0.5


def response(text, usage=True):
    return SimpleNamespace(
        output_text=text,
        status="completed",
        usage=SimpleNamespace(input_tokens=100, output_tokens=10, total_tokens=110)
        if usage
        else None,
    )


@pytest.mark.parametrize("priced", [True, False])
def test_llm_report_uses_one_request_per_case_and_never_exports_keys(
    tmp_path, monkeypatch, sdk, priced
):
    create = sdk.return_value.responses.create
    create.return_value = response('{"intents":["fraud"]}')
    rates = (
        ["--input-usd-per-million", "2", "--output-usd-per-million", "4"]
        if priced
        else []
    )
    output = tmp_path / "run.json"
    report = run_cli(
        monkeypatch,
        output,
        "--provider",
        "llm",
        "--model",
        "test-model",
        "--prompt-version",
        "V3",
        *rates,
    )
    assert create.call_count == 26
    assert create.call_args.kwargs["instructions"] == CLASSIFICATION_PROMPT_V3
    assert create.call_args.kwargs["model"] == report["model"] == "test-model"
    assert create.call_args_list[0].kwargs["input"] == "Someone stole my credit card"
    assert report["prompt_version"] == "v3"
    assert report["usage"] == {
        "input_tokens": 2600,
        "output_tokens": 260,
        "total_tokens": 2860,
    }
    assert report["usage_reported_count"] == 26
    assert report["results"][0]["inference_ms"] >= 0
    assert report["inference_ms"]["p95"] >= 0
    assert report["fallback_count"] == 0
    assert "synthetic-secret" not in output.read_text()
    assert "localhost" not in output.read_text()
    if priced:
        assert report["estimated_cost_usd"] == pytest.approx(0.00624)
    else:
        assert report["estimated_cost_usd"] is None


def test_fallback_keeps_available_usage_and_does_not_invent_missing_costs():
    client = Mock()
    client.responses.create.side_effect = [
        response("malformed"),
        APITimeoutError(request=httpx2.Request("POST", "https://example.test")),
        response('{"intents":["fraud"]}', usage=False),
    ]
    classifier = LLMTicketClassifier(client, "test-model", prompt="test")
    cases = load_examples(DATASET.read_bytes())
    report = evaluate(classifier, [cases[8], cases[15], cases[0]], Pricing(2, 4))
    assert report["fallback_count"] == 2
    assert report["usage_reported_count"] == 1
    assert report["usage"]["input_tokens"] == 100
    assert report["estimated_cost_usd"] is None
    invalid, timeout, success = report["results"]
    assert invalid["estimated_cost_usd"] == pytest.approx(0.00024)
    assert invalid["requires_human_review"] is True
    assert timeout["requires_human_review"] is True
    assert timeout["fallback_reason"] == "APITimeoutError"
    assert success["fallback_reason"] is None


@pytest.mark.parametrize(
    "args",
    [
        ["--prompt-version", "v4"],
        ["--input-usd-per-million", "1"],
        ["--input-usd-per-million", "-1", "--output-usd-per-million", "2"],
        ["--input-usd-per-million", "nan", "--output-usd-per-million", "2"],
    ],
)
def test_invalid_cli_options_fail_before_client_creation(
    tmp_path, monkeypatch, sdk, args
):
    with pytest.raises(SystemExit) as error:
        run_cli(monkeypatch, tmp_path / "invalid.json", "--provider", "llm", *args)
    assert error.value.code == 2
    sdk.assert_not_called()


@pytest.mark.parametrize(
    "invalid_case",
    [
        {
            "id": 1,
            "message": "Duplicate ID",
            "expected_category": "billing",
            "group": "test",
        },
        {
            "id": 2,
            "message": "Missing original",
            "expected_category": "billing",
            "group": "test",
            "duplicate_of": 9,
        },
        {
            "id": 2,
            "message": "Invalid category",
            "expected_category": "other",
            "group": "test",
        },
    ],
)
def test_invalid_data_is_rejected_before_model_use(
    tmp_path, monkeypatch, sdk, invalid_case
):
    dataset = tmp_path / "invalid.json"
    dataset.write_text(
        json.dumps(
            [
                {
                    "id": 1,
                    "message": "Test",
                    "expected_category": "general",
                    "group": "test",
                },
                invalid_case,
            ]
        )
    )
    with pytest.raises(SystemExit) as error:
        run_cli(
            monkeypatch,
            tmp_path / "output.json",
            "--provider",
            "llm",
            "--dataset",
            str(dataset),
        )
    assert error.value.code == 2
    sdk.assert_not_called()

def test_my_custom_metrics():
    rows = [
        {
            "group": "group1",
            "duplicate_of": None,
            "expected_category": "fraud",
            "correct": True,
            "classification_ms": 100.0,
            "inference_ms": 50.0,
            "fallback_reason": None,
            "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        },
        {
            "group": "group1",
            "duplicate_of": None,
            "expected_category": "fraud",
            "correct": False,
            "classification_ms": 120.0,
            "inference_ms": 60.0,
            "fallback_reason": "unknown_intent",
            "usage": {"input_tokens": 8, "output_tokens": 4, "total_tokens": 12},
        },
        {
            "group": "group2",
            "duplicate_of": None,
            "expected_category": "billing",
            "correct": True,
            "classification_ms": 90.0,
            "inference_ms": 45.0,
            "fallback_reason": None,
            "usage": {"input_tokens": 12, "output_tokens": 6, "total_tokens": 18},
        },
        {
            "group": "group2",
            "duplicate_of": None,
            "expected_category": "general",
            "correct": False,
            "classification_ms": 110.0,
            "inference_ms": 55.0,
            "fallback_reason": "unknown_intent",
            "usage": {"input_tokens": 9, "output_tokens": 3, "total_tokens": 12},
        },
    ]

    scores = calculate_metrics(rows)

    print(scores)

    # Assert that the scores dictionary contains the expected keys and values
    # Assert that accuracy is present and valid
    assert "accuracy" in scores
    assert isinstance(scores["accuracy"], float)
    assert 0.0 <= scores["accuracy"] <= 1.0
    # Assert fraud recall
    assert "fraud_recall" in scores
    assert isinstance(scores["fraud_recall"], float)
    assert 0.0 <= scores["fraud_recall"] <= 1.0
    # Assert false negative rate
    assert "fraud_false_negative_rate" in scores
    assert isinstance(scores["fraud_false_negative_rate"], float)
    assert 0.0 <= scores["fraud_false_negative_rate"] <= 1.0

    # Assert that estimated cost is present and valid
    assert "estimated_cost_usd" in scores
    assert isinstance(scores["estimated_cost_usd"], (int, float))
    assert scores["estimated_cost_usd"] >= 0.0
