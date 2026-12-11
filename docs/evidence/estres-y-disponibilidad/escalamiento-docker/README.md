# Escalamiento horizontal con Docker Compose (fase 2 de QA-18)

Compara la API con **1 réplica** y con **2 réplicas** detrás de nginx, con el mismo escenario de Locust. También mide
qué pasa cuando se suma una réplica bajo carga y cuando una réplica cae. Todo corre en la pila local con
`LLM_PROVIDER=rules` y sin claves de IA, nunca contra producción (Render, Neon o Vercel).

> Estado (2026-12-09): pasos 1 a 5 completos. El paso 5 (`run3`, MTTR y MTBF) se informa en la sección 10 de
> [`../QA-18/summary.md`](../QA-18/summary.md).

## Resultados en breve

- **Carga máxima medida:** 200 usuarios con 2 réplicas, sin punto de quiebre.
- **Carga máxima conforme válida con 1 réplica:** 50 usuarios.
- **Comparación válida de 1 y 2 réplicas (paso 2): solo con 50 usuarios**, la única carga en la que los dos escalones
  son válidos. A esa carga no hay diferencia apreciable: 30,9 frente a 31,5 req/s y p95 de 348 frente a 357 ms.
- **Comparación exploratoria (paso 2): 25, 100 y 200 usuarios.** El escalón de 1 réplica es inválido en las tres
  cargas (huecos de muestreo de 5,8, 5,7 y 5,5 s; el límite es 5 s), así que sus diferencias no se presentan como
  resultado válido. Resultados exploratorios con 2 réplicas frente a 1: +13 % de req/s y −69 % de p95 con 100 usuarios,
  y +36 % de req/s y −25 % de p95 con 200 usuarios.
- **Evidencia válida de la mejora con 2 réplicas: el paso 3** (válido, sin huecos). En la misma corrida, con
  100 usuarios, al entrar la segunda réplica el p50 bajó de 379 a 154 ms y el p95 de 1 050 a 799 ms, sin errores.
- **Qué limitó cada configuración:** con 1 réplica, el único proceso de Uvicorn y su pool de 15 conexiones a
  PostgreSQL; con 2 réplicas, la CPU del equipo (90 % con 200 usuarios).
- **Entrada de una segunda réplica (paso 3):** healthy en 10,1 s y el reparto llega a 50/50 en unos 20 s.
- **Caída de una réplica con 2 réplicas (paso 4):** `/health` por el balanceador respondió 200 todo el tiempo y la
  disponibilidad durante la caída fue de 97,35 %. Los 6 errores fueron POST en curso en la réplica que cayó.
- **Caída de la única réplica (paso 5, `run3`):** MTTR oficial de **9,42 s** (n = 2) y de referencia de 10,94 s
  (n = 3).

## Equipo y entorno

| | |
|---|---|
| Equipo | Intel Core i3-1005G1 (2 núcleos, 4 hilos), 7,79 GB de RAM, Windows 10 Pro |
| Docker | Docker Desktop con WSL2, Docker Engine 28.0.4. VM: 4 CPU, 3,99 GB |
| Imágenes | API `python:3.12-slim` (`platform5e-api:scale`), `pgvector/pgvector:0.8.1-pg17` (`max_connections` 100), `ghcr.io/amacneil/dbmate:2`, `nginx:1.28.0-alpine` |
| Generador de carga | Locust 2.47.0 con Python 3.12.16, en el mismo equipo que Docker |
| Código medido | `ccc8c53` más los cambios de esta fase, todavía sin commit (Dockerfile, compose, nginx y scripts de `backend/performance/`) |
| Variables | `LLM_PROVIDER=rules`, `EMBEDDINGS_ENABLED=false`, `MEDIA_GENERATION_ENABLED=false`, `TOPIC_SEARCH_ENABLED=false`, `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0` |
| Disco | Python, Locust y las salidas corrieron desde C:. Las salidas se copiaron a esta carpeta al final, con verificación SHA-256 (`sha256sums.txt` en cada paso) |

Durante las corridas había 3 contenedores ajenos a la pila encendidos y en reposo (`backend-db-1`,
`chamilo-chamilo-1` y `chamilo-db-1`: 0 % de CPU y unos 220 MB de memoria de la VM entre los tres).

