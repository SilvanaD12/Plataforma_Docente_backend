# Criterios de falla, recuperación, MTTR y MTBF — QA-18

> **Pendiente de validar con Sergio** (QA-16). Se aplicaron en `run3` el 2026-12-09 (sección 4 y sección 10 de
> [`summary.md`](summary.md)).

- **Tarea:** QA-18 (`specs/005-atributos-calidad/tasks.md`), en coordinación con QA-16.
- **Script:** `backend/performance/monitor_availability.py`, con pruebas en `backend/tests/unit/test_monitor_availability.py`.
- **Base:** rama `test/qa-18-mttr-docker-scaling`, desde `main` en `ccc8c53`.

## 1. Por qué las corridas anteriores no permiten calcular MTTR ni MTBF

En `run1` (18/11/2026), `run2c` y `run2` (04/12/2026), resumidas en [`summary.md`](summary.md):

- la API no devolvió errores 5xx y no cayó en ningún escalón;
- los errores de red del cliente fueron aislados (0,06 %, 0,03 % y 0,06 %), lejos del 5 % durante 30 s;
- `measure_recovery.py` sondeó `/health` 60 s después de la carga y midió `RRe-1-G = 0,00 s` en las tres.

Sin ninguna caída no hay intervalos de falla. Para medir MTTR hace falta una corrida con carga fija y fallas inyectadas
(`run3`).

## 2. Definiciones

| Concepto | Definición |
| :--- | :--- |
| **Falla (evento)** | Una respuesta 5xx, un *timeout* de más de 10 s o un error de conexión. Las respuestas 429 (`RATE_LIMIT_EXCEEDED` y `TOO_MANY_ACTIVE_REQUESTS`) son límites configurados o reglas de negocio: se cuentan aparte y no son falla. |
| **Inicio de una caída** | Lo primero que ocurra de: (a) **2 sondeos seguidos** de `/health` sin 200 o más lentos que 10 s; la caída empieza en el **primero** de esos sondeos. Un solo sondeo fallido o lento no es caída. (b) Una racha de **30 s seguidos** con más del 5 % de errores en la carga; la caída empieza **al comenzar la racha**, para medir el tiempo real sin servicio. |
| **Recuperación** | El primer instante t₀ en que `/health` responde 200 en menos de 1 s y la carga tiene menos del 1 % de errores, **siempre que siga así 30 s seguidos**. La caída termina en t₀, no al final de esos 30 s. Si vuelve a fallar antes, la caída sigue abierta. |
| **Duración de una caída** | dᵢ = t_rec,i − t_falla,i |
| **MTTR** | Promedio de dᵢ sobre las **caídas inyectadas** que se recuperaron. |
| **MTBF** | Tiempo en servicio (tiempo total − Σ dᵢ) dividido entre el número de **fallas espontáneas**. Si no hay ninguna: «0 fallas espontáneas en X min; MTBF > X min». |

### Por qué el MTBF no se calcula con las caídas inyectadas

Una caída inyectada la provoca la prueba en el momento que elegimos (cada pocos minutos, a mano). Si se dividiera el
tiempo en servicio entre esas caídas, el MTBF mediría el ritmo de la inyección y no la confiabilidad del servicio.
Por eso se informan dos cifras distintas:

- **MTTR:** con las caídas inyectadas, porque lo que mide es cuánto tarda el servicio en volver.
- **MTBF:** solo con las fallas que ocurran sin provocarlas, durante la misma carga fija.

El script distingue unas de otras con el registro de inyecciones (`run3-injections.csv`): una caída es inyectada si
empieza dentro de los 15 s siguientes a una inyección registrada.

## 3. Cómo se calcula (`monitor_availability.py`)

- Envía un sondeo a `/health` cada 1 s **a intervalo fijo, sin esperar la respuesta anterior**. Cada sondeo tiene su
  propio tiempo límite de 10 s, el mismo umbral de lentitud del criterio de falla, así que un `/health` lento no
  retrasa el siguiente envío. Guarda los sondeos tal como ocurrieron en `run3-health-raw.csv`, con la hora de envío
  (`timestamp`) y la de respuesta (`responded_at`).
- Al terminar, aplica los criterios y escribe `run3-health.csv` con el estado evaluado
  (`timestamp, status, latency_ms, state, responded_at`), `run3-incidents.csv`, `run3-summary.md` y
  `run3-availability.png`. El umbral de la gráfica sale del criterio activo.
- Con caídas inyectadas, el resumen llama a la disponibilidad **«disponibilidad con fallas inyectadas cada N min»**:
  la calcula sobre caídas que provocó la prueba, así que no es la disponibilidad real del sistema.

### Regla de huecos (definida antes de la corrida real de `run3`)

- **Huecos de `docker stats`.** Si coinciden con una caída inyectada (de la orden de `kill -9` a healthy, ±2 s) se
  esperan y no invalidan la corrida: `docker stats` espera al contenedor que se reinicia. Fuera de las caídas, un hueco
  de más de 5 s la invalida, como en el paso 2. La prueba corta del script lo mostró: sus 3 inyecciones abrían huecos
  de `docker stats` y, con la regla del paso 2, la corrida salía inválida aunque el monitor de `/health` había sondeado
  cada 1 s durante las 3 caídas (mayor intervalo entre sondeos: 1,04 s, 1,07 s y 1,0 s). El paso 2 no se volvió a
  marcar: sigue con la regla estricta.
