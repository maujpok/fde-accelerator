# FDE Accelerator · Ticket classification

A FastAPI service that routes FinPay support tickets using ordered rules and
optional LLM intent detection.
Each response includes the ticket ID, category, priority, destination department,
and whether a person should review the ticket. The service does not store tickets.

## Setup and run

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). The project
requires Python 3.12 or later and pins 3.12 in `.python-version`. From the root of
the repository, run:

```sh
uv python install
uv sync --locked
uv run fde-accelerator
```

The first two commands install the pinned Python version and create a project
environment with the package and locked development dependencies. The default
rules provider requires no API key or database.

Open [Swagger UI](http://127.0.0.1:8000/docs) to try the API or view the
[OpenAPI schema](http://127.0.0.1:8000/openapi.json). Use a second terminal
for the requests below. Stop the server with Ctrl+C.

For automatic reload during development, start the server with
`uv run uvicorn fde_accelerator.api:app --reload`. To classify four sample
tickets locally without starting a server, run `uv run python main.py`.

## Choosing a classifier

Set `CLASSIFIER_PROVIDER` in the environment or in `.env` in the working
directory. Shell variables take precedence. Restart the server after editing
`.env`.

- `rules` (default) runs the phrase rules locally without creating a client.
- `llm` sends the ticket message to the configured model. It requires nonempty
  `OPENAI_API_KEY` and `OPENAI_MODEL`. The SDK uses OpenAI by default. For a
  compatible server, set `OPENAI_BASE_URL` to its HTTP or HTTPS endpoint.

For example, with Ollama running locally and `qwen3:4b` installed:

```dotenv
CLASSIFIER_PROVIDER=llm
PROMPT_VERSION=v2
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama
OPENAI_MODEL=qwen3:4b
```

### Choosing a prompt

The service defaults to `rules`, which needs no credentials. When you select
`CLASSIFIER_PROVIDER=llm`, **V2 is the default prompt**. To try experimental
V3, set `PROMPT_VERSION=v3` and restart the server.

| Version | Status | What it tests |
| --- | --- | --- |
| `v1` | Baseline | Identify support intents. |
| `v2` | **Default, validated on the current exploratory dataset** | Separate suspected fraud from disputes over recognized payments. |
| `v3` | **Experimental** | Also distinguish active suspicions from negations, hypothetical examples and resolved incidents. |

V2's validation is limited to the original exploratory examples. These examples
were used during prompt development, so they cannot establish production
performance. Compare V3 on the same inputs before considering a change.

The evaluator's `--prompt-version` overrides `PROMPT_VERSION`. For existing
Day 3 environments, `CLASSIFICATION_PROMPT_VERSION` is a compatibility fallback
when `PROMPT_VERSION` is absent. Without either variable, V2 applies. Empty
or unknown versions raise an error. The [registry](src/fde_accelerator/prompts/prompts.py)
maps each version to an independent constant. Preserve old versions when
adding a new prompt so previous runs remain reproducible.

The classifier checks the settings when FastAPI resolves the dependency.
An unknown provider or invalid configuration raises an error. The LLM client
uses a 30-second timeout with no automatic retries. If the provider fails or
returns invalid, incomplete, or empty output, the phrase rules determine
the category, priority, and department. These tickets always require human
review, even for login and address changes. An explicit `unknown` intent
also requires review. This safeguard applies only in LLM mode.

## Replaying the 26-ticket experiment

The [JSON dataset](evals/tickets.json) preserves the messages and IDs from
[tickets-curl.md](tickets-curl.md). It labels the original ten cases
(`baseline`), six paraphrases (`paraphrases`) and ten harder cases
(`challenge`). **Ticket 17 repeats ticket 3**, “There are purchases I never
made”, with a final period. Both are sent for replay. `metrics` scores all 26
and `unique_metrics` excludes the marked repeat. Ticket 22 is labeled
`general` because the customer explicitly resolves the concern. Ticket 23
is `fraud` because an unauthorized purchase remains unresolved.

Run from the repository root. The CLI calls the classifier directly, so no
FastAPI server is needed. It defaults to rules even when `.env` selects an LLM.

```sh
uv run python scripts/evaluate_classifier.py --provider rules
```

To compare prompts locally, start Ollama with `qwen3:4b` installed. This example
uses a placeholder key and a loopback endpoint for both runs. Each LLM run
makes one request per ticket. A hosted endpoint may incur charges.

```sh
for version in v2 v3; do
  OPENAI_BASE_URL=http://127.0.0.1:11434/v1 OPENAI_API_KEY=ollama \
    uv run python scripts/evaluate_classifier.py --provider llm \
      --model qwen3:4b --prompt-version "$version" \
      --output "evals/results/qwen3-4b-$version.json"
done
```

Use a new output path for each run or omit `--output` for a timestamped
file under `evals/results/`. The CLI refuses to overwrite an existing report.
`--dataset` accepts another JSON array with the same fields. The separate
[200-ticket JSONL guide](evals/README.md) covers the larger development and
holdout sets.

### Reading a report

- Compare the model, prompt version, prompt hash and dataset hash. The
  CLI records the UTC start time and the final classification for each ID.
  Only the ticket message is passed as model input. Repeat runs to check
  variability.
- Accuracy is the fraction of correct categories. Precision, recall and F1
  are unweighted averages of the four category scores. A zero denominator
  scores zero. The confusion matrix uses expected rows and predicted columns.
  Fraud recall is the fraction of expected fraud cases routed to fraud.
- Check `fallback_count` and each `fallback_reason` before comparing prompts.
  Scores include the final rules-based decisions after model failures.
  An explicit `unknown` is a valid prediction that requires review.
- `classification_ms` measures local classifier time. `inference_ms` measures
  elapsed SDK request time, including network and failed attempts. Each has
  per-case values and mean and nearest-rank p95 summaries. Rules have no
  inference time or token usage.
- Usage totals include reported input and output tokens. Check
  `usage_reported_count` for missing records. To estimate USD cost, pass both
  `--input-usd-per-million` and `--output-usd-per-million` with rates for the
  selected model. The estimate multiplies each token count by its rate and
  divides the sum by one million. Cached-token discounts and other fees are
  excluded. Run cost is `null` if prices or any usage records are missing.

## HTTP API

### GET /health

```sh
curl -sS http://127.0.0.1:8000/health
```

A running service returns HTTP 200 with this body:

```json
{"status": "ok", "service": "ticket-classifier"}
```

### POST /tickets/classify

Send a JSON object with both required fields:

| Field | Requirement |
| --- | --- |
| `id` | Integer greater than zero |
| `message` | String of 1–1,000 characters after trimming leading and trailing whitespace |

```sh
curl -sS http://127.0.0.1:8000/tickets/classify \
  -H 'Content-Type: application/json' \
  -d '{"id":42,"message":"I was charged twice"}'
```

The service returns HTTP 200 and echoes the input ID as `ticket_id`:

```json
{
  "ticket_id": 42,
  "category": "billing",
  "priority": "medium",
  "department": "finance",
  "requires_human_review": true
}
```

Invalid inputs return HTTP 422. For example, omit `message`:

```sh
curl -i http://127.0.0.1:8000/tickets/classify \
  -H 'Content-Type: application/json' \
  -d '{"id":42}'
```

The response includes an error in `detail` with `loc` set to
`["body", "message"]` and `type` set to `"missing"`. An empty string or a
message containing only whitespace also fails validation.

## How routing works

In LLM mode the model identifies intents. Python applies the table below.
An explicit phrase match wins unless the model also identifies fraud. When
no phrase matches, the first rule matching a predicted intent wins.

The classifier lowercases the message and collapses whitespace for matching.
It looks for English phrases anywhere in the message. The first matching rule
wins, so a stolen card takes precedence over a duplicate charge even if the
charge is mentioned first.

| Phrase | Category | Priority | Department | Human review |
| --- | --- | --- | --- | --- |
| Someone stole my credit card / I found an unauthorized transaction | fraud | critical | finance | Yes |
| My application crashes | technical | high | engineering | Yes |
| I cannot log into my account | technical | high | support | No |
| I was charged twice | billing | medium | finance | Yes |
| How can I update my address | general | low | support | No |
| No phrase matched | general | medium | support | Yes |

## Architecture and decisions

The installable Python package lives in `src/fde_accelerator/`. The
`uv_build` backend packages it as `fde-accelerator`. The console command
calls `fde_accelerator.api:main` to start Uvicorn on `127.0.0.1:8000`.

- **`api.py`** handles HTTP requests and declares the response model. The API
  has no retrieval endpoint because it keeps no ticket history.
- **`models.py`** defines the Pydantic request and response models. One
  `StringConstraints` declaration handles trimming and length checks, so the
  same validation applies to HTTP requests and local use.
- **`config.py`** loads and validates environment settings.
- **`dependencies.py`** injects the selected prompt and provides the classifier through FastAPI's `Depends`.
  Tests can replace it through `app.dependency_overrides` to check how the
  endpoint passes a validated ticket to the classifier.
- **`classifier.py`** keeps the ordered rules and fallback independent of HTTP.
  The console example and API use the same classification logic.

## Tests and quality checks

```sh
uv run pytest -v
uv run pytest -v tests/test_api.py
uv run ruff format --check .
uv run ruff check .
uv build
```

The first command runs the full suite. The second runs only HTTP integration
tests using FastAPI's in-process test client, so no running server is needed.
The tests use rules or mock clients even when `.env` selects `llm`.
The other tests cover validation boundaries, rule precedence, normalization,
fallback routing, and the sample script.

GitHub Actions runs the format check, lint, full test suite, and package build
on pushes and pull requests. The build produces a source archive and a wheel
in `dist/`.

To try the built wheel in a separate environment, stop any server using port
8000, then run the following from the repository root:

```sh
uv run --isolated --no-project --with dist/*.whl fde-accelerator
```

Repeat the health request above to verify the installed command.