## Configuración

| Archivo | Qué hace |
|---|---|
| [`backend/Dockerfile`](../../../../backend/Dockerfile) | Imagen de la API (`python:3.12-slim`, usuario sin privilegios, 1 proceso de Uvicorn). El `HEALTHCHECK` usa Python (`urllib`, 2 s de tiempo límite) porque la imagen no trae `curl`: `Interval` 5 s, `Timeout` 3 s, `StartPeriod` 20 s, `Retries` 3. |
| [`backend/docker-compose.scale.yml`](../../../../backend/docker-compose.scale.yml) | Proyecto `platform5e-scale`. Servicios: `db` (pgvector), `migrate` (dbmate aplica las migraciones una sola vez), `api` (escalable, `restart: unless-stopped`) y `lb` (nginx en el puerto 8080). |
| [`backend/docker/nginx/nginx.conf`](../../../../backend/docker/nginx/nginx.conf) | Balanceo round robin. Vuelve a resolver `api` cada 2 s, agrega `X-Upstream`, reintenta en la otra réplica (`proxy_next_upstream error timeout http_502 http_503`, 2 intentos) y cierra las conexiones inactivas a los 4 s (`keepalive_timeout 4s`). |
| [`backend/performance/run_scaling_steps.py`](../../../../backend/performance/run_scaling_steps.py) | Paso 2: corre los escalones de carga, muestrea recursos y calcula las métricas. |
| [`backend/performance/run_scaling_events.py`](../../../../backend/performance/run_scaling_events.py) | Pasos 3 a 5: `scale-up`, `crash`, `availability` (`run3`), `compare-chart`, `replot` y `probe-check`. |
| [`backend/performance/monitor_availability.py`](../../../../backend/performance/monitor_availability.py) | Monitor de `/health`: un sondeo cada 1 s a intervalo fijo, sin esperar la respuesta anterior. Calcula caídas, MTTR y MTBF. |
| [`backend/performance/locust/request_recorder.py`](../../../../backend/performance/locust/request_recorder.py) | Se carga junto al `locustfile.py` sin cambiarlo. Registra cada petición y marca la ventana estable. |

Comandos (PowerShell, desde `backend/`, con la pila local):

```powershell
docker compose -f docker-compose.scale.yml build
$env:PYTHONUTF8 = "1"
$out = "..\docs\evidence\estres-y-disponibilidad"
.venv\Scripts\python performance\run_scaling_steps.py --replicas 1 2 --users 25 50 100 200 --out-dir "$out\escalamiento-docker\paso2"
.venv\Scripts\python performance\run_scaling_events.py scale-up --users 100 --before 120 --after 180 --out-dir "$out\escalamiento-docker\paso3"
.venv\Scripts\python performance\run_scaling_events.py crash --users 100 --warmup 60 --after 180 --target api-1 --out-dir "$out\escalamiento-docker\paso4"
.venv\Scripts\python performance\run_scaling_events.py availability --users 35 --duration 960 --injections-at 180 420 660 --target api-1 --out-dir "$out\QA-18\run3"
.venv\Scripts\python performance\run_scaling_events.py compare-chart --results "$out\escalamiento-docker\paso2\results.json" --out "$out\escalamiento-docker\paso2\comparacion.png"
docker compose -f docker-compose.scale.yml down -v
```

Las corridas reales se hicieron desde una copia del backend en C: con su propio entorno virtual, por el motivo que se
explica en «Cambios después del intento 1 del paso 2».

## Cómo se simula la caída de una réplica

Se usa **`kill -9` al proceso de la réplica desde la VM de Docker**:

```powershell
$hostPid = docker inspect -f "{{.State.Pid}}" platform5e-scale-api-1   # se lee justo antes de cada caída
docker run --rm --pid=host nginx:1.28.0-alpine kill -9 $hostPid
```

El PID cambia en cada reinicio. Por eso se lee justo antes de cada caída y nunca se reutiliza uno anterior. La hora de
cada caída se registra automáticamente en el archivo que lee `monitor_availability.py --injections`. Las caídas van
separadas **al menos 3 min**: si un contenedor cae varias veces seguidas, Docker alarga la espera entre reinicios, y eso
inflaría el MTTR.

