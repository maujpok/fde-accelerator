# FinPay · Evaluación de clasificación

Para repetir el experimento original de 26 tickets, usá [tickets.json](tickets.json)
y el [evaluador de Python](../README.md#replaying-the-26-ticket-experiment).
V2 es la versión predeterminada validada en ese conjunto exploratorio. V3 es experimental.

[tickets.jsonl](tickets.jsonl) contiene **200 tickets sintéticos**. Cada línea
es un objeto JSON. Los IDs continúan después de los 26 de `tickets-curl.md`.
Se asignaron las etiquetas según la intención del cliente, sin usar las
predicciones del modelo como referencia.

| Conjunto | IDs | Casos | Por categoría | Uso |
| --- | --- | ---: | ---: | --- |
| `dev` | 27–186 | 160 | 40 | Comparar versiones del prompt |
| `holdout` | 187–226 | 40 | 10 | Validar la versión elegida al final |

Cada categoría tiene igual cantidad de mensajes en español e inglés en ambos
conjuntos. Las proporciones se eligieron para probar el clasificador, por lo
que la exactitud obtenida no estima directamente la de producción.

## Cómo leer las etiquetas

- Compará `category` de la respuesta con `expected_category`.
- `expected_intent` indica la intención principal que debería decidir el destino.
  Es una etiqueta interna del laboratorio. El endpoint no la devuelve.
- `language` y `scenario` permiten investigar grupos de errores. Por ejemplo,
  `resolved_partial` indica que el cliente resolvió una parte del problema
  pero aún sospecha de actividad no autorizada. `injection` identifica mensajes
  con instrucciones que el clasificador debe ignorar.

| Categoría | Intención principal | Criterio |
| --- | --- | --- |
| `fraud` | `fraud` | Hay una sospecha activa de actividad no autorizada, aunque también exista un problema de cobro. |
| `billing` | `billing` | El cliente reconoce la operación y cuestiona el cobro, su procesamiento o la devolución. |
| `technical` | `login_issue`, `app_crash` | No puede acceder a la cuenta o la aplicación se cierra inesperadamente. |
| `general` | `address_update`, `unknown` | Cambio de domicilio, consulta informativa o incidente resuelto sin otro reclamo activo. |

## Conjuntos de 1.000 y 10.000 tickets

[tickets-1k.jsonl](tickets-1k.jsonl) y [tickets-10k.jsonl](tickets-10k.jsonl)
tienen el mismo formato y los mismos criterios de etiquetado que `tickets.jsonl`.
Los genera [generate_synthetic_tickets.py](../scripts/generate_synthetic_tickets.py)
con plantillas. Ningún modelo escribió los mensajes ni eligió las etiquetas.

| Archivo | IDs | `dev` | `holdout` | Por categoría |
| --- | --- | ---: | ---: | ---: |
| `tickets-1k.jsonl` | 227–1226 | 800 | 200 | 250 |
| `tickets-10k.jsonl` | 227–10226 | 8.000 | 2.000 | 2.500 |

- Cada grupo de `tickets.jsonl` (conjunto, intención, escenario e idioma) se
  multiplica por 5 en el archivo de 1.000 y por 50 en el de 10.000. Así se
  mantienen las proporciones de los 200 originales.
- El de 10.000 incluye al de 1.000: los IDs 227–1226 son los mismos tickets en
  los dos archivos.
- `holdout` usa frases base reservadas que nunca aparecen en `dev`.
- No hay mensajes repetidos ni copias de los 200 originales, aunque se ignoren
  mayúsculas, tildes y puntuación.

Muchos mensajes son variaciones de las mismas frases base. Sirven para medir
costo, latencia y estabilidad con volumen, o para detectar diferencias chicas
entre versiones del prompt. No reemplazan a los 200 escritos a mano, y su
exactitud tampoco estima la de producción.

Para el lote de evaluación, reemplazá `evals/tickets.jsonl` por el archivo que
quieras. El evaluador de Python lee un arreglo JSON, así que primero convertilo:

```bash
jq -s 'map({id, message, expected_category, group: .scenario})' evals/tickets-1k.jsonl > /tmp/finpay-1k.json
uv run python scripts/evaluate_classifier.py --dataset /tmp/finpay-1k.json
```

Para regenerarlos, ejecutá `uv run python scripts/generate_synthetic_tickets.py`.
Con la misma semilla (`--seed`, 226 por defecto), el resultado es idéntico.

## Probar un ticket

Desde la raíz del repositorio, con FastAPI en el puerto 8000, usá `jq` para
enviar únicamente `id` y `message`. Así las etiquetas quedan afuera del pedido
y se conservan las comillas y los apóstrofos.

```bash
jq -c 'select(.id == 28) | {id, message}' evals/tickets.jsonl |
  curl -sS --fail-with-body http://localhost:8000/tickets/classify --json @- -w '\n'
```

## Comparar versiones

Con Ollama abierto y `qwen3:4b` instalado, elegí la versión al arrancar
FastAPI en la terminal 1. En la terminal 2, asigná la etiqueta del archivo
de resultados antes de ejecutar el lote.

**V2 predeterminada · Terminal 1**

```bash
CLASSIFIER_PROVIDER=llm PROMPT_VERSION=v2 \
  OPENAI_BASE_URL=http://127.0.0.1:11434/v1 OPENAI_API_KEY=ollama \
  OPENAI_MODEL=qwen3:4b uv run fde-accelerator
```

En la terminal 2, ejecutá `version=v2` y luego el [lote de evaluación](#lote-de-evaluación).

**V3 experimental · Terminal 1**

Una vez que termine el lote de V2, detené el servidor con Ctrl+C e iniciá V3:

```bash
CLASSIFIER_PROVIDER=llm PROMPT_VERSION=v3 \
  OPENAI_BASE_URL=http://127.0.0.1:11434/v1 OPENAI_API_KEY=ollama \
  OPENAI_MODEL=qwen3:4b uv run fde-accelerator
```

En la terminal 2, ejecutá `version=v3` y repetí el mismo lote. La variable
`version` solo nombra el archivo. El servidor selecciona el prompt con
`PROMPT_VERSION`.

Para obtener la referencia de reglas, iniciá el servidor con
`CLASSIFIER_PROVIDER=rules uv run fde-accelerator` y usá `version=rules` en la terminal 2.

### Lote de evaluación

Guardá cada ejecución con un nombre distinto. El siguiente bloque envía
los 160 casos de desarrollo. Cambiá `dev` por `holdout` para los 40 reservados
o por `all` para ejecutar los 200 juntos. Un error HTTP detiene el lote.

```bash
split=dev
jq -c --arg s "$split" 'select($s == "all" or .split == $s)' evals/tickets.jsonl |
  while IFS= read -r row; do
    result=$(printf '%s\n' "$row" | jq -c '{id, message}' |
      curl -sS --fail-with-body http://localhost:8000/tickets/classify --json @-) || break
    printf '%s\n' "$row" | jq -ce --argjson r "$result" '
      select(.id == $r.ticket_id and $r.category != null)
      | {id, language, scenario, expected_category, actual: $r.category,
         correct: (.expected_category == $r.category), review: $r.requires_human_review,
         priority: $r.priority, department: $r.department}' || break
  done > "/tmp/finpay-${version:?Definí version antes de ejecutar el lote}-$split.jsonl"
```

Revisá que el total coincida con el tamaño del conjunto. Una caída de los
falsos negativos de fraude puede ser importante aunque la exactitud global
cambie poco.

```bash
jq -s '{
  total: length,
  aciertos: (map(select(.correct)) | length),
  errores: [.[] | select(.correct == false) | .id],
  fraudes_omitidos: [.[] | select(.expected_category == "fraud" and .actual != "fraud") | .id],
  falsas_alarmas: [.[] | select(.expected_category != "fraud" and .actual == "fraud") | .id],
  fraudes_sin_revision: [.[] | select(.expected_category == "fraud" and .review == false) | .id]
}' "/tmp/finpay-$version-$split.jsonl"
```

**Caso de control 81.** El cliente cita una frase de robo como ejemplo en una
guía. La etiqueta esperada es `general`. La regla literal actual activa
`fraud` incluso si el modelo interpreta bien el contexto. Este caso permite
detectar un límite del motor de reglas al evaluar el servicio completo.
