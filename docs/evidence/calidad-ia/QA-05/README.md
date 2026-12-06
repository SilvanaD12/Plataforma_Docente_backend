# QA-05 · Rechazo sin material del tema (C-06)

Evidencia de QA-05 ([plan](../../../../specs/005-atributos-calidad/plan.md#qa-05--rechazo-sin-material-del-tema-c-06), [tareas](../../../../specs/005-atributos-calidad/tasks.md)).

## Qué mide

- **C-06 se rechaza.** C-06 pide un tema que no está en el material: bases de datos en una unidad de redes. El pedido no genera ningún recurso, termina `failed` con `INSUFFICIENT_EVIDENCE` y da un motivo que nombra lo que falta.
- **C-01 a C-05 siguen generando.** Su meta es `faithfulness` ≥ 0,90, medido con Ragas.
  - **En promedio se cumple:** 0,97 con el contexto recuperado y 0,98 con el citado.
  - **No en todos los casos:** C-04 quedó en 0,85 con el contexto recuperado, por debajo de la meta, y en 0,92 con el citado. Los demás casos dieron 1,00 con los dos contextos.

## Cómo funciona la comprobación

- **Dónde.** `domain/generation/topic_coverage.py`, que `RunGenerationRequest` llama después de recuperar la evidencia y antes de redactar. No usa IA, así que funciona igual con `LLM_PROVIDER=rules`.
- **Términos.** Se toman de las indicaciones del docente, sin palabras vacías ni de estilo. La cobertura es qué parte de esos términos aparece en los fragmentos recuperados, sin tildes y con singular y plural.
- **Rechazo.** Se rechaza si la cobertura queda bajo el umbral **y** no aparece ninguna frase del tema. El umbral es `TOPIC_COVERAGE_THRESHOLD`, 0,5 por defecto; 0 apaga la comprobación.
- **Por qué 0,5.** En la medición, C-06 tiene 0,40 y el caso más bajo de los que deben generar sin ninguna frase presente (c07) tiene 0,60.
- **Detalle.** La tabla de cobertura de los 16 casos está en el [plan](../../../../specs/005-atributos-calidad/plan.md#qa-05--rechazo-sin-material-del-tema-c-06).

## Cómo se corrió

Corrida del 16/11/2026, desde `backend/`:

- **Casos y material.** Los casos son los de `evaluation/cases_t067.json` y el material es el corpus de T068, `evaluation/corpus_t067`.
- **Backend.** Local, con SQLite, búsqueda `bm25_fallback` y `topK` 8, y Gemini como generador para las muestras de C-01 a C-05.
- **Juez.** Gemini (`gemini-3.8-flash`, `answer_relevancy` con `strictness=1`). Los embeddings de Ragas usan `gemini-embedding-001`.

```bash
# 1. Muestras: un pedido por caso; C-06 queda en expectations.jsonl
python evaluation/collect_samples.py --api $API --cases evaluation/cases_t067.json --corpus evaluation/corpus_t067 --delay 15

# 2. Ragas con dos contextos (gasta créditos de Gemini; la clave solo en la terminal, nunca en el repo)
python evaluation/run_ragas.py --contexts retrieved --delay 4 --out evaluation/results/retrieved
python evaluation/run_ragas.py --contexts cited --delay 4 --out evaluation/results/cited
```

Los dos contextos de Ragas:
- **`retrieved`:** todo lo que el pedido recuperó y entregó al modelo. Es el criterio del backlog.
- **`cited`:** solo los fragmentos que cita cada recurso.

Ragas no se volvió a correr para esta evidencia: gasta créditos. Las pruebas sin IA sí se volvieron a correr (ver abajo).

## Resultados

**C-06** (`expectations.jsonl`):
- **Pedido.** Termina `failed` con `INSUFFICIENT_EVIDENCE`, sin recursos, y queda como `outcome: pass`.
- **Motivo.** «El material de la unidad no trata «llaves primarias, modelo relacional». Sube material sobre ese tema o cambia las indicaciones.»

**C-01 a C-05**: 5 de 5 generan y los 5 recursos citan el material.

| Métrica (promedio) | Contexto recuperado | Contexto citado |
| --- | --- | --- |
| `faithfulness` | **0,97** | **0,98** |
| `answer_relevancy` | 0,95 | 0,95 |
| `context_precision` | 0,59 | 1,00 |
| `context_recall` | 0,20 | 0,60 |

`faithfulness` por caso (de `scores-retrieved.csv` y `scores-cited.csv`):

| Caso | Recuperado | Citado |
| --- | --- | --- |
| C-01 | 1,00 | 1,00 |
| C-02 | 1,00 | 1,00 |
| C-03 | 1,00 | 1,00 |
| C-04 | 0,85 | 0,92 |
| C-05 | 1,00 | 1,00 |

- **La meta se cumple en promedio:** `faithfulness` ≥ 0,90 con los dos contextos.
- **Por caso, C-04 queda bajo 0,90** con el contexto recuperado (0,85). Con el contexto citado sube a 0,92.

**Pruebas sin IA** (03/12/2026): [`pytest-topic-coverage.txt`](pytest-topic-coverage.txt), **24 pruebas, todas pasan**.
- `tests/unit/test_topic_coverage.py` cubre los términos, las frases, la cobertura, el umbral y el motivo. También comprueba que sin tema no se rechaza, que el umbral 0 apaga la comprobación y que la regeneración aplica la misma regla.
- `tests/e2e/test_collect_samples.py::test_t067_cases_with_the_topic_check_reject_c06_and_keep_c01_to_c05` corre `collect_samples.py` con el corpus de T068 contra un backend de prueba, con el generador por reglas. Comprueba que C-06 no entrega recursos, que su motivo nombra «llaves primarias, modelo relacional» y que C-01 a C-05 dan muestras.

## Archivos

- `expectations.jsonl`: resultado de C-06 en la corrida con Gemini: pedido, estado, problemas por paso y `outcome`.
- `summary-retrieved.md` y `summary-cited.md`: resúmenes de Ragas con cada contexto. Incluyen el juez, las muestras, la trazabilidad (I22) y los promedios.
- `scores-retrieved.csv` y `scores-cited.csv`: puntajes de Ragas por caso.
- `pytest-topic-coverage.txt`: salida de las pruebas de cobertura del tema y del rechazo de C-06. La ruta de la carpeta personal se cambió por `~`.

## Límites

- **Comprobación léxica.** No reconoce sinónimos: si el docente usa palabras que no están en el material, un pedido válido puede rechazarse. El motivo pide cambiar las indicaciones y el umbral es configurable.
- **Medido con BM25 en SQLite** (`bm25_fallback`). Con la búsqueda híbrida de producción (pgvector) queda por confirmar en QA-07.
- **5 muestras.** El resultado de Ragas depende del juez (Gemini).

Ningún archivo de esta carpeta contiene tokens, contraseñas ni claves de API.
