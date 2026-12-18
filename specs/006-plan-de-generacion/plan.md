# Plan del plan de generación

**Rama** `docs/gen-p1-generation-plan-spec` (feature `006-plan-de-generacion`) · **Fecha** 2026-11-22 · **Ficha** [GEN-P1 · GEN-P2 · GEN-P3](spec.md)

[Research](research.md) · [Modelo de datos](data-model.md) · [Contrato OpenAPI](contracts/generation-plans.openapi.yaml) · [Validación](quickstart.md) · [Tareas](tasks.md)

## Resumen

Se agrega una etapa de planificación obligatoria antes de generar. El plan es un recurso propio (`generation-plans`), creado de forma síncrona con una llamada a la IA acotada a 60 s (QA-06) o con un planificador por reglas determinista. Congela la evidencia, reparte los conceptos del tema entre los ítems sin repetirlos y se valida en cada escritura. El docente lo revisa, lo edita y lo aprueba en la pestaña Generación.

El pedido de generación de GEN-01 parte del plan aprobado (`{planId, planVersion}`): un paso por ítem, la evidencia del plan, cada recurso redactado por separado con su bloque de conceptos y el resumen de lo ya cubierto, y una comprobación de cobertura que rechaza con `kind: plan` lo que se sale de su ítem. Mientras el frontend no use el plan, el cuerpo anterior crea un plan implícito; la regeneración desde Revisión lee el ítem del recurso sin escribir el plan. Si algún fragmento del plan ya no existe, generar o regenerar responde `409 PLAN_EVIDENCE_STALE`.

## Contexto técnico

