# FDE Accelerator · Day 2

A FastAPI service that routes FinPay support tickets using ordered phrase matches.
Each response includes the ticket ID, category, priority, destination department,
and whether a person should review the ticket. The service does not store tickets
or call external services.

## Setup and run

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). The project
requires Python 3.12 or later and pins 3.12 in `.python-version`. From the root of
the Day 2 checkout, run:

```sh
uv python install
uv sync --locked
uv run fde-accelerator
```

The first two commands install the pinned Python version and create a project
environment with the package and locked development dependencies. No API keys
or database setup are required.

Open [Swagger UI](http://127.0.0.1:8000/docs) to try the API or view the
[OpenAPI schema](http://127.0.0.1:8000/openapi.json). Use a second terminal
for the requests below. Stop the server with Ctrl+C.

For automatic reload during development, start the server with
`uv run uvicorn fde_accelerator.api:app --reload`. To classify four sample
tickets locally without starting a server, run `uv run python main.py`.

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
