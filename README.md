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
CLASSIFICATION_PROMPT_VERSION=v2
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama
OPENAI_MODEL=qwen3:4b
```

### Choosing a prompt

The LLM provider reads `CLASSIFICATION_PROMPT_VERSION` when resolving the
classifier. The rules provider ignores it.

| Value | Instructions |
| --- | --- |
| `v1` | Identify the customer's intents. |
| `v2` | Add fraud detection and distinguish unauthorized payments from billing disputes. |
| `v3` (default) | Also consider negation, hypothetical situations and resolved incidents. |

Omitting the variable keeps the previous V3 behavior. Empty or unknown
versions raise a configuration error before client creation. To add another
version, create a module in `src/fde_accelerator/prompts/` and register its
prompt text in `prompts/prompts.py`. See the [evaluation guide](evals/README.md)
to compare versions on the same synthetic tickets.

The classifier checks the settings when FastAPI resolves the dependency.
An unknown provider or invalid configuration raises an error. The LLM client
uses a 30-second timeout with no automatic retries. If the provider fails or
returns invalid, incomplete, or empty output, the phrase rules determine
the category, priority, and department. These tickets always require human
review, even for login and address changes. An explicit `unknown` intent
also requires review. This safeguard applies only in LLM mode.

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
- **`dependencies.py`** provides the classifier through FastAPI's `Depends`.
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