| Campo | Valor |
| --- | --- |
| Lenguaje | Python 3.12 en el backend. React 18, TypeScript y Vite en el frontend (`src/features/generation`). |
| Dependencias principales | FastAPI, Pydantic 2, SQLAlchemy 2 y httpx, como GEN-01. No se agregan dependencias. |
| Almacenamiento | PostgreSQL con pgvector en despliegue y SQLite en desarrollo y pruebas. Tabla nueva `gen_generation_plans`; columnas nuevas `plan_id` y `plan_version` en `gen_generation_requests` y `plan_item_position` en `gen_generation_steps` (migración de dbmate). |
| Pruebas | pytest (unitarias, integración, e2e con servidor real y arquitectura) en el backend. Vitest y Playwright en el frontend. Sin proveedores reales: Gemini falso con transporte HTTP falso y `LLM_PROVIDER=rules`. |
| Objetivos de rendimiento | Crear un plan: p95 < 1 s con reglas y < 30 s con Gemini, nunca más de 60 s más la recuperación ([quickstart V9](quickstart.md#v9--tiempos)). Generar desde el plan no cambia los tiempos de GEN-01 más que en la comprobación de cobertura (léxica, milisegundos). |
| Restricciones | Hasta 8 tipos y de 1 a 5 recursos por tipo, como GEN-01. Una llamada a la IA por plan, con el límite de `LLM_CALL_DEADLINE_SECONDS`. `POST /generation-plans` entra en las rutas costosas de QA-16. |

Acuerdos con otros módulos (no bloquean el diseño, sí algunas tareas):

1. **MAT-P2 (Sergio):** `ReferentsPort` y, con MAT-01, `EvidenceProviderPort.existing_fragment_ids` para la evidencia vigente.
2. **CUR-P3 (Silvana):** `SessionTypologyPort`, con la sesión contada cuando un plan pasa a `used` ([research R9](research.md#r9-contexto-de-sesión-cur-p3)).
3. **CUR-P2 (Silvana):** `ResourceCatalogPort` con los campos de [research R6](research.md#r6-catálogo-configurable-cur-p2).
4. **REV-P3 (Juan):** el aviso léxico de duplicados que ve el docente en Revisión (`domain/review/duplication.py`, umbral 0,70 con `REVIEW_DUPLICATE_THRESHOLD`), ya integrado; los embeddings quedaron como trabajo futuro ([specs/001, research D13](../001-revision-citas/research.md#d13-detección-de-duplicidad-de-recursos-y-preguntas-rev-p3)). La [medición de P4](#medición-de-p4) no depende de él.

## Revisión de la Constitución

| Principio | Antes del diseño | Después del diseño |
| --- | --- | --- |
| I. Arquitectura hexagonal | ✅ GEN-01 ya usa puertos hacia Cuentas, Material y Revisión. | ✅ Cuatro puertos nuevos o ampliados (`ReferentsPort`, `SessionTypologyPort`, `ResourceCatalogPort`, `EvidenceProviderPort.existing_fragment_ids`) y un puerto de repositorio. El dominio del plan no depende de infraestructura; `test_layer_dependencies.py` lo verifica. |
| II. Contrato OpenAPI | ⚠️ No hay contrato del plan; los demás equipos programan contra él. | ✅ [Contrato de diseño](contracts/generation-plans.openapi.yaml) validado con `openapi-spec-validator`; se implementa y se exporta a `docs/api/openapi.json`, que la CI compara. |
| III. Evidencia y aprobación | ⚠️ Un plan podría citar fragmentos que el docente borró después. | ✅ Cada ítem cita la evidencia congelada; generar o regenerar con fragmentos que ya no existen responde `PLAN_EVIDENCE_STALE`. La verificación de anclaje de cada recurso no cambia. |
| IV. Aislamiento por docente y unidad | ✅ | ✅ Un plan ajeno responde igual que uno inexistente; `existing_fragment_ids` filtra por docente y unidad, con prueba de integración de dos docentes. |
| V. Pruebas y entrega por módulo | ✅ | ✅ Cada tarea indica sus pruebas ([tasks](tasks.md)); la validación cubre PLAN-C1 a PLAN-C15 ([quickstart](quickstart.md)). |

No hay infracciones que justificar.

## Reutilización del código existente

| Pieza | Dónde está | Uso en el plan |
| --- | --- | --- |
| Pedido en segundo plano, idempotencia y cupo | `application/use_cases/generation/` (GEN-01) | El pedido sigue igual; solo cambian su cuerpo y su origen de evidencia. La idempotencia del plan copia la regla de `payload_hash`. |
| Normalización y frases del tema | `domain/generation/topic_coverage.py` (QA-05) | Conceptos repetidos, conceptos candidatos y comprobación de cobertura. Comprobar el tema al crear el plan. |
| Límite por llamada y motivos públicos | `infrastructure/llm/call_deadline.py`, `application/services/provider_errors.py` (QA-06, PR #43) | La llamada que arma el plan y el `fallbackReason`. |
| Esquema de respuesta por tipo | `response_schema` de `gemini_language_model.py` (T073) | Esquema propio del plan. |
| Rechazos con motivo y `fallbackReason` | `prompt_drafting.py`, `step_drafting.py` (T073) | Nuevo `kind: plan`. |
| Control de repetición y `secuenciaPrevia` | `domain/generation/sequence.py`, `step_drafting.py` | Se mantienen; el resumen de lo ya cubierto agrega los conceptos de cada recurso. |
| Términos clave y BM25 | `domain/materials/text_analysis.py` | Planificador por reglas. |

## Estructura del proyecto

### Documentación

```
specs/006-plan-de-generacion/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md, tasks.md
└── contracts/generation-plans.openapi.yaml
```

### Código fuente

Backend (`backend/src/platform5e/`):

| Capa | Archivo | Cambio |
| --- | --- | --- |
| Dominio | `domain/generation/generation_plan.py` | Nuevo: plan, ítems, estados y transiciones. |
| Dominio | `domain/generation/plan_validation.py` | Nuevo: `validate_plan`, `does_not_cover`, reparto de `covers` en bloques. |
| Aplicación · puertos | `application/ports/outbound/generation_plan_repository_port.py`, `referents_port.py`, `session_typology_port.py`, `resource_catalog_port.py` | Nuevos. |
| Aplicación · puertos | `application/ports/outbound/evidence_provider_port.py` | `existing_fragment_ids`. |
| Aplicación · servicios | `application/services/generation/rule_based_planner.py`, `plan_prompting.py` | Nuevos: planificador por reglas; prompt, esquema y conversión del plan de la IA. |
| Aplicación · servicios | `application/services/generation/prompt_drafting.py`, `step_drafting.py`, `rule_based_generator.py` | Ítem del plan en el prompt, comprobación de cobertura, prompt genérico y redactor genérico para tipos nuevos de texto. |
| Aplicación · casos de uso | `application/use_cases/generation/create_generation_plan.py`, `get_generation_plan.py`, `update_generation_plan.py`, `approve_generation_plan.py` | Nuevos. |
| Aplicación · casos de uso | `start_generation_request.py`, `run_generation_request.py`, `start_regeneration.py` | Plan aprobado, plan implícito, evidencia vigente, un paso por ítem, regeneración desde el ítem sin escribir el plan. |
| Infraestructura | `infrastructure/persistence/repositories/sqlalchemy_generation_plan_repository.py`, `backend/database/migrations/<fecha>_generation_plans.sql` | Nuevos. |
| Infraestructura | `infrastructure/llm/gemini_language_model.py` | `generate_plan` con su esquema y el límite de QA-06. |
| Infraestructura | `infrastructure/adapters/material_evidence_adapter.py` y adaptadores provisionales de referentes, sesiones y catálogo | `existing_fragment_ids` y adaptadores vacíos o sobre el catálogo actual. |
| Infraestructura | `infrastructure/adapters/generation_regeneration_adapter.py` | `PLAN_EVIDENCE_STALE` en la respuesta a Revisión. |
| Infraestructura · HTTP | `infrastructure/http/routers/generation_plans.py`, `schemas/generation_plans.py` | Nuevos. |
| Infraestructura · HTTP | `routers/generation_requests.py`, `schemas/generation_requests.py` | Cuerpo `{planId, planVersion}`, `kind: plan`, `PLAN_EVIDENCE_STALE`. |
| Configuración | `infrastructure/settings.py`, `main.py` | `GENERATION_REQUIRE_PLAN` y el cableado. |
| Contrato | `docs/api/openapi.json` | Exportado con `scripts/export_openapi.py`. |

Evaluación y scripts: `evaluation/collect_samples.py` y `scripts/measure_generation_load.py` crean el plan antes de generar (T021); `evaluation/measure_duplication.py`, nuevo, mide P4 (T019).

Frontend (`src/features/generation/`): `api/generationPlansApi.ts`, `model/generationPlan.ts` (tipos del contrato y reglas de edición), `hooks/useGenerationPlan.ts` (crear, recuperar, guardar con versión y aprobar) y `components/PlanReview.tsx` (ítems por etapa, conceptos, fragmentos, referentes, tipologías, problemas y avisos).

## Orden de entrega

1. **Dominio** (T001 a T003): plan, transiciones, validación y reparto de conceptos. No depende de otro módulo.
2. **Puertos y repositorio** (T004, T005): adaptadores provisionales para MAT-P2, CUR-P3 y CUR-P2; `existing_fragment_ids` con MAT-01; tabla y migración.
3. **Planificadores** (T006, T007): primero por reglas, después con Gemini y respaldo.
4. **Casos de uso y router** (T008 a T010): exportar OpenAPI. El frontend puede empezar con el contrato y un API simulado.
5. **Generación desde el plan** (T011 a T015): pedido con plan y evidencia vigente, pasos por ítem, cobertura y `kind: plan`, regeneración desde el ítem, tipos nuevos del catálogo.
6. **Frontend** (T016 a T018).
7. **Medición y cierre** (T019 a T022): tiempos, P4, fin de la transición y respuestas del profesor.

## Cómo probar en local

Backend con SQLite y el generador por reglas, sin ninguna clave de API. Desde `backend/`:

```bash
export DATABASE_URL="sqlite:///$(pwd)/plan-local.db"
export LLM_PROVIDER=rules EMBEDDINGS_ENABLED=false MEDIA_GENERATION_ENABLED=false TOPIC_SEARCH_ENABLED=false
unset LLM_API_KEY   # GENERATION_REQUIRE_PLAN=true por defecto (T021): todo pedido parte de un plan aprobado
.venv/bin/python -m uvicorn platform5e.main:create_application --factory --app-dir src --host 127.0.0.1 --port 8000
```

Solo para probar a mano el cuerpo anterior (V7 a), arrancar con `GENERATION_REQUIRE_PLAN=false`.

Pruebas automáticas, el contrato y los escenarios de [quickstart](quickstart.md) (V1 a V8 y V12 con reglas; V3 con Gemini falso):

```bash
.venv/bin/python -m pytest tests/unit tests/architecture tests/integration tests/e2e -q \
  --cov=platform5e.domain --cov=platform5e.application --cov-fail-under=80
python scripts/export_openapi.py && git diff --exit-code -- ../docs/api/openapi.json
```

Con PostgreSQL en Docker, los mismos comandos de la pila local de [QA-17](../005-atributos-calidad/plan.md#qa-17--concurrencia-y-capacidad-con-locust).

**Tiempo del plan (T020, [quickstart V9](quickstart.md#v9--tiempos)).** Con el backend de arriba (`LLM_PROVIDER=rules`), en otra terminal desde `backend/`:

```bash
export EVAL_EMAIL=latencia.plan@correo.pe
read -rs EVAL_PASSWORD && export EVAL_PASSWORD   # la contraseña no queda en el historial
.venv/bin/python scripts/measure_plan_latency.py --api http://127.0.0.1:8000   # 20 planes de la secuencia de V1
```

Imprime p50, p95 y máximo de `POST /generation-plans` y el planificador de cada plan (`generator.usesAi` y `attempts`), y guarda el informe en `evaluation/results/plan-latency-rules-<fecha>.json`. Solo corre contra `localhost`, `127.0.0.1` o `::1`. Con Gemini (opcional): el mismo comando con el backend en `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite` (el de producción) y la clave local.

## Medición de P4

[Research R7](research.md#r7-medición-de-la-duplicación-p4) y [quickstart V10](quickstart.md#v10--duplicación-p4). El script `evaluation/measure_duplication.py` (T019):
- prepara la unidad con `corpus_t067`;
- pide 5 veces (`--runs`, 5 por defecto) la secuencia de 8 tipos de texto × 2 recursos (con `--mode plan`, creando y aprobando el plan sin cambios);
- calcula la evidencia principal de «no repetición»: las oraciones casi repetidas y los conceptos explicados en más de un recurso ([research R7](research.md#r7-medición-de-la-duplicación-p4));
- calcula la tasa de pares duplicados con la meta de P4, con su propia similitud y no con REV-P3. Con `--similarity auto`, usa el coseno de embeddings de Gemini si hay modelo, con los umbrales calibrados en [research R7](research.md#r7-medición-de-la-duplicación-p4) (`--threshold 0.885 --sentence-threshold 0.865`). Sin modelo, usa la similitud léxica de `most_similar`, marcada como provisional;
- informa por corrida los pasos de la IA y del respaldo, los avisos del plan y si el plan salió de Gemini o de reglas;
- escribe los resultados en `docs/evidence/calidad-ia/GEN-P4/`.

**Interruptor de medición `GENERATION_IMPLICIT_PLAN`.** Solo sirve para medir P4. Con `true` (por defecto) el cuerpo anterior crea un plan implícito, como pide [research R2](research.md#r2-el-plan-es-obligatorio-compatibilidad-del-pedido-sin-plan). Con `false`, el cuerpo anterior se redacta como antes de GEN-P1: sin plan implícito, sin comprobación del plan y con los prompts de entonces.
- **Nunca en `false` en Render ni en producción.** No se define en el panel de Render; el valor por defecto es `true`.
- `GENERATION_REQUIRE_PLAN=true` tiene prioridad: el pedido sin plan se rechaza con `422 PLAN_REQUIRED` aunque el interruptor esté en `false`.
- Un plan aprobado (`{planId, planVersion}`) se genera igual con los dos valores.

**El modelo, siempre explícito.** Toda medición (P4, Ragas, carga) define `LLM_MODEL` con el modelo de generación de producción, `gemini-3.5-flash-lite`, que es también el modelo por defecto del código y el de Render, y el que se declara en el informe. Es el mismo con el que se midieron la v1 a la v4. El juez de Ragas usa `gemini-3.8-flash`: solo califica y no tiene el tope de 60 s de la generación. El 17/12/2026 se probó `gemini-3.8-flash` para generar y se descartó: en el piloto de GEN-P4 los 8 pasos cayeron al generador por reglas por errores 503, 429 y tiempos de espera de Google (0 de 8 pasos con IA), y una llamada mínima tardó 3 min 10 s, frente a 2,1 s con `gemini-3.5-flash-lite` ([evidencia de la v6](../../docs/evidence/calidad-ia/GEN-P4/README.md)). Sin `LLM_MODEL` el backend ya usa `gemini-3.5-flash-lite`; la v5 se corrió con el modelo por defecto anterior (`gemini-3.8-flash`), con otros tiempos y mucho más respaldo, y se descartó ([research R7](research.md#r7-medición-de-la-duplicación-p4)).

**Las dos corridas usan el mismo código, el mismo servidor y la misma base**, con Gemini y el corpus de T067; solo cambia `GENERATION_IMPLICIT_PLAN` al arrancar el backend. Así la diferencia medida es la del plan, no la de otras correcciones del código. Desde `backend/`, con la clave local de Gemini en la terminal del backend (nunca en Render):

```bash
# Terminal del backend: misma base para las dos corridas
export DATABASE_URL="sqlite:///$(pwd)/p4.db" LLM_PROVIDER=gemini GENERATION_REQUIRE_PLAN=false
export LLM_MODEL=gemini-3.5-flash-lite   # el de producción y el del código
read -rs LLM_API_KEY && export LLM_API_KEY   # la clave no queda en el historial

# 1. Línea base: GENERATION_IMPLICIT_PLAN=false (solo para medir)
GENERATION_IMPLICIT_PLAN=false .venv/bin/python -m uvicorn platform5e.main:create_application --factory \
  --app-dir src --host 127.0.0.1 --port 8000
# 2. Con plan: detener el backend y arrancarlo otra vez con la misma base y GENERATION_IMPLICIT_PLAN=true
GENERATION_IMPLICIT_PLAN=true .venv/bin/python -m uvicorn platform5e.main:create_application --factory \
  --app-dir src --host 127.0.0.1 --port 8000
```

```bash
# Otra terminal, mientras corre cada backend. La cuenta debe ser siempre la misma: la que crea los pedidos es la
# única que puede leerlos después para recalcular o calibrar (otra cuenta recibe 404).
export EVAL_EMAIL=duplicacion.p4@correo.pe
read -rs EVAL_PASSWORD && export EVAL_PASSWORD   # la contraseña no queda en el historial
# Con el backend 1 (línea base)
.venv/bin/python evaluation/measure_duplication.py --mode baseline --corpus evaluation/corpus_t067 --runs 5 \
  --quantity 2 --threshold 0.885 --sentence-threshold 0.865 --out ../docs/evidence/calidad-ia/GEN-P4/v4-gemini-baseline.json
# Con el backend 2 (plan), con la comparación con la meta
.venv/bin/python evaluation/measure_duplication.py --mode plan --corpus evaluation/corpus_t067 --runs 5 \
  --quantity 2 --threshold 0.885 --sentence-threshold 0.865 --out ../docs/evidence/calidad-ia/GEN-P4/v4-gemini-plan.json \
  --compare ../docs/evidence/calidad-ia/GEN-P4/v4-gemini-baseline.json
```

- **Guarda de la línea base:** si un pedido de `--mode baseline` vuelve con un plan, el backend tiene el interruptor encendido. El script se detiene sin escribir el informe.
- **Qué dice el informe:** cada uno registra el valor del interruptor con que se midió (`server`).
- **Con reglas:** lo mismo con `LLM_PROVIDER=rules` y sin clave, y `--out …/rules-*.json`.
- **`faithfulness`:** con `--faithfulness`, en el mismo informe ([research R7](research.md#r7-medición-de-la-duplicación-p4), «Fidelidad»).

**Medición final (v5).** Las dos corridas con los arreglos de T027, 5 corridas por modo, los umbrales de `calibration-v2.json` y la fidelidad. En la terminal de la medición hacen falta Ragas (`pip install -r evaluation/requirements.txt` en el entorno de la medición, como para `run_ragas.py`) y la clave del juez; sin Ragas o sin clave, la medición se detiene antes de generar.

```bash
export EVAL_EMAIL=duplicacion.p4@correo.pe
read -rs EVAL_PASSWORD && export EVAL_PASSWORD   # la contraseña no queda en el historial
read -rs GEMINI_API_KEY && export GEMINI_API_KEY   # el juez de run_ragas.py; la clave no queda en el historial
# Con el backend 1 (línea base, GENERATION_IMPLICIT_PLAN=false)
.venv/bin/python evaluation/measure_duplication.py --mode baseline --corpus evaluation/corpus_t067 --runs 5 \
  --quantity 2 --threshold 0.885 --sentence-threshold 0.865 --faithfulness \
  --out ../docs/evidence/calidad-ia/GEN-P4/v5-gemini-baseline.json
# Con el backend 2 (plan, GENERATION_IMPLICIT_PLAN=true)
.venv/bin/python evaluation/measure_duplication.py --mode plan --corpus evaluation/corpus_t067 --runs 5 \
  --quantity 2 --threshold 0.885 --sentence-threshold 0.865 --faithfulness \
  --out ../docs/evidence/calidad-ia/GEN-P4/v5-gemini-plan.json --compare ../docs/evidence/calidad-ia/GEN-P4/v5-gemini-baseline.json
```

- **Juez:** el modelo de `run_ragas.py` (`--judge-model`, o `RAGAS_JUDGE_MODEL`), con 2 llamadas a la vez (`--judge-concurrency`). Si el plan gratuito limita las solicitudes por minuto, `--judge-concurrency 1`.
- **Errores del juez:** quedan en cada recurso. Para calificar solo esos después, sin generar: `--recompute --from ../docs/evidence/calidad-ia/GEN-P4/v5-gemini-plan.json --faithfulness --out ../docs/evidence/calidad-ia/GEN-P4/v5-gemini-plan.json` (con los mismos `--threshold` y `--sentence-threshold`).
- **Informes anteriores:** `--recompute --faithfulness` también califica la v4; la primera vez lee los textos citados de la API con la misma cuenta.
- **Qué mirar:** `summary.faithfulness` (media, `atLeastTarget`, `aiOnly`, `byType`) y `comparison.faithfulness` (`difference` y `planMeetsTarget`). Las cifras de conceptos de la v5 no se comparan con las de la v3 y la v4 (otra extracción, T027 b).

**Sin perder corridas.**
- **Al inicio:** el informe de `--compare` y los de `--from` se comprueban antes de iniciar sesión. Si falta uno o no se puede leer, la medición se detiene sin generar. Si la línea base todavía no existe, se mide sin `--compare` y se compara después con `--recompute --from <informe> --compare <línea base>`.
- **Durante la medición:** después de cada corrida se escribe `<informe>.partial.json` (por ejemplo `v5-gemini-plan.partial.json`, con `"partial": true`). El informe se escribe antes de calificar, otra vez con cada puntaje del juez y antes de comparar; al terminar, el parcial se borra.
- **Si la comparación falla:** el informe queda escrito con `comparisonError` y la medición termina con el resumen.

**Rearmar un informe con pedidos que ya terminaron** (`--from-requests`). Si una medición se cortó después de generar, sus pedidos siguen en la base del backend. El informe se rearma con ellos desde la API, como lo habría armado la medición: pasos, generadores, plan, recursos, textos, textos citados y conceptos. Después siguen las métricas, `--faithfulness` y `--compare`, sin generar otra vez.
- Hace falta el mismo backend y la misma base, `--mode` del modo con que se generaron (se comprueba con el plan de cada pedido) y la misma cuenta.
- La clave de idempotencia de cada corrida (`key`) queda en `null`: la API no la devuelve.
- Los ids se leen de la base, solo para lectura. La clave empieza con `p4-<modo>-<run-id>-`:

```bash
sqlite3 -readonly v5.db "SELECT id, idempotency_key, status FROM gen_generation_requests
  WHERE idempotency_key LIKE 'p4-plan-%' ORDER BY created_at"
# Con el backend sobre la misma base (v5.db) y la misma cuenta:
.venv/bin/python evaluation/measure_duplication.py --mode plan --from-requests <id1> <id2> <id3> <id4> <id5> \
  --threshold 0.885 --sentence-threshold 0.865 --faithfulness \
  --out ../docs/evidence/calidad-ia/GEN-P4/v5-gemini-plan.json --compare ../docs/evidence/calidad-ia/GEN-P4/v5-gemini-baseline.json
```

**Calibrar los umbrales** con los informes guardados. Los informes traen los textos de los recursos; los anteriores, sin textos, se leen de la API con el mismo backend, la misma base y **la misma cuenta que los creó**. Si la API no devuelve un pedido (otra cuenta, otra base), la calibración se detiene con el motivo.

```bash
.venv/bin/python evaluation/measure_duplication.py --calibrate \
  --from ../docs/evidence/calidad-ia/GEN-P4/v3-gemini-plan.json ../docs/evidence/calidad-ia/GEN-P4/v3-gemini-baseline.json \
  --out ../docs/evidence/calidad-ia/GEN-P4/calibration-v3.json
```

**Recalcular sin generar** (solo embeddings) un informe con las métricas corregidas, y compararlo. Los dos informes se recalculan con los mismos umbrales; para leer los conceptos que los informes v3 no guardan, con la misma cuenta:

```bash
.venv/bin/python evaluation/measure_duplication.py --recompute --from ../docs/evidence/calidad-ia/GEN-P4/v3-gemini-baseline.json \
  --threshold 0.885 --sentence-threshold 0.865 --out ../docs/evidence/calidad-ia/GEN-P4/v3r-gemini-baseline.json
.venv/bin/python evaluation/measure_duplication.py --recompute --from ../docs/evidence/calidad-ia/GEN-P4/v3-gemini-plan.json \
  --threshold 0.885 --sentence-threshold 0.865 --out ../docs/evidence/calidad-ia/GEN-P4/v3r-gemini-plan.json \
  --compare ../docs/evidence/calidad-ia/GEN-P4/v3r-gemini-baseline.json
```

Después se vuelve a correr la medición con `--threshold` y `--sentence-threshold` sugeridos, si cambian.

**Cómo leer los informes** ([research R7](research.md#r7-medición-de-la-duplicación-p4)):
1. **¿Los dos modos los redactó la IA?** `aiSteps` y `fallbackSteps` (con `fallbacks` y sus motivos), `undelivered` y `planGenerators` (planes de Gemini o de reglas).
2. **La evidencia de «no repetición»:** `crossTypeSentenceRate` (la principal) y `meanReexplainedEvidenceConcepts` con su tabla por concepto, y sus bajas en `comparison`; lo mismo en `aiOnly`, sin los recursos del respaldo.
3. **La tasa de pares:** `crossTypeDuplicateRate` y la de todos, con su umbral calibrado; `variants` aparte.

Meta (la de P4 se conserva para la tasa de pares entre tipos distintos): duplicación ≤ 5 % y al menos 50 % menos que la línea base, sin perder recursos ni bajar la `faithfulness` de 0,90. La evidencia principal de que no se repite contenido son las oraciones casi repetidas entre recursos de tipos distintos, que deben bajar con plan.

**Resultado con Gemini** (v3 recalculada y v4; detalle en [research R7](research.md#r7-medición-de-la-duplicación-p4)):
- **Oraciones casi repetidas entre tipos distintos:** −35 % en las dos corridas con plan. Es el resultado principal de P4.
- **Meta de P4, cumplida en parte:** pares entre tipos distintos ≤ 5 % en las dos; −50 % solo en la v3.
- **v5, descartada:** corrió con el modelo por defecto en lugar del de producción y con mucho respaldo. Su línea base queda solo como evidencia de la fidelidad por tipo.
- **Fidelidad con plan, sin verificar:** el criterio por tipo (los tipos de contenido ≥ 0,90 y ningún tipo baja más de 0,05 frente a la línea base, con `gemini-3.5-flash-lite`) queda para decidirlo con el profesor.

## Seguimiento de complejidad

No aplica: no hay infracciones de la Constitución.