### Por qué se descartaron `kill 1` y `docker kill`

En el paso 1 se compararon tres métodos sobre `api-1`, con `restart: unless-stopped`. El detalle está en
[`paso1/resultados-paso1.md`](paso1/resultados-paso1.md), y las trazas en `paso1/caida-*.txt`.

| Método | ¿Sube `RestartCount`? | Código de salida | Salida → arranque | Hasta `healthy` | ¿Reinicio automático? |
|---|---|---|---|---|---|
| `docker compose exec api sh -c "kill 1"` | Sí | 0 | 0,10 s | 8,9 s desde el comando | Sí |
| `docker kill --signal=SIGKILL <contenedor>` | No | 137 | — | — | **No** |
| `kill -9` al PID del proceso desde la VM | Sí | 137 | 0,72 s | 12,2 s desde la muerte del proceso | Sí |

- **`kill 1`, descartado.** Envía SIGTERM al PID 1, y Uvicorn se apaga de forma ordenada («Shutting down … Finished
  server process») con código 0. Docker lo reinicia, pero eso es un apagado limpio, no una falla.
- **`docker kill`, descartado.** Pasa por la API de Docker, que lo registra como una parada manual. La política
  `unless-stopped` no reinicia el contenedor: quedó `exited` durante los 120 s de espera.
- **`kill -9` al proceso, elegido.** Mata Uvicorn sin apagado (código 137) y corta las conexiones a mitad, como un fallo
  del proceso o el OOM killer. Docker lo detecta como una caída y lo reinicia solo.

**La muerte que ve el tráfico llega antes que la de Docker.** El `FinishedAt` y el evento `die` de Docker llegan entre
1 y 4 s después del primer fallo de la carga. Los pasos 4 y 5 toman como hora de la muerte el primer fallo de la carga
(o el primer sondeo de `/health` sin 200) y muestran también la hora de Docker.

## Cambios después del intento 1 del paso 2

El primer intento del paso 2 se descartó para la comparación. Está en [`paso2/intento-1/`](paso2/intento-1/), con su
diagnóstico en [`paso2/intento-1/diagnostico.md`](paso2/intento-1/diagnostico.md). Durante ese intento:

- El disco E:, un disco USB, tuvo un error de NTFS y se desconectó.
- El host se trababa: hubo huecos de hasta 8,6 s en el muestreo.
- Con 2 réplicas se usó 2,5 veces más CPU para atender menos peticiones.

No se encontró una causa en la aplicación, la base de datos ni nginx. El intento 2 repite las dos configuraciones
completas en una misma sesión, con estos cambios, que valen igual para 1 y 2 réplicas:

1. **Nada corre desde E: durante la carga.**
   - Se copia el backend a C:, se crea ahí un entorno virtual temporal (`pip install -e ".[perf]"` y matplotlib), y
     Docker construye y monta los archivos desde esa copia.
   - Las salidas se escriben en C:. Al final se copian a esta carpeta y se verifican con SHA-256 (`sha256sums.txt`).
2. **Más datos en el muestreo:**
   - la CPU del host;
   - la CPU y la memoria del proceso de Locust;
   - las conexiones de PostgreSQL por réplica (`connections.csv`).
3. **UTF-8 en Locust:** corre con `PYTHONUTF8=1`. En el intento 1, sus CSV se escribían en cp1252 y fallaban con la
   «→» de «[pedido completo] creado→final».
4. **Orden alternado:** para cada carga, primero 1 réplica y luego 2. Así una traba pasajera del host no cae solo
   sobre una configuración. Cada configuración tiene su propio punto de quiebre.
5. **`keepalive_timeout 4s` en el `upstream` de nginx.**
   - Uvicorn cierra las conexiones inactivas a los 5 s.
   - nginx las guardaba hasta 60 s, porque no tenía este valor, y a veces reutilizaba una conexión ya cerrada. En el
     intento 1 eso causó 4 «Connection reset by peer» en 8 388 peticiones: 3 GET se reintentaron con éxito y 1 POST
     devolvió 502.
   - Con 4 s, nginx cierra antes que Uvicorn. El cambio se aplicó antes de los escalones del intento 2.

