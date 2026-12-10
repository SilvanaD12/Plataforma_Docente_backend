# QA-06 · Tiempos de respuesta y límite de Gemini

Evidencia de QA-06 ([plan](../../../../specs/005-atributos-calidad/plan.md#qa-06--tiempos-de-respuesta-y-límite-de-gemini), [tareas](../../../../specs/005-atributos-calidad/tasks.md)): tiempo de respuesta al crear pedidos de generación en paralelo y tiempo límite de cada llamada a Gemini.

## Qué mide

- **Parte A, tiempo límite por llamada.** Ninguna llamada a Gemini queda colgada más de 60 s. El límite es `LLM_CALL_DEADLINE_SECONDS` (`infrastructure/settings.py`): 60 por defecto y nunca más de 60. Se aplica de punta a punta en `infrastructure/llm/call_deadline.py`, para texto, imagen, voz y embeddings. Al vencer, el paso sigue con el respaldo (generador por reglas, tarjeta de la imagen o voz del navegador) y el motivo «Gemini no respondió en 60 s».
- **Parte B, tiempo de respuesta.** 5 docentes, cada uno con su cuenta, su curso, su unidad y su material, envían a la vez una secuencia (8 tipos × 5) con `POST /api/v1/generation-requests`. Meta: **p95 < 500 ms** en ese `POST`.

## Entorno

- Mac local: Apple M1, 8 GB de RAM, macOS 26.5.2; Python 3.12.16 (`backend/.venv`).
- PostgreSQL 17.8 con pgvector 0.8.1 en Docker (`backend/docker-compose.yml`, imagen `pgvector/pgvector:0.8.1-pg17`, contenedor `backend-db-1`, puerto 5433 del equipo). Migraciones aplicadas con dbmate antes de la corrida.
- Un solo proceso de `uvicorn`, fuera de Docker, con:
  - `LLM_PROVIDER=rules` (generador por reglas, sin Gemini) y sin `LLM_API_KEY`;
  - `EMBEDDINGS_ENABLED=false` (búsqueda `bm25_fallback`), `MEDIA_GENERATION_ENABLED=false` y `TOPIC_SEARCH_ENABLED=false`;
  - `GENERATION_MAX_WORKERS` y `GENERATION_REQUIRE_PLAN` por defecto (2 y `true`).
- El script corre en el mismo equipo. Las 5 cuentas son de prueba: el correo de `EVAL_EMAIL` con `.carga1` a `.carga5` antes de la @.
- Ninguna clave de API.

## Comandos

Los dos bloques se copian y pegan tal cual en bash o zsh, cada uno en su terminal, abierta en `backend/`. Antes, `.env` debe estar copiado de `.env.example` (sin clave de API) y con `POSTGRES_PORT=5433`. Las variables no se comparten entre terminales: cada bloque define las suyas.

**Terminal 1: base de datos y servidor.** El servidor queda en primer plano y su salida va a `server.log`. Se detiene con Ctrl+C al terminar la medición.

```bash
docker compose up -d --wait db
docker compose run --rm dbmate up

unset LLM_API_KEY
export DATABASE_URL='postgres://platform5e:cambiar-en-local@localhost:5433/platform5e?sslmode=disable'
export LLM_PROVIDER=rules EMBEDDINGS_ENABLED=false MEDIA_GENERATION_ENABLED=false TOPIC_SEARCH_ENABLED=false
.venv/bin/python -m uvicorn platform5e.main:create_application --factory --app-dir src --host 127.0.0.1 --port 8000 \
  > ../docs/evidence/carga-y-concurrencia/QA-06/server.log 2>&1
```

**Terminal 2: medición y pruebas del tiempo límite**, con el servidor de la terminal 1 en marcha. La contraseña de las cuentas de prueba se pide al pegar el bloque: no se muestra ni queda en el historial.

```bash
unset LLM_API_KEY
FECHA=$(date -u +%Y%m%dT%H%M%SZ)
export EVAL_EMAIL="carga.qa06.${FECHA}@correo.pe"
# Contraseña de las cuentas de prueba: 8 caracteres o más.
printf 'Contraseña de prueba (8 caracteres o más): '
read -rs EVAL_PASSWORD
echo
export EVAL_PASSWORD

.venv/bin/python scripts/measure_generation_load.py --api http://127.0.0.1:8000 --teachers 5 \
  | tee "../docs/evidence/carga-y-concurrencia/QA-06/run-${FECHA}.log"

# El script nombra el JSON con su propia hora (evaluation/results/load-rules-AAAAMMDDTHHMMSSZ.json):
# se copia el más reciente.
cp "$(ls -t evaluation/results/load-rules-*.json | head -n 1)" ../docs/evidence/carga-y-concurrencia/QA-06/

# Pruebas del tiempo límite (parte A)
.venv/bin/python -m pytest tests/unit/test_llm_call_deadline.py \
  "tests/unit/test_plan_drafting.py::test_a_timeout_falls_back_within_the_deadline" -v
```

Desde T021, el script crea y aprueba el plan de cada docente (`POST /api/v1/generation-plans`) antes de los envíos simultáneos. Los tiempos medidos son solo los de `POST /api/v1/generation-requests`.

## Qué hace el script

`backend/scripts/measure_generation_load.py --teachers 5` mide qué pasa cuando varios docentes generan al mismo tiempo:

1. **Preparación.** Crea 5 cuentas separadas (el correo de `EVAL_EMAIL` con `.carga1` a `.carga5`), cada una con su curso, su unidad y su material procesado.
2. **Plan.** Para cada docente crea y aprueba un plan de 8 tipos × 5 recursos (`POST /api/v1/generation-plans` y `/approve`). Se hace antes de medir, así que no entra en los tiempos.
3. **Envío simultáneo.** Abre un hilo por docente y los suelta a la vez con una barrera, para que los 5 `POST /api/v1/generation-requests` lleguen juntos. De cada uno guarda el código HTTP y el tiempo de respuesta en ms.
4. **Seguimiento.** Consulta cada pedido (`GET /api/v1/generation-requests/[id]`) hasta su estado final y guarda cuándo se creó, empezó y terminó, sus pasos y si alguno usó el respaldo o agotó el tiempo límite.
5. **Informe.** Imprime el resumen (p50, p95 y máximo del `POST`) y guarda el detalle en `evaluation/results/load-rules-<fecha>.json`.

Nunca imprime ni guarda el token de sesión, la contraseña ni claves de API.

## Resultados

| Corrida | Envíos | `POST` p50 | `POST` p95 | `POST` máximo | Pedidos terminados | Creado→terminado p50 / p95 | Recursos | Pasos con respaldo | `DEADLINE_EXCEEDED` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original, 16/11/2026 | 5 de 5 con 202 | 80 ms | 96 ms | 99 ms | 5 `succeeded` | 1,4 s / 1,8 s | 125 | 0 de 40 | 0 |
| Nueva, 03/12/2026 (04/12 02:19 UTC) | 5 de 5 con 202 | 66 ms | 68 ms | 68 ms | 5 `succeeded` | 1,3 s / 1,6 s | 55 | 0 de 40 | 0 |

**Meta p95 < 500 ms: cumple en las dos corridas.**

- **Corrida original.** Fue antes de T021: cada pedido llevaba los parámetros de la secuencia, sin plan.
- **Corrida nueva.** Cada pedido parte de un plan aprobado, así que la cantidad de recursos la fija el plan.
- **Recursos y rechazos por repetición.** No se comparan entre las dos corridas: 125 y 50 en la original, 55 y 40 en la nueva.
- **Tiempo de punta a punta.** Iniciado→terminado fue p50 0,6 s y p95 0,6 s en la nueva corrida.

## Gráfico

Tiempo de respuesta del `POST` de cada docente y duración de cada pedido, de creado a terminado, en las dos corridas. Generado con [`../graficos.py`](../graficos.py) a partir de los dos JSON de esta carpeta.

![Tiempos de QA-06](graficos/qa06-tiempos.png)

## Qué significan los resultados

- **El docente no espera a la IA.** Los 5 `POST` respondieron entre 62 y 68 ms con 202 Accepted en la corrida nueva, muy lejos de la meta de 500 ms. El `POST` solo valida, guarda y encola el pedido; la generación ocurre en segundo plano y la interfaz muestra el avance.
- **Los 5 envíos simultáneos tardan casi lo mismo.** Que lleguen juntos no hace más lento a ninguno: el servidor no se bloquea mientras genera.
- **La duración de punta a punta muestra la cola de trabajo.** Hay 2 trabajadores (`GENERATION_MAX_WORKERS=2`): los dos primeros pedidos empiezan de inmediato y terminan en unos 0,7 s, y los demás esperan su turno y terminan entre 1,3 y 1,7 s. Ningún pedido se perdió ni falló.
- **Ninguna llamada puede colgarse.** El límite de 60 s por llamada a Gemini está probado en 18 pruebas: al vencer, el paso sigue con el respaldo y el pedido termina igual. Con el generador por reglas no hubo ningún paso con respaldo ni `DEADLINE_EXCEEDED`.

## Cómo se prueba el límite de 60 s

Las llamadas reales a Gemini no se prueban aquí (gastan créditos). El límite se prueba sin red, con un transporte falso que envía la respuesta de a poco y nunca dispara el timeout de httpx. Salida completa: [`pytest-deadline.txt`](pytest-deadline.txt), **18 pruebas, todas pasan** (03/12/2026).

- **El valor del límite.** `test_the_call_deadline_is_at_most_60_seconds`, en 7 casos: vacío, 30, 0,5, 120, 0, −5 y texto. Un valor mayor que 60, vacío o inválido queda en 60.
- **El límite manda sobre el timeout.** Con `test_llm_timeout_seconds_cannot_go_above_the_call_deadline`, `LLM_TIMEOUT_SECONDS` no supera el límite. Con `test_the_factory_gives_every_gemini_adapter_the_deadline_and_a_capped_timeout`, cada adaptador de Gemini recibe el límite.
- **Texto.** Con un límite de 0,3 s:
  - `test_a_trickling_text_answer_ends_at_the_deadline_with_a_generic_reason` y `test_the_call_ends_long_before_the_trickle_does`: la llamada termina antes de 0,55 s, con el motivo genérico.
  - `test_the_retry_after_invalid_json_shares_the_same_deadline`: el reintento por JSON inválido usa el mismo plazo.
  - `test_the_step_falls_back_to_the_rules_with_the_reason`: el paso pasa al generador por reglas con el motivo.
  - `test_a_fast_answer_is_not_affected`: una respuesta rápida no cambia.
- **Imagen, voz y embeddings.** `test_a_trickling_media_answer_falls_back_with_the_reason[imagen]` y `[voz]`, y `test_a_trickling_embedding_answer_ends_at_the_deadline_with_the_reason`.
- **Plan de generación.** `test_plan_drafting.py::test_a_timeout_falls_back_within_the_deadline`: si Gemini no responde dentro del límite, el plan se arma con reglas.

## Archivos

- `load-rules-20261116T063405Z.json`: informe del script de la corrida original (16/11/2026), sin cambios.
- `load-rules-20261204T021911Z.json`: informe del script de la corrida nueva, copiado de `backend/evaluation/results/`. Trae cada `POST` (estado y ms), cada pedido con sus pasos y el resumen (`summary.postMs`).
- `run-20261203.log`: salida completa de consola del script en la corrida nueva.
- `server.log`: salida de `uvicorn` durante la corrida nueva. Incluye el alta de las 5 cuentas, los planes, los 5 `POST /api/v1/generation-requests` con 202 y las consultas de estado. El `GET /api/v1/generator` del inicio es la comprobación de que el servidor estaba listo.
- `graficos/qa06-tiempos.png`: gráfico de arriba.
- `pytest-deadline.txt`: salida de las pruebas del tiempo límite. La ruta de la carpeta personal se cambió por `~`.

## Límites

- **Solo en local.** Un solo equipo, con el script y el backend en la misma máquina, y la base en un contenedor local. No es Render ni Neon.
- **Generador por reglas, sin Gemini.** El `POST` solo encola el pedido, así que su tiempo no depende del proveedor. La duración de punta a punta con Gemini es otra, y la acota el límite de 60 s por llamada.
- **5 pedidos por corrida.** El p95 de 5 muestras es casi el máximo. La capacidad con más usuarios la miden QA-17 y QA-18.
- **El límite de 60 s está probado con un proveedor falso**, no con una llamada real a Gemini que se cuelgue.

Ningún archivo de esta carpeta contiene tokens, contraseñas ni claves de API. La contraseña de las cuentas de prueba se generó al azar en la terminal y no quedó guardada.