- **Huecos del monitor de `/health`: no se toleran.** Si durante una caída (desde la inyección previa hasta 2 s después
  de la recuperación, con el sondeo anterior y el siguiente) pasan **más de 2 s entre dos envíos de sondeo**, el
  monitor no observó la caída entera y **esa caída no vale para el MTTR**. Lo calcula
  `run_scaling_events.py probe-check` y queda en `run3-probe-check.csv`.
- **Intento 1 de `run3`.** El monitor de entonces esperaba cada respuesta antes de enviar el siguiente sondeo, y los
  `/health` lentos abrieron intervalos de 6,76 s y 2,07 s en las caídas 1 y 3. Solo valió la caída 2. Se cambió el
  monitor al envío a intervalo fijo y se repite `run3`. Detalle en
  [`run3/intento-1/diagnostico.md`](run3/intento-1/diagnostico.md).
- La tasa de error por segundo sale del `*_stats_history.csv` de Locust. Las fallas de la carga se clasifican con
  `*_failures.csv` en 5xx, conexión o *timeout*, 429 y otras.
- **429 en Locust:** no se cambia `locustfile.py` (lo usa QA-17). La corrida se hace con
  `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0`, así que no hay 429 de QA-16; los `TOO_MANY_ACTIVE_REQUESTS` se cuentan aparte en
  el resumen. Si aparecieran en la tasa por segundo, el resumen lo indica.

## 4. Diseño de `run3` (ejecutado el 2026-12-09: intento 1 descartado para el MTTR, intento 2 aceptado)

Resultado del intento 2: **MTTR oficial de 9,42 s** (n = 2, solo caídas válidas) y MTTR de referencia de 10,94 s
(n = 3). Detalle en la sección 10 de [`summary.md`](summary.md).

- **Orden:** primero la configuración de Docker de la fase 2 (`backend/docker-compose.scale.yml`); `run3` corre sobre
  ella con **1 réplica**.
- **Carga fija:** Locust con el mismo `locustfile.py` de la fase 2, al **70 % de la carga máxima conforme** medida con
  1 réplica (p95 ≤ 5 s y errores ≤ 5 %), durante **al menos 15 min**. Pila local con `LLM_PROVIDER=rules`,
  `EMBEDDINGS_ENABLED=false`, `MEDIA_GENERATION_ENABLED=false`, `TOPIC_SEARCH_ENABLED=false` y
  `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0`. Nunca contra producción.
- **Inyección de fallas:** al menos **3 veces**, con `kill -9` al proceso de la réplica desde la VM de Docker:
  `docker run --rm --pid=host nginx:1.28.0-alpine kill -9 <PID>`. El PID se lee con
  `docker inspect -f "{{.State.Pid}}" <contenedor>` justo antes de cada inyección, porque cambia en cada reinicio.
  El script registra la hora de cada inyección en `run3-injections.csv`, el archivo que lee `--injections`, y
  `docker inspect -f "{{.RestartCount}} {{.State.Status}}"` confirma que el contenedor se reinició solo.
- **Separación:** las inyecciones van separadas **al menos 3 min**. Docker aumenta la espera entre reinicios si un
  contenedor cae varias veces seguidas, y eso inflaría el MTTR.
- **Por qué `kill -9` al proceso:** en el paso 1 de la fase 2 se compararon tres métodos (detalle en
  [`../escalamiento-docker/paso1/resultados-paso1.md`](../escalamiento-docker/paso1/resultados-paso1.md)):

  | Método | ¿Sube `RestartCount`? | Código de salida | Salida → arranque | Muerte → `healthy` | ¿Reinicio automático? |
  |---|---|---|---|---|---|
  | `docker compose exec api sh -c "kill 1"` | Sí | 0 | 0,10 s | 8,9 s (medido desde el comando) | Sí |
  | `docker kill --signal=SIGKILL <contenedor>` | No | 137 | — | — | No |
  | `kill -9` al PID del proceso desde la VM | Sí | 137 | 0,72 s | 12,2 s | Sí |

  - **`kill 1` se descartó:** envía SIGTERM y Uvicorn se apaga de forma ordenada, con código 0. Eso no representa una
    falla real.
  - **`docker kill` se descartó:** Docker lo trata como una parada manual, y `unless-stopped` no reinicia el contenedor.
  - **`kill -9` al proceso se eligió:** mata Uvicorn sin apagado (código 137), como un fallo del proceso o el OOM
    killer, y Docker lo reinicia solo.
- **Resultados:** sección «10. Corrida 3 — Disponibilidad, MTTR y MTBF (run3)» en [`summary.md`](summary.md), sin cambiar
  las secciones 1 a 9 ni los archivos de `run1`, `run2c` y `run2`. Se aclara que `run3` corre en contenedor y las
  anteriores en Uvicorn local, así que **no se comparan directamente**.