## Paso 1: verificación de la pila

Completo. La pila arranca con 1 y con 2 réplicas, nginx reparte por `X-Upstream`, y se eligió `kill -9` al proceso para
simular la caída. Ver [`paso1/resultados-paso1.md`](paso1/resultados-paso1.md).

## Paso 2: escalones de 25, 50, 100 y 200 usuarios con 1 y con 2 réplicas

Intento 2, del 2026-12-09. Cada escalón tiene 180 s de carga estable, medidos desde que todos los usuarios terminaron
su preparación. Spawn rate de 2 usuarios/s. El criterio de conformidad es p95 ≤ 5 s y errores ≤ 5 %. Detalle por
escalón en [`paso2/resultados-paso2.md`](paso2/resultados-paso2.md).

| Réplicas | Usuarios | Válido | req/s | p95 (ms) | Errores | Cumple | CPU api-1 | CPU api-2 | CPU PostgreSQL | CPU Locust | CPU host | Host mín. disp. (MB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 25 | **No** (huecos de 5,8 s) | 15,7 | 264 | 0 % | Sí | 36 % | — | 9 % | 2 % | 44 % | 450 |
| 1 | 50 | Sí | 30,9 | 348 | 0 % | Sí | 75 % | — | 19 % | 6 % | 55 % | 1 474 |
| 1 | 100 | **No** (huecos de 5,7 s) | 51,5 | 2 379 | 0 % | Sí | 132 % | — | 32 % | 16 % | 76 % | 1 270 |
| 1 | 200 | **No** (hueco de 5,5 s) | 62,3 | 3 277 | 0 % | Sí | 132 % | — | 23 % | 15 % | 73 % | 1 047 |
| 2 | 25 | Sí | 16,0 | 108 | 0 % | Sí | 20 % | 22 % | 9 % | 2 % | 42 % | 1 050 |
| 2 | 50 | Sí | 31,5 | 357 | 0 % | Sí | 43 % | 42 % | 20 % | 7 % | 57 % | 1 484 |
| 2 | 100 | Sí | 58,0 | 728 | 0 % | Sí | 100 % | 95 % | 54 % | 13 % | 86 % | 1 283 |
| 2 | 200 | Sí | 84,8 | 2 451 | 0 % | Sí | 105 % | 104 % | 50 % | 20 % | 90 % | 1 046 |

La CPU de los contenedores y de Locust va en % de un núcleo, como `docker stats`; la del host, en % del total de los
4 hilos. Las medias son de la ventana estable. Línea base del host en reposo, con la pila detenida: CPU media 17 % y
memoria disponible media de 765 MB (mínima 543 MB).

| Réplicas | Usuarios | p50 (ms) | p99 (ms) | Pedido completo p95 (ms) | Conexiones PostgreSQL máx. | Reparto por réplica |
|---|---|---|---|---|---|---|
| 1 | 25 | 20 | 1 592 | 2 418 | 14 | 3 071 |
| 1 | 50 | 40 | 1 745 | 2 338 | 15 | 6 215 |
| 1 | 100 | 441 | 3 091 | 37 047 | 15 | 11 139 |
| 1 | 200 | 1 968 | 5 470 | 117 489 | 15 | 16 028 |
| 2 | 25 | 16 | 376 | 1 198 | 10 | 1 566 / 1 565 |
| 2 | 50 | 27 | 1 699 | 1 445 | 24 | 3 172 / 3 172 |
| 2 | 100 | 155 | 1 143 | 3 870 | 29 | 6 232 / 6 233 |
| 2 | 200 | 1 130 | 3 253 | 107 149 | 30 | 10 514 / 10 514 |

![p95 y req/s por carga, 1 frente a 2 réplicas](paso2/comparacion.png)

[`paso2/comparacion.png`](paso2/comparacion.png): p95 (izquierda) y req/s (derecha) por número de usuarios. Los
escalones inválidos por huecos de muestreo llevan marcador hueco, tramo discontinuo y la etiqueta «inválido»: son solo
exploratorios. La gráfica se volvió a dibujar el 2026-12-11 con `compare-chart` a partir del mismo `results.json`
(antes solo el marcador hueco los distinguía); los datos no cambiaron.

### Comparación válida y comparación exploratoria

| Usuarios | 1 réplica | 2 réplicas | Tipo de comparación | Diferencia con 2 réplicas |
|---|---|---|---|---|
| 25 | Inválido (huecos de 5,8 s) | Válido | **Exploratoria** | 16,0 frente a 15,7 req/s; p95 de 108 frente a 264 ms |
| 50 | Válido | Válido | **Válida** | Sin diferencia apreciable: 31,5 frente a 30,9 req/s; p95 de 357 frente a 348 ms |
| 100 | Inválido (huecos de 5,7 s) | Válido | **Exploratoria** | +13 % de req/s (58,0 frente a 51,5) y −69 % de p95 (728 frente a 2 379 ms) |
| 200 | Inválido (hueco de 5,5 s) | Válido | **Exploratoria** | +36 % de req/s (84,8 frente a 62,3) y −25 % de p95 (2 451 frente a 3 277 ms) |

- **Comparación válida:** solo la de 50 usuarios, donde no hay diferencia entre 1 y 2 réplicas.
- **Resultados exploratorios:** los de 25, 100 y 200 usuarios. Se muestran porque apuntan en la misma dirección que el
  paso 3, pero no son resultados válidos: el escalón de 1 réplica tuvo huecos de muestreo de más de 5 s y no se
  repitió.
- **Evidencia válida de la mejora con 2 réplicas:** el [paso 3](#paso-3-entrada-de-la-segunda-réplica-con-100-usuarios),
  donde en una misma corrida válida con 100 usuarios la entrada de la segunda réplica bajó el p50 de 379 a 154 ms y el
  p95 de 1 050 a 799 ms.

### Qué limitó cada configuración

Las observaciones de 1 réplica con 100 y 200 usuarios salen de escalones inválidos: son exploratorias.

- **1 réplica: el proceso de Uvicorn y su pool de conexiones.**
  - La API corre en 1 solo proceso de Uvicorn. Su CPU se estancó en 132 % de un núcleo con 100 y con 200 usuarios.
  - El pool de SQLAlchemy (5 + 10 = 15 conexiones) quedó lleno desde 50 usuarios: 15 conexiones en todos esos
    escalones.
  - Al duplicar los usuarios de 100 a 200, las peticiones atendidas solo subieron de 51,5 a 62,3 req/s, y el p50 pasó
    de 441 a 1 968 ms: las peticiones esperaban turno.
  - El equipo todavía tenía margen: CPU del host entre 73 y 76 %.
- **2 réplicas: la CPU del equipo.**
  - Con 200 usuarios, la CPU del host llegó al 90 % de media. Cada réplica usó unos 105 % de un núcleo, PostgreSQL
    50 % y Locust 20 %, todo en el mismo equipo de 4 hilos.
  - Cada réplica usó a lo sumo 15 conexiones (30 en total, de las 100 de PostgreSQL).
  - No se alcanzó el punto de quiebre: el p95 de 2 451 ms sigue bajo los 5 s y no hubo errores. Con más usuarios, el
    límite sería el equipo y no la aplicación, y Locust competiría todavía más por la misma CPU.

### Carga máxima

- **Carga máxima medida: 200 usuarios con 2 réplicas, sin punto de quiebre; carga máxima conforme válida con
  1 réplica: 50 usuarios.**
- Los escalones de 1 réplica con 25, 100 y 200 usuarios cumplen el criterio de p95 y de errores, pero son inválidos
  por huecos de muestreo de 5,5 a 5,8 s. No se repitieron: cerca de cada hueco el p95 fue más alto que el del escalón
  completo, así que el equipo sí se trabó un momento, y el criterio de validez no se cambió después de ver los datos.
- `run3` usa el 70 % de 50 usuarios: **35 usuarios con 1 réplica**.
- **Limitación de los pedidos de generación:** el pedido de punta a punta («[pedido completo] creado→final») no entra
  en el criterio de p95, pero con 200 usuarios su p95 llega a 107 s con 2 réplicas y a 117 s con 1. El límite de espera
  de Locust es 120 s: con más carga, esos pedidos empezarían a contarse como fallidos aunque la API siga respondiendo.

## Paso 3: entrada de la segunda réplica con 100 usuarios

Válido, sin huecos de muestreo. Detalle en [`paso3/resultados-paso3.md`](paso3/resultados-paso3.md). Es la
**evidencia válida de la mejora con 2 réplicas**: compara 1 y 2 réplicas dentro de la misma corrida y con la misma
carga.

- **Orden de escalado** (`up -d --scale api=2 --no-recreate`): 19:37:41.215.
- **Segunda réplica healthy:** 19:37:51.299, **10,08 s** después de la orden.
- **Primera respuesta de la segunda réplica** (registro de nginx, resolución de 1 s): 19:37:52, 10,8 s después.
- **Reparto:** en unos 20 s llegó a 50/50.

| Tramo | Duración (s) | Peticiones | req/s | p50 (ms) | p95 (ms) | Errores |
|---|---|---|---|---|---|---|
| Antes (1 réplica) | 120,0 | 7 086 | 59,05 | 379 | 1 050 | 0 |
| Transición (orden → healthy) | 10,1 | 477 | 47,3 | 753 | 1 390 | 0 |
| Después (2 réplicas) | 169,9 | 10 077 | 59,3 | 154 | 799 | 0 |

CPU media del host: 80 %; Locust: 12,7 %. El número de peticiones por segundo casi no cambia porque los usuarios de
Locust esperan entre peticiones: lo que mejora es la latencia (p50 de 379 a 154 ms).

![Entrada de la segunda réplica](paso3/escalado-timeline.png)

## Paso 4: caída de una réplica con 2 réplicas y 100 usuarios

Intento 2, válido, sin huecos de muestreo, con el monitor de `/health` por el balanceador. Detalle en
[`paso4/resultados-paso4.md`](paso4/resultados-paso4.md).

- **Réplica tirada:** `api-1`, con `kill -9` al PID 48474 a las 20:51:47.298.
- **Muerte que ve el tráfico** (primer fallo de la carga): 20:51:49.190, 1,01 s antes del `FinishedAt` de Docker
  (20:51:50.200).
- **Reinicio automático:** `RestartCount` 0 → 1. Rearranque 0,38 s después de la muerte que registra Docker.
- **Healthy:** 20:51:57.985. De la muerte que ve el tráfico a healthy: **8,8 s**. Según Docker: 7,78 s.
- **`/health` por el balanceador: respondió 200 todo el tiempo.** Durante la caída hubo 8 sondeos, con latencia máxima
  de 1 351 ms. En toda la ventana estable hubo 240 sondeos, sin ningún error, con latencia máxima de 1 797 ms y un
  intervalo máximo entre envíos de 1,07 s.
- **Disponibilidad durante la caída** (X = respuestas correctas ÷ peticiones de la carga, de la muerte a healthy):
  220 ÷ 226 = **97,35 %**.
- **Los 6 errores son 502 de POST en curso en `api-1`** al morir, todos a las 20:51:49.2: 4 creaciones de pedido de
  generación, 1 plan y 1 aprobación de plan. nginx no reintenta POST, para no duplicar escrituras. Los GET afectados sí
  se reintentaron en `api-2`: 15 reintentos, y `api-2` respondió bien las 302 peticiones que atendió durante la caída.
  En el registro de nginx quedaron 21 errores («Connection reset by peer» y «upstream prematurely closed
  connection»).

| Tramo | Duración (s) | Peticiones | req/s | p95 (ms) | Errores | 502 |
|---|---|---|---|---|---|---|
| Antes de la caída | 62,0 | 3 303 | 53,3 | 1 133 | 0 | 0 |
| Caída (muerte → healthy) | 8,8 | 226 | 25,7 | 2 907 | 6 (2,65 %) | 6 |
| Después de healthy | 169,2 | 9 539 | 56,37 | 1 005 | 0 | 0 |

**Corrección del tramo «antes de la caída».** En `paso4/resultados-paso4.md` y `paso4/metrics.json`, ese tramo dice
3 304 peticiones, 1 error (502) y p95 de 1 139 ms. Era un error de borde del script: el tramo «antes» y el tramo
«caída» incluían los dos el instante de la muerte, así que el primer 502, que cae justo en ese instante, se contaba
dos veces. La tabla de arriba usa el valor recalculado con los mismos datos (`requests.csv.gz`). El script ya excluye
ese instante del tramo «antes», con una prueba unitaria, y los archivos de la corrida no se modificaron porque ya
estaban verificados con SHA-256.

![Caída de api-1 con 2 réplicas](paso4/caida-timeline.png)

Las gráficas de los pasos 3 y 4 se volvieron a dibujar con los datos guardados (`run_scaling_events.py replot`) para
que las etiquetas de los eventos y la leyenda no se pisen. Los datos y la posición de los eventos son los mismos.

**Intento 1 del paso 4** ([`paso4/intento-1/`](paso4/intento-1/)), corrido sin el monitor de `/health`: muerte →
healthy de 15,64 s según Docker, 12 errores 502 (todos POST en curso al morir, que ese script contó en el tramo
«antes» porque usaba la hora de Docker) y un p95 de 5 562 ms durante la caída, por encima del límite de 5 s en un pico
breve. Se repitió para medir `/health` por el balanceador, que no se había medido.

## Paso 5: disponibilidad, MTTR y MTBF (`run3`)

1 réplica, 35 usuarios, 16 min de carga estable y 3 `kill -9` separados unos 4 min. Resultados completos en la
sección 10 de [`../QA-18/summary.md`](../QA-18/summary.md), y archivos en [`../QA-18/run3/`](../QA-18/run3/).

| | Caída 1 | Caída 2 | Caída 3 |
|---|---|---|---|
| Caída por `/health` (primer no-200 → primer 200) | 11,76 s | 5,84 s | 8,00 s |
| Caída con el criterio del monitor | 13,97 s | 9,85 s | 8,99 s |
| ¿Vale para el MTTR? | No (intervalo de 2,24 s entre sondeos) | Sí | Sí |

- **MTTR oficial: 9,42 s** (n = 2, solo caídas válidas). Es una muestra pequeña.
- **MTTR de referencia: 10,94 s** (n = 3).
- **Disponibilidad con fallas inyectadas cada 4 min: 96,97 %.** No es la disponibilidad real del sistema.
- **MTBF:** 0 fallas espontáneas en 18,07 min de observación (MTBF > 18,07 min).

## Instrumentos de medición y reglas de validez

Hay dos instrumentos, con reglas distintas:

| Instrumento | Qué mide | Regla | Dónde se aplica |
|---|---|---|---|
| Monitor de `/health` (`monitor_availability.py`) | Las caídas y su duración: de él sale el MTTR | Si durante una caída pasan **más de 2 s entre dos envíos de sondeo**, esa caída no vale para el MTTR | Pasos 4 y 5 |
| Muestreo de recursos (`ResourceSampler`: CPU y memoria del host, `docker stats`, memoria de la VM, conexiones de PostgreSQL, Locust) | Si el equipo estaba saturado o sin vigilancia | En el paso 2, un hueco de más de 5 s invalida el escalón. En los pasos 3 a 5, los huecos que coinciden con una caída inyectada (±2 s) se esperan; los demás se informan | Pasos 2 a 5 |

- **Paso 2: regla estricta.** Allí se comparaba el rendimiento de dos configuraciones, y un hueco de muestreo indica
  que el equipo se trabó y pudo afectar el p95 o las req/s de ese escalón. Por eso un hueco de más de 5 s invalida el
  escalón, y esa regla sigue vigente.
- **Paso 5 (`run3`, intento 2): limitación del muestreo de recursos.** Tuvo 5 huecos de `docker stats` de 5,2 a 6,0 s
  fuera de las caídas, entre 20:35:47 y 20:38:22. No afectan el MTTR, que sale del monitor de `/health`. Causa
  probable:
  - bajo carga, cada vuelta del muestreador dura entre 4 y 4,7 s (`docker stats`, la memoria de la VM y la consulta a
    PostgreSQL), así que cualquier segundo extra supera los 5 s;
  - el muestreador de procesos del host, nuevo en ese intento, corre en el mismo proceso de Python; 3 de los 5 huecos
    empiezan justo cuando toma su muestra (unos 0,7 s de CPU).

  No hubo saturación del equipo: la CPU media del host no pasó del 67 % por minuto y la memoria disponible no bajó de
  456 MB.
- **Paso 5 (`run3`, intento 1).** Se descartó para el MTTR: el monitor de entonces esperaba cada respuesta antes de
  enviar el siguiente sondeo, y los `/health` lentos abrieron intervalos de hasta 6,76 s. Ver
  [`../QA-18/run3/intento-1/diagnostico.md`](../QA-18/run3/intento-1/diagnostico.md).

## Limitaciones

- **POST en la réplica que cae.** nginx reintenta en la otra réplica solo los métodos idempotentes. Un POST en curso en
  la réplica que cae devuelve 502. No se activó `non_idempotent`, para no duplicar escrituras.
- **Pedidos de generación interrumpidos.** El trabajo de generación corre dentro del proceso de la API. Si el proceso
  muere, los pedidos en curso o en cola se marcan `interrupted` al reiniciar y el docente tiene que volver a pedirlos.
  En el intento 1 de `run3`, un kill interrumpió 21 pedidos.
- **Limitadores por réplica.** Los limitadores en memoria (inicio de sesión e IP) son por réplica: con 2 réplicas,
  cada una lleva su propia cuenta. Las corridas usan `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0`.
- **Un solo equipo.** Locust corre en el mismo equipo que Docker y compite por CPU y memoria con la pila (13 a 20 % de
  un núcleo con 100 a 200 usuarios). Con 2 réplicas, el techo medido es el del equipo, no el de la aplicación.
- **Resolución de nginx.** El registro de nginx tiene resolución de 1 s (`$time_iso8601`). Por eso «quién atendió
  durante la caída» usa una ventana de ±1 s.
- **Muestra pequeña del MTTR.** El MTTR oficial sale de 2 caídas válidas.
- **Muestreo de recursos.** Bajo carga, el muestreador nunca cumple su ciclo de 2 s (cada vuelta dura entre 4 y 4,7 s).
- **Mejora pendiente: separar el muestreador de procesos en su propio proceso**, para que no compita con el muestreo
  de recursos. No se implementó en esta fase.
- **No es producción.** Todo se midió en un equipo portátil con Docker Desktop. Las cifras no se trasladan a Render,
  Neon ni Vercel.

## Anonimización (10/12/2026)

En los registros crudos de `paso2/intento-1/` (`locust-output.txt`), `paso3/` y `paso4/` (`docker-events.jsonl`) se reemplazó la ruta local de la carpeta temporal donde corrieron las pruebas por `<carpeta-temporal>` y el nombre de usuario de Windows por `<usuario>`, para no publicar datos personales del equipo. Los datos medidos no cambian, y los `sha256sums.txt` se actualizaron para los archivos modificados. La misma limpieza se aplicó a `run3` (sección 10.8 de [`../QA-18/summary.md`](../QA-18/summary.md)).

## Archivos

| Carpeta | Contenido |
|---|---|
| [`paso1/`](paso1/) | Verificación de la pila y comparación de métodos de caída |
| [`paso2/`](paso2/) | Intento 2: `resultados-paso2.md`, `results.json`, `comparacion.png`, línea base y una carpeta por escalón (`r1-u025` … `r2-u200`) con `requests.csv.gz`, `nginx.log.gz`, `resources.csv` y `connections.csv` |
| [`paso2/intento-1/`](paso2/intento-1/) | Intento 1 descartado, con `diagnostico.md` |
| [`paso3/`](paso3/) | `resultados-paso3.md`, `metrics.json`, `escalado-timeline.png`, `docker-events.txt` y los registros de la corrida |
| [`paso4/`](paso4/) | Intento 2: `resultados-paso4.md`, `metrics.json`, `caida-timeline.png`, `health-health-raw.csv` (sondeos a `/health` con hora de envío y de respuesta), `nginx-errors.txt` y `docker-events.txt` |
| [`paso4/intento-1/`](paso4/intento-1/) | Intento 1, sin monitor de `/health` |

Cada carpeta tiene su `sha256sums.txt`, con el que se verificó la copia desde C:.
