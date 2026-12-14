# Comandos de Python para FDE Accelerator

Ejecutá los comandos desde la raíz del repositorio, donde está [pyproject.toml](pyproject.toml). Los ejemplos usan macOS y zsh. Con `uv run` podés trabajar sin activar `.venv` a mano.

## Arranque rápido

En la primera terminal, instalá las dependencias y levantá FastAPI con el clasificador de reglas. Funciona sin API key, incluso si tu `.env` tiene configurado un LLM.

```bash
uv sync --locked
CLASSIFIER_PROVIDER=rules uv run uvicorn fde_accelerator.api:app --reload
```

En otra terminal, comprobá que el servicio responde y clasificá un ticket sintético.

```bash
curl -sS --fail-with-body http://127.0.0.1:8000/health -w '\n'

curl -sS --fail-with-body http://127.0.0.1:8000/tickets/classify \
  --json '{"id":1,"message":"Someone stole my credit card"}' \
  | uv run python -m json.tool
```

Esperá `"status": "ok"` en el primer caso y `"category": "fraud"`, `"priority": "critical"` y `"requires_human_review": true` en el segundo. Abrí [Swagger UI](http://127.0.0.1:8000/docs) para probar la API desde el navegador. Frená el servidor con `Ctrl+C`.

## Entorno y dependencias con uv

Si venís de TypeScript, estas equivalencias son aproximadas.

| En Node.js | En este proyecto | Para qué sirve |
| --- | --- | --- |
| `package.json` | `pyproject.toml` | Declara dependencias, versión de Python y comandos instalables. |
| `package-lock.json` | `uv.lock` | Registra las versiones resueltas para reproducir el entorno. |
| `node_modules/` | `.venv/` | Aísla el intérprete y los paquetes del proyecto. |
| `npm ci` | `uv sync --locked` | Sincroniza el entorno y falla si el lockfile necesita cambios. |
| `npx` | `uv run` | Ejecuta herramientas del entorno del proyecto. |

```bash
uv --version
uv python install                 # Usa la versión de .python-version (3.12)
uv sync --locked                  # Crea o actualiza .venv
uv run python --version           # Versión efectiva dentro del proyecto
uv run python -c 'import sys; print(sys.executable)'
```

Si en la terminal aparece `(base)` de Conda, fijate en la ruta del último comando. Debería terminar en `.venv/bin/python`.

| Quiero… | Comando |
| --- | --- |
| Ver las dependencias directas | `uv tree --depth 1` |
| Ver quién necesita Pydantic | `uv tree --invert --package pydantic` |
| Consultar la versión y ubicación de FastAPI | `uv pip show fastapi` |
| Detectar incompatibilidades entre paquetes instalados | `uv pip check` |
| Comprobar si `uv.lock` está actualizado | `uv lock --check` |
| Simular una actualización de FastAPI | `uv lock --upgrade-package fastapi --dry-run` |
| Leer la ayuda de un comando | `uv help sync` |

### Cómo agregar o quitar paquetes

Estos ejemplos **modifican el proyecto**. Usalos solo cuando necesites cambiar dependencias. `rich` y `pytest-cov` son ejemplos opcionales.

```bash
uv add rich                  # Dependencia de la aplicación
uv remove rich
uv add --dev pytest-cov      # Herramienta para desarrollo y tests
uv remove --dev pytest-cov
git diff -- pyproject.toml uv.lock
```

## Ejecutar y explorar Python

| Comando | Qué hace |
| --- | --- |
| `uv run python main.py` | Ejecuta un archivo. En este repo clasifica cuatro tickets con reglas, sin levantar la API. |
| `uv run python -c 'print(2 + 2)'` | Ejecuta una expresión o un fragmento de código desde la terminal. |
| `uv run python -m json.tool evals/tickets.json` | Ejecuta el módulo `json.tool` de la biblioteca estándar para validar e indentar JSON. |
| `uv run python` | Abre la consola interactiva de Python (REPL). Salí con `exit()` o `Ctrl+D`. |

Probá esto **dentro de la consola de Python** para explorar cómo Pydantic procesa un ticket.

```python
from fde_accelerator.models import Ticket

ticket = Ticket(id=1, message="  I was charged twice  ")
ticket.model_dump()  # Diccionario con el mensaje sin espacios externos
ticket.model_dump_json()  # El mismo contenido como texto JSON
Ticket(id=0, message="Hola")  # Provoca un ValidationError porque id debe ser positivo
```

## FastAPI y configuración

Para usar el proveedor configurado en tu entorno, elegí **una** de estas opciones. Con `llm`, clasificar un ticket puede generar cargos si apuntás a un servicio pago.

```bash
uv run uvicorn fde_accelerator.api:app --reload
```

`fde_accelerator.api:app` indica el módulo que Uvicorn importa y el objeto FastAPI que sirve. `--reload` reinicia el servidor cuando guardás cambios en el código Python.

```bash
uv run fde-accelerator
```

Este comando ejecuta `main()` de [api.py](src/fde_accelerator/api.py) mediante el punto de entrada declarado en `pyproject.toml`. Arranca sin recarga automática.

### Verificar el entorno sin mostrar credenciales

```bash
test -e .env || cp .env.example .env
git check-ignore .env
uv run python -c 'from fde_accelerator.config import get_classifier_provider, get_prompt_version; print(get_classifier_provider(), get_prompt_version())'
```

La primera línea conserva cualquier `.env` existente. La segunda debería imprimir `.env`. La última muestra el proveedor y el prompt que leería un proceso nuevo. Los valores predeterminados son `rules` y `v2`. Reiniciá el servidor después de editar `.env`. Una variable escrita antes de `uv run` tiene prioridad sobre `.env` solo para ese comando.

### Si el puerto 8000 está ocupado

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
CLASSIFIER_PROVIDER=rules uv run uvicorn fde_accelerator.api:app --reload --port 8001
```

Cambiá también el puerto en las URLs de `curl` y Swagger.

### Enviar mensajes con apóstrofes

Con `--json @-`, curl lee el JSON de la entrada estándar. El bloque delimitado por `EOF` conserva el apóstrofe de `don't` y evita que la terminal interprete el contenido.

```bash
curl -sS --fail-with-body http://127.0.0.1:8000/tickets/classify \
  --json @- -w '\n' <<'EOF'
{"id":10,"message":"I don't recognize this transaction."}
EOF
```

Encontrás más casos en [tickets-curl.md](tickets-curl.md).

## Tests con pytest

Los tests usan dobles de prueba para el LLM. Podés ejecutarlos sin un servidor activo.

| Comando | Cuándo usarlo |
| --- | --- |
| `uv run pytest -q` | Ver un resumen rápido de toda la suite. |
| `uv run pytest -v` | Ver cada caso y su resultado. |
| `uv run pytest tests/test_api.py -v` | Probar solo los endpoints. |
| `uv run pytest tests/test_api.py::test_health_check -v` | Ejecutar una función concreta. |
| `uv run pytest -k 'fraud' -v` | Seleccionar casos cuyo nombre o identificador contiene `fraud`. |
| `uv run pytest --collect-only -q` | Listar los identificadores de los tests sin ejecutarlos. |
| `uv run pytest -x` | Parar en el primer fallo. |
| `uv run pytest --lf` | Repetir los últimos fallos. Si no hay fallos registrados, ejecuta todos. |
| `uv run pytest -s -x` | Ver los `print()` durante la ejecución y detenerse en el primer fallo. |
| `uv run pytest -x --pdb` | Abrir el depurador en el primer fallo. Usá `p variable` para inspeccionar un valor y `q` para salir. |

## Ruff, CI y empaquetado

Para reproducir los pasos de [GitHub Actions](.github/workflows/ci.yml) antes de un PR, ejecutá esta secuencia. Con `&&` cada paso corre únicamente si el anterior terminó bien.

```bash
uv python install &&
uv sync --locked &&
uv run ruff format --check . &&
uv run ruff check . &&
uv run pytest -v &&
uv build
```

`format --check` revisa el formato. `check` busca problemas de código, como imports sin usar. `uv build` genera en `dist/` un paquete instalable (`.whl`) y una distribución del código fuente (`.tar.gz`).

Si Ruff informa problemas, estos comandos **editan archivos**. Revisá el resultado antes de volver a correr los controles.

```bash
uv run ruff check --fix .
uv run ruff format .
git status --short
git diff
```

## Evaluar los clasificadores

El evaluador llama directamente al clasificador. Podés apagar FastAPI. Para obtener una referencia sin usar un LLM, ejecutá lo siguiente.

```bash
uv run python scripts/evaluate_classifier.py --help
uv run python scripts/evaluate_classifier.py --provider rules
```

Por defecto usa [los 26 casos JSON](evals/tickets.json) y guarda un reporte con fecha en `evals/results/`. El caso 17 repite el 3. Compará `metrics` con `unique_metrics` para ver cuánto afecta ese duplicado. Para los 200 casos en JSONL, seguí [la guía de evaluaciones](evals/README.md).

### Probar un LLM local con Ollama

Estos ejemplos requieren Ollama en ejecución y el modelo `qwen3:4b` instalado. `ollama list` muestra los modelos disponibles. Si te falta, `ollama pull qwen3:4b` descarga varios GB.

Los comandos fijan la URL local y usan `ollama` como valor ficticio de la clave. Conservá esas líneas juntas para evitar usar las credenciales o el proveedor remoto de tu `.env`.

```bash
OPENAI_BASE_URL=http://127.0.0.1:11434/v1 OPENAI_API_KEY=ollama \
  OPENAI_MODEL=qwen3:4b uv run python scripts/llm_demo.py
```

Para comparar el prompt predeterminado `v2` con el experimental `v3`, ejecutá dos evaluaciones con el mismo modelo. Cada una procesa 26 tickets sintéticos.

```bash
for version in v2 v3; do
  OPENAI_BASE_URL=http://127.0.0.1:11434/v1 OPENAI_API_KEY=ollama \
    uv run python scripts/evaluate_classifier.py \
    --provider llm --model qwen3:4b --prompt-version "$version"
done
```

### Leer los resultados

Si tenés `jq`, podés resumir los reportes y localizar errores de clasificación desde la terminal.

```bash
jq '{provider, model, prompt_version, accuracy: .metrics.accuracy, fraud_recall: .metrics.fraud_recall, fallback_count}' evals/results/*.json

jq '.results[] | select(.correct == false) | {ticket_id, expected_category, category}' evals/results/*.json
```

Revisá `fallback_count` antes de comparar prompts. Cuando falla el LLM, el servicio recurre a las reglas y exige revisión humana. Esos aciertos también cuentan en `accuracy`.
