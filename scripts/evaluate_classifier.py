"""Replay labeled tickets against one classifier and write a JSON report."""

import argparse
import json
from dataclasses import asdict
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from pydantic import ValidationError

from fde_accelerator.config import get_llm_settings
from fde_accelerator.dependencies import RuleBasedTicketClassifier, build_llm_classifier
from fde_accelerator.evaluation import Pricing, evaluate, load_examples
from fde_accelerator.prompts import PROMPTS

DATASET = Path(__file__).resolve().parents[1] / "evals" / "tickets.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--provider",
        choices=("rules", "llm"),
        default="rules",
        help="Defaults to rules even if the server uses an LLM",
    )
    parser.add_argument("--model", help="Overrides OPENAI_MODEL")
    parser.add_argument("--prompt-version", type=str.lower, choices=PROMPTS)
    parser.add_argument("--input-usd-per-million", type=float)
    parser.add_argument("--output-usd-per-million", type=float)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument(
        "--output", type=Path, help="Default: timestamped JSON in evals/results/"
    )
    args = parser.parse_args()

    rates = (args.input_usd_per_million, args.output_usd_per_million)
    if args.provider == "rules" and any(
        x is not None for x in (*rates, args.model, args.prompt_version)
    ):
        parser.error("Model, prompt and pricing options require --provider llm")
    if rates.count(None) == 1:
        parser.error("Provide both input and output prices or omit both")
    now = datetime.now(UTC)
    output = (
        args.output
        or Path("evals/results") / f"{args.provider}-{now:%Y%m%dT%H%M%S%fZ}.json"
    )
    if output.exists():
        parser.error(f"Output already exists: {output}. Choose a new path.")
    try:
        data = args.dataset.read_bytes()
        examples = load_examples(data)
        pricing = Pricing(*rates) if rates[0] is not None else None
        settings = (
            get_llm_settings(model=args.model, prompt_version=args.prompt_version)
            if args.provider == "llm"
            else None
        )
        output.parent.mkdir(parents=True, exist_ok=True)
    except ValidationError:
        parser.error(
            "Invalid evaluation JSON. Check the dataset format and category labels."
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    classifier = (
        build_llm_classifier(settings) if settings else RuleBasedTicketClassifier()
    )
    report = {
        "timestamp_utc": now.isoformat(),
        "provider": args.provider,
        "model": settings.model if settings else None,
        "prompt_version": settings.prompt_version if settings else None,
        "prompt_sha256": sha256(settings.prompt.encode()).hexdigest()
        if settings
        else None,
        "dataset_sha256": sha256(data).hexdigest(),
        "pricing": asdict(pricing) if pricing else None,
        **evaluate(classifier, examples, pricing),
    }
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    metrics = report["metrics"]
    print(
        f"{metrics['correct']}/{metrics['count']} correct | accuracy {metrics['accuracy']:.1%} | "
        f"fraud recall {metrics['fraud_recall']:.1%} | fallbacks {report['fallback_count']}"
    )
    print(f"Report: {output}")


if __name__ == "__main__":
    main()
