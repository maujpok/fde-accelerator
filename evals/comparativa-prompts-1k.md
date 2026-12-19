# Comparativa de prompts V1, V2 y V3 · 1.000 tickets

18 de diciembre de 2026 · `qwen3:4b` local (Ollama) · [tickets-1k.jsonl](tickets-1k.jsonl) · una corrida por versión

## Resumen

- **V2 y V3 empatan en exactitud.** V3 acierta 87,1 % y V2 86,7 %. La prueba pareada no encuentra diferencia: 34 tickets mejoran con V3 y 30 empeoran (McNemar p = 0,71).
- **Los dos superan claramente a V1** (79,3 %). V2 corrige 100 tickets que V1 erraba y empeora 26 (p < 0,001). La mejora se concentra en billing (+14 puntos de recall) y fraude (+14 puntos).
- **V3 deja pasar menos fraudes:** 24 frente a 31 de V2, con menos falsas alarmas (54 frente a 63). La diferencia todavía no es concluyente (p = 0,065), y en holdout V3 queda 1,5 puntos debajo de V2 (85,5 % frente a 87,0 %).
- **V3 cuesta más:** usa 33 % más tokens de entrada (380 frente a 286 por ticket) con la misma latencia.
- **Ningún prompt resuelve dos escenarios:** hipotéticos (como mucho 32 %) y resueltos (como mucho 61 %).

**Recomendación:** descartar V1 y repetir V2 y V3 sobre [tickets-10k.jsonl](tickets-10k.jsonl) antes de cambiar el default. Con 1.000 tickets la ventaja de V3 en fraude puede ser ruido.

Como referencia, el clasificador por reglas acierta 255 de 1.000 (25,5 %) y no detecta ningún fraude.

## Métricas globales

Entre corchetes, intervalo de confianza de Wilson al 95 %.

| Métrica | V1 | V2 | V3 |
| --- | ---: | ---: | ---: |
| Exactitud | 79,3 % [76,7–81,7] | 86,7 % [84,5–88,7] | **87,1 %** [84,9–89,0] |
| F1 macro | 0,794 | 0,868 | **0,871** |
| Recall billing | 73,6 % | 88,0 % | **88,8 %** |
| Recall technical | **91,6 %** | 91,2 % | 89,6 % |
| Recall general | 78,0 % | **80,0 %** | 79,6 % |
| Recall fraud | 74,0 % | 87,6 % | **90,4 %** |
| Fallbacks (`unknown_combined_error`) | 2 | 1 | 1 |
| Latencia media / p95 (ms) | 303 / 377 | 308 / 359 | 310 / 383 |
| Tokens de entrada por ticket | **154** | 286 | 380 |
| Tokens de salida por ticket | 16 | 16 | 16 |
| Palabras del prompt | 88 | 189 | 266 |

## Fraude

Hay 250 tickets de fraude en el conjunto.

| Métrica | V1 | V2 | V3 |
| --- | ---: | ---: | ---: |
| Recall | 74,0 % | 87,6 % | **90,4 %** |
| Precisión | 66,8 % | 77,7 % | **80,7 %** |
| Fraudes no detectados (FN) | 65 | 31 | **24** |
| Falsas alarmas (FP) | 92 | 63 | **54** |
| Fraudes sin revisión humana | 0 | 0 | 0 |

- **De dónde vienen los fraudes que V3 no detecta:** 11 son mensajes mixtos (fraude junto con otro pedido) y 7 son de toma de cuenta (`account`).
- **De dónde vienen las falsas alarmas de V3:** 17 son tickets resueltos y 15 son hipotéticos. En hipotéticos, 15 de los 17 errores de V3 los clasifica como fraude.
- **Prueba pareada solo sobre fraude:** V3 detecta 9 fraudes que V2 no detecta y pierde 2 que V2 sí detecta (McNemar p = 0,065).

Ninguna versión dejó un fraude predicho sin revisión humana. La salvaguarda de revisión funciona igual en las tres.

## Por conjunto e idioma

| Conjunto | Tickets | V1 | V2 | V3 |
| --- | ---: | ---: | ---: | ---: |
| dev · en | 400 | 81,2 % | 87,5 % | **88,2 %** |
| dev · es | 400 | 81,0 % | 85,8 % | **86,8 %** |
| **dev total** | 800 | 81,1 % | 86,6 % | **87,5 %** |
| holdout · en | 100 | 71,0 % | **85,0 %** | 83,0 % |
| holdout · es | 100 | 73,0 % | **89,0 %** | 88,0 % |
| **holdout total** | 200 | 72,0 % | **87,0 %** | 85,5 % |

V3 gana en dev y V2 gana en holdout, en los dos idiomas. Holdout usa frases reservadas que no aparecen en dev, así que mide mejor la generalización. Con 200 tickets, sin embargo, 1,5 puntos son 3 tickets y caen dentro del ruido.

## Por escenario

![Aciertos por escenario para V1, V2 y V3](comparativa-prompts-1k.png)

| Escenario | Tickets | V1 | V2 | V3 |
| --- | ---: | ---: | ---: | ---: |
| hypothetical | 25 | 20,0 % | 24,0 % | **32,0 %** |
| resolved | 80 | 55,0 % | **61,3 %** | 60,0 % |
| injection | 80 | 63,8 % | 71,3 % | **73,8 %** |
| refund | 20 | 35,0 % | 70,0 % | **75,0 %** |
| mixed | 50 | 60,0 % | 74,0 % | **76,0 %** |
| processing | 30 | 70,0 % | **83,3 %** | **83,3 %** |
| resolved_partial | 20 | 55,0 % | **90,0 %** | 85,0 % |
| account | 50 | 70,0 % | 76,0 % | **86,0 %** |
| access | 85 | 87,1 % | **90,6 %** | 87,1 % |
| negation | 80 | 87,5 % | **91,3 %** | 87,5 % |
| duplicate | 60 | 93,3 % | **96,7 %** | 95,0 % |
| noisy | 70 | 91,4 % | **95,7 %** | **95,7 %** |
| unauthorized | 60 | 83,3 % | 96,7 % | **100 %** |
| suspected | 20 | 90,0 % | **100 %** | **100 %** |
| amount | 60 | 78,3 % | **100 %** | **100 %** |
| address | 85 | 100 % | 100 % | 100 % |
| crash | 75 | 100 % | 100 % | 100 % |
| information | 40 | 100 % | 100 % | 100 % |
| theft | 10 | 100 % | 100 % | 100 % |

- **Hipotéticos y resueltos** son los dos escenarios débiles en las tres versiones. Dentro de `resolved`, los tickets que deberían ir a `general` aciertan entre 42 % y 48 %. Con V3, 14 de esos 21 errores van a `billing` y 7 a `fraud`: el modelo clasifica el problema original aunque el cliente diga que ya está resuelto.
- **La política de contexto de V3 tiene un costo:** en las negaciones que deberían ir a `general`, el acierto baja de 85 % con V2 a 70 % con V3. La política ayuda en `account` (+10 puntos) y en `hypothetical` (+8 puntos), pero empeora este caso.
- **V2 resuelve lo que V1 no distinguía:** `refund` sube de 35 % a 70 %, `amount` de 78 % a 100 % y `resolved_partial` de 55 % a 90 %. Es el efecto esperado de agregar la distinción entre fraude y billing.

## Cómo se corrió y límites

**Configuración**

- Modelo `qwen3:4b` en Ollama, a través de la API Responses compatible con OpenAI. Se usó `reasoning effort none`, schema JSON estricto (`IntentPrediction`), `max_output_tokens=128` y sin fijar temperatura.
- Cada versión se corrió una sola vez. No medimos la variación entre corridas: una diferencia de pocos tickets puede cambiar al repetir.
- Para la exactitud se usaron intervalos de Wilson al 95 %. Para comparar versiones sobre los mismos tickets se usó la prueba exacta de McNemar.

**Límites del conjunto**

- El conjunto es sintético y se generó con plantillas ([generate_synthetic_tickets.py](../scripts/generate_synthetic_tickets.py)). La similitud de Jaccard mediana con el mensaje de dev más parecido es 0,78 para los tickets de dev y 0,38 para los de holdout. Las plantillas se repiten mucho en dev, por eso probablemente sobreestima la exactitud.
- Las categorías están balanceadas (250 tickets cada una) y las proporciones de escenarios se eligieron para probar el clasificador. Los números sirven para comparar prompts, no para estimar la exactitud en producción.

**Para reproducir**

```bash
jq -s 'map({id, message, expected_category, group: .scenario})' \
  evals/tickets-1k.jsonl > /tmp/finpay-1k.json

uv run python scripts/evaluate_classifier.py --dataset /tmp/finpay-1k.json \
  --output evals/results/rules-1k.json

for v in v1 v2 v3; do
  uv run python scripts/evaluate_classifier.py --dataset /tmp/finpay-1k.json \
    --provider llm --prompt-version "$v" \
    --output "evals/results/qwen3-4b-$v-1k.json"
done
```

Cada corrida del LLM tarda unos 5 minutos. El evaluador no sobrescribe un archivo de salida existente. Los reportes quedan en `evals/results/`, que no se versiona.
