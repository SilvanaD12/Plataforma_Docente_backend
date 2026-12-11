# Evidencia de Prueba de Estrés Incremental — QA-18 (JMeter)

- **Tarea:** QA-18 (`specs/005-atributos-calidad/tasks.md`)
- **Tipo:** Backend / Desempeño y Fiabilidad
- **Atributos ISO/IEC 25010:** Eficiencia de desempeño / Fiabilidad
- **Medidas ISO/IEC 25023:** `PCa-1-G` (Capacidad de procesamiento de transacciones) y `RRe-1-G` (Tiempo medio de recuperación)
- **Fecha de ejecución:** 18 de noviembre de 2026 (08:26:09 a 08:33:06 GMT-05:00)
- **Objetivo:** Ejecutar prueba de estrés incremental en 5 escalones (50, 100, 200, 400 y 800 hilos concurrentes) sobre la pila local para identificar el primer punto de quiebre (`p95 > 5 s` o tasa de errores `> 5 %`) y medir el tiempo de recuperación de la API.

---

## 1. Entorno de Ejecución

Todas las mediciones se realizaron en entorno estrictamente local sin consumo de cuotas externas ni dominios públicos:

| Parámetro | Valor / Especificación |
| :--- | :--- |
| **Sistema Operativo** | Microsoft Windows 10 Pro (Build 19045, 64-bit) |
| **CPU** | Intel(R) Core(TM) i3-1005G1 CPU @ 1.20GHz (2 núcleos físicos, 4 procesadores lógicos) |
| **Memoria RAM** | 7.79 GB física total |
| **Versión de Python** | Python 3.12.16 (entorno virtual `.venv`) |
| **Base de Datos** | PostgreSQL 17.8 con extensión `pgvector 0.8.1` (contenedor Docker `backend-db-1`) |
| **Herramienta de Carga** | Apache JMeter 5.6.3 (Java SE Runtime Environment 25.0.1 LTS) |
| **Proveedor LLM** | `LLM_PROVIDER=rules` (generador determinista por reglas locales) |
| **Servidor API** | Uvicorn (`platform5e.main:app`) en `http://localhost:8000` (1 worker) |

---

## 2. Comando Exacto de Ejecución

Desde la carpeta `backend/`:

```powershell
# 1. Generación y sincronización de 800 docentes de prueba con unidades y material procesado
.\.venv\Scripts\python.exe performance\jmeter\prepare_users.py --users 800 --workers 16

# 2. Ejecución no interactiva de Apache JMeter con generación de reporte HTML
& "$env:USERPROFILE\tools\apache-jmeter-5.6.3\bin\jmeter.bat" -n `
  -t performance\jmeter\stress.jmx `
  -Jhost=localhost -Jport=8000 `
  -l performance\jmeter\results\run1.jtl `
  -e -o performance\jmeter\results\run1-report

# 3. Sondeo inmediato de recuperación de /health durante 60 s (1 sondeo/s)
python performance\jmeter\measure_recovery.py --url http://127.0.0.1:8000/health --duration 60 --out ..\docs\evidence\QA-18\run1-recovery.txt

# 4. Cálculo de métricas por escalón a partir de run1.jtl
python performance\jmeter\summarize_jtl.py --jtl performance\jmeter\results\run1.jtl --out ..\docs\evidence\QA-18
```

---

## 3. Resultados por Escalón de Carga (Corrida 1 — Base)

Tabla consolidada generada automáticamente por `summarize_jtl.py` a partir de `run1.jtl` (`docs/evidence/estres-y-disponibilidad/QA-18/run1-tiers.csv`):

| Escalón (Tier) | Hilos concurrentes | Peticiones totales | Duración (s) | Throughput (RPS) | Latencia Media (ms) | Latencia P50 (ms) | Latencia P95 (ms) | Latencia Máx (ms) | Errores 5xx/Timeout (%) | 429 Esperados (%) | Estado SLA |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Tier 1** | 50 | 2 501 | 115.5 s | 21.66 req/s | 129.5 ms | 77 ms | 436 ms | 962 ms | 0.00 % (0) | 2.44 % (61) | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 2** | 100 | 4 627 | 117.3 s | 39.43 req/s | 292.8 ms | 203 ms | 875 ms | 1 646 ms | 0.11 % (5) | 5.01 % (232) | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 3** | 200 | 5 875 | 117.2 s | 50.12 req/s | 1 604.6 ms | 1 451 ms | 3 236 ms | 7 568 ms | 0.07 % (4) | 3.86 % (227) | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 4** | 400 | 1 126 | 30.6 s | 36.78 req/s | 5 940.7 ms | 5 470 ms | **12 525 ms** | 14 268 ms | 0.00 % (0) | 0.80 % (9) | **Punto de quiebre alcanzado** (`p95 > 5 s`) |
| **Tier 5** | 800 | — | — | — | — | — | — | — | — | — | No ejecutado (parada automática) |

> **Nota sobre respuestas 429:** Las respuestas HTTP 429 corresponden al código de negocio `TOO_MANY_ACTIVE_REQUESTS` (máximo 2 solicitudes de generación simultáneas por docente), contempladas como comportamiento esperado en la especificación y validadas positivamente mediante la aserción de JMeter.

---

## 4. Desglose Global por Endpoint (Corrida 1)

Datos consolidados extraídos de `docs/evidence/estres-y-disponibilidad/QA-18/run1-statistics.json`:

| Endpoint | Muestras | Throughput (req/s) | Media (ms) | Mediana (ms) | P95 (ms) | Máximo (ms) | Errores (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `POST /api/v1/sessions` | 748 | 1.87 | 3 876.4 ms | 2 554.0 ms | 11 970.3 ms | 13 705.0 ms | 0.00 % |
| `GET /api/v1/courses` | 3 780 | 9.48 | 1 322.7 ms | 561.0 ms | 4 207.4 ms | 14 268.0 ms | 0.03 % |
| `GET /api/v1/documents/search` | 2 559 | 6.41 | 1 402.9 ms | 649.0 ms | 4 320.0 ms | 14 060.0 ms | 0.16 % |
| `POST /api/v1/generation-requests` | 1 223 | 3.07 | 1 463.2 ms | 863.0 ms | 4 328.4 ms | 11 370.0 ms | 0.00 % |
| `GET /api/v1/generation-requests/{id}` | 676 | 1.70 | 1 200.6 ms | 512.5 ms | 3 274.8 ms | 12 989.0 ms | 0.00 % |
| `GET /health` | 5 143 | 12.93 | 720.3 ms | 304.0 ms | 2 106.6 ms | 10 284.0 ms | 0.08 % |
| **Total Global** | **14 129** | **35.22** | **1 259.5 ms** | **541.0 ms** | **5 160.0 ms** | **14 268.0 ms** | **0.06 %** |

---

## 5. Análisis del Punto de Quiebre, Recursos y Diferencia con Corrida Previa

1. **Identificación del Punto de Quiebre:**
   - En **Tier 1 (50 hilos)**, **Tier 2 (100 hilos)** y **Tier 3 (200 hilos)**, la API cumplió plenamente el SLA acordado (`p95 ≤ 5 s` y tasa de fallos `≤ 5 %`). En Tier 3 la latencia `p95` se mantuvo en **3 236 ms** con solo 0.07 % de errores de conexión.
   - El punto de quiebre real se alcanzó en **Tier 4 (400 hilos)** tras 30.6 segundos y 1 126 muestras evaluadas (cumpliendo con la ventana mínima configurada de `${__P(min_tier_seconds,30)}` y `${__P(min_tier_samples,300)}`). En este escalón, la latencia `p95` escaló a **12 525 ms** (superando el límite de 5 s), activando la parada automática del plan de prueba.
   - El escalón final (Tier 5 con 800 hilos) no se ejecutó para proteger la estabilidad de la pila local.

2. **Causa Probable y Análisis de Errores Observados:**
   - En `docs/evidence/estres-y-disponibilidad/QA-18/run1-server-errors.txt` se constata que **no se produjeron errores 5xx del servidor** en los registros de Uvicorn. Todas las peticiones atendidas respondieron 200 OK, 202 Accepted o 429 Too Many Requests (control de negocio `TOO_MANY_ACTIVE_REQUESTS`).
   - Los 9 fallos registrados en JMeter (5 en Tier 2 y 4 en Tier 3, tasa global de 0.06 %) corresponden a excepciones a nivel de socket de red del cliente (`NoHttpResponseException` y `SocketException: Connection reset`). La causa probable observada es la saturación transitoria del backlog de sockets TCP del sistema operativo Windows durante la rampa de conexiones concurrentes hacia el puerto 8000.

3. **Uso de Recursos en Contenedores Docker:**
   - Durante la ejecución máxima (Tier 3 y Tier 4), el contenedor `backend-db-1` registró un pico de CPU de **204.75 %** (a las `08:30:28`) aprovechando múltiples núcleos lógicos para la persistencia concurrente, y un consumo de memoria máximo de **89.23 MiB** (a las `08:31:02`), operando de manera estable sin desbordes de memoria ni reinicios de contenedor (`docs/evidence/estres-y-disponibilidad/QA-18/run1-docker-stats.txt`).

4. **Explicación de Diferencias con la Corrida Anterior:**
   - **Ventana mínima de observación:** En la corrida anterior, el Breaking Point Monitor evaluaba el corte con solo 40 muestras y sin ventana mínima de tiempo, lo que provocó una parada prematura en Tier 2 a los 9.2 segundos (con apenas 55 muestras). Al incorporar las propiedades `${__P(min_tier_seconds,30)}` y `${__P(min_tier_samples,300)}`, cada escalón dispone del tiempo y volumen de muestras necesarios para estabilizar la rampa antes de evaluar el quiebre.
   - **Sondeo del estado del pedido (`GET /api/v1/generation-requests/{id}`):** Se corrigió la expresión Groovy en el IfController y el reseteo de `request_id`, registrándose 676 muestras válidas con latencia nominal `p95 = 3 274.8 ms` y 0 errores.
   - **Sincronización de datos de prueba:** Al sincronizar previamente los 800 docentes con `prepare_users.py`, se eliminaron los errores 404 de unidades inexistentes.
   - **Desplazamiento del punto de quiebre y capacidad:** El punto de quiebre real se desplazó de Tier 2 a **Tier 4 (400 hilos)**, incrementando la capacidad medida de procesamiento conforme (`PCa-1-G`) de 17.61 req/s a **50.12 req/s** (Tier 3).

---

## 6. Tiempo de Recuperación del Servicio (`RRe-1-G`)

A partir de la finalización de la carga de JMeter, se ejecutó `measure_recovery.py` realizando 60 sondeos consecutivos a `/health` (uno cada segundo) durante un minuto completo. La evidencia íntegra se encuentra en `docs/evidence/estres-y-disponibilidad/QA-18/run1-recovery.txt`:

- **Sondeo 1 (+0.0 s tras fin de ráfaga):** Código `200 OK`, latencia = **227.4 ms** (< 1 000 ms).
- **Sondeos 2 a 60 (+1.0 s a +59.0 s):** El 100 % de los sondeos respondieron `200 OK` con latencias estabilizadas entre **4.8 ms** y **152.2 ms**.

El tiempo de recuperación medido es de **0.00 segundos** (`RRe-1-G = 0.00 s`), superando holgadamente la meta acordada de recuperación en menos de 10 segundos.

---

## 7. Conclusión de Medidas ISO/IEC 25023

| Medida ISO/IEC 25023 | Definición / Fórmula | Valor Medido | Evaluación |
| :--- | :--- | :---: | :--- |
| **PCa-1-G**<br>Capacidad de procesamiento de transacciones | Peticiones por segundo del último escalón que cumple SLA (`p95 ≤ 5 s`, err `≤ 5 %`) | **50.12 req/s** | Último escalón conforme: Tier 3 (200 hilos concurrentes) |
| **RRe-1-G**<br>Tiempo medio de recuperación | Segundos hasta que `/health` responde 200 en `< 1 s` tras cesar la sobrecarga | **0.00 s** | Meta < 10 s cumplida inmediatamente al sondeo 1 (227.4 ms) |

---

## 8. Corrida 2 (con QA-16) y Corrida Control (`run2c`)

Para aislar el efecto del límite de peticiones por IP de QA-16 frente a los cambios acumulados en el código desde la Corrida 1 (18/11/2026), se ejecutaron dos corridas completas sobre el **mismo commit** y con la misma preparación de 800 docentes:

1. **`run2c` (control en el mismo commit sin límite por IP):** `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0` (en `IpRateLimiter.check_and_record`, cualquier valor `<= 0` desactiva el limitador deslizante).
2. **`run2` (con QA-16 activo):** sin definir `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS` ni `EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS` (aplica el valor por defecto: `60` peticiones cada `60 s` por IP cliente en las rutas `POST` costosas).

### 8.1. Fecha, Commit Medido, Entorno y Variables del Servidor

| Parámetro | Detalle |
| :--- | :--- |
| **Fecha y ventanas de ejecución** | 4 de diciembre de 2026 (`run2c`: 19:42:26 a 19:49:26 GMT-05:00, recuperación hasta 19:50:29; `run2`: 19:56:38 a 20:03:36 GMT-05:00, recuperación hasta 20:04:36) |
| **Commit medido** | `2ccafad68d5738b655887a14885b3a61999856d6` (rama `test/qa-18-run2-rate-limit`) |
| **Sistema Operativo** | Microsoft Windows 10 Pro (versión 10.0.19045, compilación 19045, 64-bit) |
| **CPU y Memoria RAM** | Intel(R) Core(TM) i3-1005G1 CPU @ 1.20GHz (2 núcleos físicos, 4 procesadores lógicos), 7.79 GiB (8 361 132 032 bytes) |
| **Python y Herramientas** | Python 3.12.16 (`.venv`), Docker Engine 28.0.4 / Docker Compose v2.34.0-desktop.1, Java 25.0.1 LTS, Apache JMeter 5.6.3 |
| **Base de Datos** | PostgreSQL 17.8 con extensión `pgvector 0.8.1` — PostgreSQL local en Docker (contenedor `backend-db-1`, base aislada `platform5e_qa18` con las 11 migraciones aplicadas vía `dbmate`; puente TCP local en `127.0.0.1:55432` hacia `backend-db-1:5432` por ocupación del puerto `5432` del host por un PostgreSQL 18 nativo del equipo) |
| **Servidor API** | Uvicorn (`platform5e.main:app --app-dir src`, 1 worker en `127.0.0.1:8000`) |

**Variables de entorno del proceso del servidor:**

- **Comunes a preparación, `run2c` y `run2`:** `LLM_PROVIDER=rules`, `EMBEDDINGS_ENABLED=false`, `MEDIA_GENERATION_ENABLED=false`, `TOPIC_SEARCH_ENABLED=false`, sin `LLM_API_KEY` en el entorno, `GENERATION_REQUIRE_PLAN=false`, `GENERATION_IMPLICIT_PLAN=false` y `DATABASE_URL` apuntando a la base aislada `platform5e_qa18` en PostgreSQL local en Docker.
- **Preparación de datos (`prepare_users.py`) y corrida `run2c`:** `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0` (necesario en la preparación porque `POST /api/v1/documents` y `POST /api/v1/documents/{document_id}/process` forman parte de las rutas costosas sujetas a límite por IP, y en `run2c` para mantener el control sin límite).
- **Corrida `run2` (con QA-16):** sin definir `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS`, `EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS` ni `TRUSTED_PROXIES` (aplica el límite por defecto de `60` peticiones cada `60 s` por IP).

**Notas técnicas de medición:**

- **Plan de generación (`GENERATION_REQUIRE_PLAN=false` y `GENERATION_IMPLICIT_PLAN=false`):** Desde T021, `GENERATION_REQUIRE_PLAN=true` es el valor por defecto; con él, el cuerpo `{"mode":"sequence",...}` que envía `stress.jmx` recibe `422 PLAN_REQUIRED`, que la aserción de JMeter (solo acepta `200`, `202` y `429`) contabilizaría como error y produciría un punto de quiebre falso. Estas dos banderas se usan únicamente como interruptor de medición local (nunca en Render) para reproducir la carga de la Corrida 1 sin exigir ni crear planes implícitos.
- **Límite por IP compartida (`127.0.0.1`) y clasificación de 429:** `IpRateLimitMiddleware` aplica el cupo por IP cliente sin `TRUSTED_PROXIES`. Dado que todos los hilos de JMeter se originan en `127.0.0.1`, los `60` envíos por cada `60 s` a `POST /api/v1/generation-requests` actúan como un cupo compartido por los 50–400 hilos concurrentes. Para separar los `429` de QA-16 (`RATE_LIMIT_EXCEEDED`) del límite de negocio de 2 pedidos activos por docente (`TOO_MANY_ACTIVE_REQUESTS`), `stress.jmx` incorpora un `JSR223PostProcessor` (`Classify 429 Response Message`) que registra el código en `responseMessage` y `summarize_jtl.py` los contabiliza por separado.

### 8.2. Comandos Exactos Ejecutados

Desde `backend/` (aplicado primero para `<run> = run2c` y luego para `<run> = run2`, tras reiniciar servidor y base `platform5e_qa18`):

```powershell
# 1. Base aislada limpia en PostgreSQL local en Docker (credenciales tomadas de .env)
docker compose exec -T db dropdb --if-exists -U $pgUser platform5e_qa18
docker compose exec -T db createdb -U $pgUser platform5e_qa18
docker compose --profile tools run --rm -e DATABASE_URL="<PostgreSQL local en Docker: base platform5e_qa18>" dbmate up

# 2. Servidor de preparación (EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0) y alta de 800 docentes
.\.venv\Scripts\python.exe -m uvicorn platform5e.main:app --app-dir src --host 127.0.0.1 --port 8000
.\.venv\Scripts\python.exe performance\jmeter\prepare_users.py --users 800 --workers 16

# 3. Reinicio del servidor con las variables de la corrida (<run> = run2c o run2)
#    run2c: EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0
#    run2:  sin EXPENSIVE_RATE_LIMIT_MAX_REQUESTS (límite por defecto 60/60s)
.\.venv\Scripts\python.exe -m uvicorn platform5e.main:app --app-dir src --host 127.0.0.1 --port 8000

# 4. Monitoreo de PostgreSQL local en Docker cada 2 s en segundo plano
docker stats --no-stream backend-db-1   # bucle cada 2 s hacia ..\docs\evidence\QA-18\<run>-docker-stats.txt

# 5. Corrida de JMeter y sondeo inmediato de recuperación (60 s)
& "$env:USERPROFILE\tools\apache-jmeter-5.6.3\bin\jmeter.bat" -n `
  -t performance\jmeter\stress.jmx -Jhost=localhost -Jport=8000 `
  -l performance\jmeter\results\<run>.jtl -e -o performance\jmeter\results\<run>-report
.\.venv\Scripts\python.exe performance\jmeter\measure_recovery.py `
  --url http://127.0.0.1:8000/health --duration 60 --out ..\docs\evidence\QA-18\<run>-recovery.txt

# 6. Resumen por escalón, desglose por endpoint y copia de statistics.json
.\.venv\Scripts\python.exe performance\jmeter\summarize_jtl.py `
  --jtl performance\jmeter\results\<run>.jtl --out ..\docs\evidence\QA-18 --prefix <run>
Copy-Item performance\jmeter\results\<run>-report\statistics.json ..\docs\evidence\QA-18\<run>-statistics.json -Force
```

### 8.3. Resultados por Escalón de `run2c` (Control sin QA-16)

Tabla generada por `summarize_jtl.py` (`docs/evidence/estres-y-disponibilidad/QA-18/run2c-tiers.csv` y `docs/evidence/estres-y-disponibilidad/QA-18/run2c-tiers.md`):

| Escalón (Tier) | Hilos concurrentes | Peticiones totales | Duración (s) | Throughput (RPS) | Latencia Media (ms) | Latencia P50 (ms) | Latencia P95 (ms) | Latencia Máx (ms) | Errores 5xx/Timeout (%) | 429 Esperados (%) | 429 `RATE_LIMIT_EXCEEDED` | 429 `TOO_MANY_ACTIVE_REQUESTS` | 429 Sin clasificar | Estado SLA |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Tier 1** | 50 | 2 286 | 114.6 s | 19.95 req/s | 288.3 ms | 120 ms | 1 249 ms | 9 349 ms | 0.00 % (0) | 3.89 % (89) | 0 | 89 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 2** | 100 | 4 287 | 117.4 s | 36.52 req/s | 458.5 ms | 276 ms | 1 669 ms | 4 900 ms | 0.02 % (1) | 4.95 % (212) | 0 | 212 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 3** | 200 | 5 652 | 117.4 s | 48.15 req/s | 1 730.4 ms | 1 668 ms | 3 398 ms | 6 399 ms | 0.05 % (3) | 4.09 % (231) | 0 | 231 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 4** | 400 | 933 | 30.5 s | 30.60 req/s | 8 154.5 ms | 8 256 ms | **17 913 ms** | 19 444 ms | 0.00 % (0) | 1.29 % (12) | 0 | 12 | 0 | **Punto de quiebre alcanzado** (`p95 > 5 s`) |
| **Tier 5** | 800 | — | — | — | — | — | — | — | — | — | — | — | — | No ejecutado (parada automática) |

Desglose por endpoint (`docs/evidence/estres-y-disponibilidad/QA-18/run2c-endpoints.md`): `13 158` muestras totales (`POST /api/v1/generation-requests`: `1 147` muestras, `544` respuestas `429` todas `TOO_MANY_ACTIVE_REQUESTS`, `0` errores; `4` fallos de socket de red en `GET /health` [1], `GET /api/v1/courses` [1] y `GET /api/v1/documents/search` [2]). En el registro del servidor (`run2c-server-errors.txt`) hubo `0` errores `5xx`.

### 8.4. Resultados por Escalón de `run2` (con QA-16 activo)

Tabla generada por `summarize_jtl.py` (`docs/evidence/estres-y-disponibilidad/QA-18/run2-tiers.csv` y `docs/evidence/estres-y-disponibilidad/QA-18/run2-tiers.md`):

| Escalón (Tier) | Hilos concurrentes | Peticiones totales | Duración (s) | Throughput (RPS) | Latencia Media (ms) | Latencia P50 (ms) | Latencia P95 (ms) | Latencia Máx (ms) | Errores 5xx/Timeout (%) | 429 Esperados (%) | 429 `RATE_LIMIT_EXCEEDED` | 429 `TOO_MANY_ACTIVE_REQUESTS` | 429 Sin clasificar | Estado SLA |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Tier 1** | 50 | 2 414 | 115.8 s | 20.85 req/s | 193.8 ms | 100 ms | 693 ms | 2 310 ms | 0.00 % (0) | 4.60 % (111) | 103 | 8 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 2** | 100 | 4 692 | 116.9 s | 40.12 req/s | 237.0 ms | 161 ms | 744 ms | 4 013 ms | 0.06 % (3) | 7.35 % (345) | 325 | 20 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 3** | 200 | 7 480 | 117.3 s | 63.75 req/s | 791.8 ms | 736 ms | 1 739 ms | 3 890 ms | 0.08 % (6) | 8.01 % (599) | 586 | 13 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 4** | 400 | 929 | 30.7 s | 30.21 req/s | 7 569.1 ms | 7 747 ms | **15 469 ms** | 18 126 ms | 0.00 % (0) | 0.43 % (4) | 4 | 0 | 0 | **Punto de quiebre alcanzado** (`p95 > 5 s`) |
| **Tier 5** | 800 | — | — | — | — | — | — | — | — | — | — | — | — | No ejecutado (parada automática) |

Desglose por endpoint (`docs/evidence/estres-y-disponibilidad/QA-18/run2-endpoints.md`): `15 515` muestras totales (`POST /api/v1/generation-requests`: `1 399` muestras, `1 059` respuestas `429` [`1 018` `RATE_LIMIT_EXCEEDED` y `41` `TOO_MANY_ACTIVE_REQUESTS`], `0` errores; `9` fallos de socket de red en `GET /health` [3], `GET /api/v1/courses` [1] y `GET /api/v1/documents/search` [5]). En el registro del servidor (`run2-server-errors.txt`) hubo `0` errores `5xx`.

### 8.5. Comparativa `run1` / `run2c` / `run2`

| Indicador | `run1` (18/11, base sin QA-16) | `run2c` (04/12, control mismo commit sin límite) | `run2` (04/12, mismo commit con QA-16 60/60s) |
| :--- | :---: | :---: | :---: |
| **Último escalón que cumple SLA** | Tier 3 (200 hilos) | Tier 3 (200 hilos) | Tier 3 (200 hilos) |
| **Throughput de ese escalón (`PCa-1-G`)** | **50.12 req/s** | **48.15 req/s** | **63.75 req/s** |
| **Latencia `p95` en Tier 3** | 3 236 ms | 3 398 ms | 1 739 ms |
| **Escalón de quiebre y su `p95`** | Tier 4 (400 hilos): **12 525 ms** | Tier 4 (400 hilos): **17 913 ms** | Tier 4 (400 hilos): **15 469 ms** |
| **Errores 5xx en servidor** | 0 | 0 | 0 |
| **Errores de red en JMeter (total)** | 0.06 % (9 / 14 129) | 0.03 % (4 / 13 158) | 0.06 % (9 / 15 515) |
| **429 `RATE_LIMIT_EXCEEDED`** | 0 (no aplicable) | 0 | **1 018** |
| **429 `TOO_MANY_ACTIVE_REQUESTS`** | 0 clasificados | **544** | **41** |
| **429 Sin clasificar** | **529** (regla de negocio en Corrida 1) | 0 | 0 |
| **Pico de CPU de `backend-db-1`** | 204.75 % (muestreo cada 30 s) | 120.50 % durante JMeter (muestreo cada 2 s) | 132.20 % durante JMeter (muestreo cada 2 s) |
| **Pico de memoria de `backend-db-1`** | 89.23 MiB | 147.3 MiB | 150.6 MiB |
| **Tiempo de recuperación (`RRe-1-G`)** | **0.00 s** (sondeo 1: 227.4 ms) | **0.00 s** (sondeo 1: 286.6 ms) | **0.00 s** (sondeo 1: 354.2 ms) |

### 8.6. Análisis: Qué Cambió y Por Qué

1. **Efecto de QA-16 (`run2` frente a `run2c`, mismo commit):**
   - **El límite por IP no desplazó el punto de quiebre:** tanto `run2c` como `run2` cumplen en Tier 1, Tier 2 y Tier 3 y alcanzan el punto de quiebre en **Tier 4 (400 hilos)** por `p95 > 5 s` (`17 913 ms` en `run2c` y `15 469 ms` en `run2`). La razón observable es que las rutas no sujetas al límite por IP de QA-16 —el inicio de sesión en rampa (`POST /api/v1/sessions`, `p95 = 10 548 ms` en `run2`), `GET /api/v1/courses` (30 % del tráfico) y `GET /api/v1/documents/search` (20 %)— siguen saturando el único proceso de Uvicorn en 2 núcleos físicos al llegar a 400 hilos concurrentes.
   - **Mejora de capacidad y latencia bajo carga (Tiers 1–3):** En `run2`, `IpRateLimitMiddleware` rechazó con `429 RATE_LIMIT_EXCEEDED` **1 018** de las `1 399` peticiones `POST /api/v1/generation-requests` (además de `41` `TOO_MANY_ACTIVE_REQUESTS`), aceptando `340` pedidos (`202 Accepted`) frente a `603` aceptados en `run2c` (`544` `TOO_MANY_ACTIVE_REQUESTS` de `1 147` peticiones). Al cortar antes el exceso de generación en segundo plano, en Tier 3 el throughput conforme (`PCa-1-G`) subió de **48.15 req/s** a **63.75 req/s** (+32.4 %) y la latencia `p95` bajó de **3 398 ms** a **1 739 ms** (-48.8 %). En Tier 2, el `p95` bajó de `1 669 ms` a `744 ms`.
   - **Comportamiento de `backend-db-1`:** El pico de memoria fue similar entre ambas corridas (`150.6 MiB` en `run2` frente a `147.3 MiB` en `run2c`). El pico puntual de CPU de la BD (`132.20 %` frente a `120.50 %`) y la media durante la carga (`31.41 %` en 172 muestras de `run2` frente a `30.68 %` en 165 muestras de `run2c`) se mantuvieron en el mismo orden porque, al no quedar hilos bloqueados esperando generaciones, JMeter completó un **17.9 %** más de peticiones totales (`15 515` frente a `13 158`), aumentando las consultas de lectura a `GET /api/v1/courses` (`4 289` vs `3 504`) y `GET /api/v1/documents/search` (`2 916` vs `2 392`).
   - **Estabilidad y recuperación:** Cero errores `5xx` del servidor y recuperación inmediata (`RRe-1-G = 0.00 s`) en ambas corridas.

2. **Efecto de cambios acumulados entre el 18/11 y el 04/12 (`run2c` frente a `run1`, sin QA-16):**
   - Con el limitador por IP desactivado (`EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0`), el punto de quiebre permaneció en **Tier 4 (400 hilos)** y el throughput de Tier 3 fue cercano (`48.15 req/s` en `run2c` frente a `50.12 req/s` en `run1`, -3.9 %), con latencias mayores en `run2c` (`p95` en Tier 3 de `3 398 ms` frente a `3 236 ms`; en Tier 4 de `17 913 ms` frente a `12 525 ms`).
   - La huella máxima de memoria de `backend-db-1` aumentó de `89.23 MiB` (`run1`) a `147.3 MiB` (`run2c`) tras las migraciones posteriores al 18/11 (esquema de planes de generación, huella de documentos y referentes) y la mayor frecuencia de muestreo (`2 s` frente a `30 s`). Las diferencias de pico de CPU (`204.75 %` en `run1` vs `120.50 %` en `run2c`) también reflejan el cambio de ventana de muestreo y la ejecución en la máquina local.

### 8.7. Limitaciones

- **Pila estrictamente local:** las mediciones se ejecutaron en un equipo local con 1 worker de Uvicorn y PostgreSQL en Docker; no miden la capacidad ni las latencias de Render ni de Neon en producción.
- **Una sola IP de origen:** todos los hilos de JMeter salen de `127.0.0.1` sin `TRUSTED_PROXIES`, por lo que en `run2` los `60` envíos por minuto de QA-16 se comparten entre todos los docentes simulados en lugar de aislarse por usuario/IP real.
- **Una corrida por configuración:** se ejecutó una sola corrida completa por configuración (`run2c` y `run2`), sujeta a la variabilidad puntual del planificador de hilos y de la pila TCP local en Windows.
- **Puente TCP local para PostgreSQL en Docker:** por conflicto con una instancia nativa de PostgreSQL 18 en el puerto `5432` del equipo, la conexión hacia `backend-db-1:5432` pasó por un reenviador TCP local en `127.0.0.1:55432` en el mismo host.

---

## 9. Archivos de Evidencia Adjuntos

### Corrida 1 (18/11/2026)

- **Resumen por escalón (CSV):** [run1-tiers.csv](run1-tiers.csv)
- **Resumen por escalón (Markdown):** [run1-tiers.md](run1-tiers.md)
- **Estadísticas completas por endpoint:** [run1-statistics.json](run1-statistics.json)
- **Monitoreo de contenedores Docker:** [run1-docker-stats.txt](run1-docker-stats.txt)
- **Evidencia del sondeo de recuperación (60 s):** [run1-recovery.txt](run1-recovery.txt)
- **Registro de errores del servidor:** [run1-server-errors.txt](run1-server-errors.txt)
- **Reporte interactivo HTML de JMeter:** Generado en `backend/performance/jmeter/results/run1-report/`.

### Corrida 2c — Control sin QA-16 (04/12/2026)

- **Resumen por escalón (CSV):** [run2c-tiers.csv](run2c-tiers.csv)
- **Resumen por escalón (Markdown):** [run2c-tiers.md](run2c-tiers.md)
- **Desglose por endpoint y clasificación de 429:** [run2c-endpoints.md](run2c-endpoints.md)
- **Estadísticas completas de JMeter:** [run2c-statistics.json](run2c-statistics.json)
- **Monitoreo de PostgreSQL en Docker (cada 2 s):** [run2c-docker-stats.txt](run2c-docker-stats.txt)
- **Evidencia del sondeo de recuperación (60 s):** [run2c-recovery.txt](run2c-recovery.txt)
- **Registro de errores del servidor:** [run2c-server-errors.txt](run2c-server-errors.txt)
- **Reporte interactivo HTML de JMeter:** Generado localmente en `backend/performance/jmeter/results/run2c-report/` (excluido por `.gitignore`).

### Corrida 2 — Con QA-16 activo (04/12/2026)

- **Resumen por escalón (CSV):** [run2-tiers.csv](run2-tiers.csv)
- **Resumen por escalón (Markdown):** [run2-tiers.md](run2-tiers.md)
- **Desglose por endpoint y clasificación de 429:** [run2-endpoints.md](run2-endpoints.md)
- **Estadísticas completas de JMeter:** [run2-statistics.json](run2-statistics.json)
- **Monitoreo de PostgreSQL en Docker (cada 2 s):** [run2-docker-stats.txt](run2-docker-stats.txt)
- **Evidencia del sondeo de recuperación (60 s):** [run2-recovery.txt](run2-recovery.txt)
- **Registro de errores del servidor:** [run2-server-errors.txt](run2-server-errors.txt)
- **Reporte interactivo HTML de JMeter:** Generado localmente en `backend/performance/jmeter/results/run2-report/` (excluido por `.gitignore`).

---

## 10. Corrida 3 — Disponibilidad, MTTR y MTBF (`run3`)

Criterios definidos antes de la corrida en [criterios-mttr-mtbf.md](criterios-mttr-mtbf.md).

> **No se compara directamente con `run1`, `run2c` y `run2`.** `run3` corre en un contenedor de Docker detrás de nginx
> (pila `platform5e-scale` de la fase 2), con Locust y 1 réplica. Las corridas anteriores usaron JMeter contra Uvicorn
> local. Cambian la herramienta, el escenario y el entorno.

### 10.1. Fecha, entorno y diseño

- **Fecha:** 2026-12-09, de 20:31 a 20:49 (hora local, -05:00). Intento 2; el intento 1 (19:46 a 20:04) se descartó
  para el MTTR (ver 10.5).
- **Código medido:** `ccc8c53` más los cambios de la fase 2 todavía sin commit (Dockerfile, compose de réplicas,
  nginx y scripts de `backend/performance/`).
- **Equipo:** Intel Core i3-1005G1 (2 núcleos, 4 hilos), 7,79 GB de RAM, Windows 10 Pro. Docker Desktop con WSL2
  (Engine 28.0.4), VM de 4 CPU y 3,99 GB. Python, Locust y las salidas corrieron desde C:, y se copiaron a esta carpeta
  con verificación SHA-256.
- **Pila:** `backend/docker-compose.scale.yml` con **1 réplica** de la API, PostgreSQL con pgvector y nginx en
  `http://localhost:8080`. `LLM_PROVIDER=rules`, `EMBEDDINGS_ENABLED=false`, `MEDIA_GENERATION_ENABLED=false`,
  `TOPIC_SEARCH_ENABLED=false`, `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=0`, sin claves de IA. Nunca contra producción.
- **Carga fija:** Locust con el `locustfile.py` de la fase 2, **35 usuarios** (el 70 % de la carga máxima conforme
  válida con 1 réplica, 50 usuarios), durante **16 min** de carga estable.
- **Fallas inyectadas:** 3 `kill -9` al proceso de la API desde la VM de Docker, a los 180, 420 y 660 s de carga estable
  (separados unos 4 min). Docker reinició el contenedor solo las 3 veces (`RestartCount` 0 → 3).
- **Monitor:** `monitor_availability.py` por el balanceador (`/health`), un sondeo cada 1 s a intervalo fijo, sin
  esperar la respuesta anterior y con 10 s de tiempo límite por sondeo. Registra la hora de envío y la de respuesta.
- **Comando** (PowerShell, desde `backend/`):

```powershell
$env:PYTHONUTF8 = "1"
.venv\Scripts\python performance\run_scaling_events.py availability --users 35 --duration 960 `
    --injections-at 180 420 660 --target api-1 --out-dir ..\docs\evidence\estres-y-disponibilidad\QA-18\run3
```

### 10.2. Las 3 caídas

Hora local. La muerte que ve el tráfico llega antes que la que registra Docker.

| | Caída 1 | Caída 2 | Caída 3 |
| :--- | :--- | :--- | :--- |
| `kill -9` emitido | 20:34:56.860 | 20:38:56.825 | 20:42:54.021 |
| Primer fallo de la carga | 20:34:57.845 (+1,0 s) | 20:39:00.086 (+3,3 s) | 20:42:55.147 (+1,1 s) |
| Primer sondeo de `/health` sin 200 | 20:34:59.594 | 20:38:58.513 | 20:42:55.554 |
| `die` de Docker | 20:35:01.820 | 20:39:00.774 | 20:42:58.865 |
| `start` de Docker | 20:35:04.188 | 20:39:01.317 | 20:42:59.712 |
| Uvicorn arrancado («Started server process») | 20:35:10.369 (+6,2 s desde `start`) | 20:39:04.140 (+2,8 s) | 20:43:00.096 (+0,4 s) |
| Primer `/health` con 200 por nginx | 20:35:11.358 | 20:39:04.357 | 20:43:03.550 |
| Último fallo de la carga | 20:35:10.392 | 20:39:04.147 | 20:43:03.023 |
| healthy de Docker | 20:35:15.626 | 20:39:08.789 | 20:43:02.624 |
| Caída por `/health` (primer no-200 → primer 200; solo referencia) | 11,76 s | 5,84 s | 8,00 s |
| **Caída con el criterio del monitor** | **13,97 s** | **9,85 s** | **8,99 s** |
| Muerte → healthy según Docker (solo referencia) | 14,38 s | 8,25 s | 4,41 s |
| Mayor intervalo entre envíos de sondeo | 2,24 s | 1,16 s | 1,01 s |
| ¿Vale para el MTTR? (límite 2 s) | **No** | Sí | Sí |
| Host ±30 s de la muerte: CPU media / memoria mínima | 62 % / 975 MB | 57 % / 1 177 MB | 64 % / 965 MB |

El criterio del monitor da una caída por cerrada en el primer sondeo con 200 en menos de 1 s seguido de 30 s limpios
(menos del 1 % de errores en la carga). Por eso dura algo más que el tramo de `/health` sin 200. Healthcheck del
contenedor: `Interval` 5 s, `Timeout` 3 s, `StartPeriod` 20 s, `Retries` 3.

**Por qué la caída 1 no vale para el MTTR.** El sondeo programado para las 20:34:58.36 salió a las 20:34:59.594, 1,2 s
tarde, y el siguiente 13 ms después: el proceso del monitor se detuvo un momento, 1,5 s después de emitir el `kill -9`,
mientras el `docker run … kill` arrancaba su contenedor en el equipo. La coincidencia no demuestra la causa. Entre el
último 200 (20:34:57.357) y el primer sondeo sin 200 pasaron 2,24 s sin observación, así que la regla, definida antes
de la corrida, la deja fuera. En toda la corrida, 1 de los 1 088 intervalos entre envíos superó 2 s.

### 10.3. MTTR, MTBF y disponibilidad

**El MTTR usa el criterio del monitor** (sección 2 de [criterios-mttr-mtbf.md](criterios-mttr-mtbf.md)): cada caída dura desde el primero de 2 sondeos seguidos sin 200 hasta el primer sondeo con 200 en menos de 1 s seguido de 30 s limpios. Con las caídas válidas, **9,85 s y 8,99 s → MTTR oficial de 9,42 s**. Los tiempos «primer no-200 → primer 200» de `/health` (11,76, 5,84 y 8,00 s) y los de Docker (muerte → healthy) van **solo como referencia**: no entran en el cálculo.

| Medida | Valor | Cómo se calcula |
| :--- | :---: | :--- |
| **MTTR oficial** | **9,42 s** | Media de las caídas inyectadas válidas con el criterio del monitor: (9,85 + 8,99) ÷ 2. **n = 2: es una muestra pequeña.** |
| MTTR de referencia | 10,94 s | Media de las 3 caídas inyectadas: (13,97 + 9,85 + 8,99) ÷ 3 |
| **MTBF** | **0 fallas espontáneas en 18,07 min de observación (MTBF > 18,07 min)** | Solo cuentan las fallas espontáneas; las caídas inyectadas no cuentan para el MTBF |
| **Disponibilidad con fallas inyectadas cada 4 min** | **96,97 %** | Tiempo en servicio ÷ tiempo observado (1 051,38 s de 1 084,19 s). **No es la disponibilidad real del sistema:** las 3 caídas las provocó la prueba |

- `run3-summary.md` y la gráfica `run3-availability.png` los genera el monitor, que todavía no aplica la regla de
  huecos: su MTTR es el de referencia (10,94 s). El MTTR oficial sale de `run3-probe-check.csv`
  (`run_scaling_events.py probe-check`).
- **Carga durante la ventana estable:** 20 686 peticiones, 21,61 req/s, p50 34 ms, p95 357 ms, 399 fallos (1,93 %):
  360 respuestas 502, 38 respuestas 504 y 1 conexión cortada. Todos los fallos ocurrieron dentro de las 3 caídas.
- No hubo pedidos de generación vencidos en Locust («el pedido no terminó en 120 s»). No se consultó en la base cuántos
  pedidos quedaron `interrupted` en este intento: la pila se reinició para el paso 4 antes de consultarla.

![Latencia de /health y estado del servicio en run3](run3/run3-availability.png)

### 10.4. Validez de los dos instrumentos

- **Monitor de `/health` (del que sale el MTTR):** un intervalo de más de 2 s entre envíos de sondeo durante una caída
  invalida esa caída. Se aplicó a la caída 1.
- **Muestreo de recursos (CPU y memoria del host, `docker stats`, memoria de la VM, PostgreSQL, Locust):** tuvo
  5 huecos de 5,2 a 6,0 s fuera de las caídas, entre 20:35:47 y 20:38:22. Se informan como **limitación del muestreo
  de recursos**, sin efecto en el MTTR. Causa probable:
  - bajo carga, cada vuelta del muestreador dura entre 4 y 4,7 s (`docker stats`, la memoria de la VM y la consulta a
    PostgreSQL), así que cualquier segundo extra supera los 5 s;
  - el muestreador de procesos del host corre en el mismo proceso de Python y 3 de los 5 huecos empiezan justo cuando
    toma su muestra (unos 0,7 s de CPU).
- **No hubo saturación del equipo:** CPU media del host por minuto entre 50 y 67 %, memoria disponible mínima de
  456 MB, sin swap en la VM. Ningún proceso de Windows ajeno a la pila superó el 50 % de la CPU total durante un
  minuto (`run3-locust/host-processes.csv`). Como referencia, tampoco ninguno superó medio núcleo durante un minuto:
  los picos fueron de una aplicación de desarrollo (44 %), VS Code (32 %), Microsoft Defender (31 %) y `System` (28 %), siempre
  pasajeros.
- **La regla estricta del paso 2 sigue vigente.** Allí se comparaba el rendimiento de 1 y 2 réplicas, y un hueco de
  muestreo indica que el equipo se trabó y pudo afectar el p95 o las req/s del escalón. Por eso allí la comparación
  válida de 1 y 2 réplicas es solo la de 50 usuarios; las de 25, 100 y 200 usuarios (incluido el +36 % de req/s y el
  −25 % de p95 con 200 usuarios) son resultados exploratorios, y la evidencia válida de la mejora con 2 réplicas es el
  paso 3 ([README de escalamiento](../escalamiento-docker/README.md#comparación-válida-y-comparación-exploratoria)).
  En `run3` el resultado no depende del muestreo de recursos, sino del monitor de `/health`.
- **Mejora pendiente:** separar el muestreador de procesos en su propio proceso. No se implementó en esta fase.

### 10.5. Intento 1 (descartado para el MTTR)

En el intento 1, el monitor esperaba la respuesta de cada sondeo antes de enviar el siguiente, y los `/health` lentos
abrieron intervalos de 6,76 s y 2,07 s en las caídas 1 y 3. Solo valió la caída 2 (8,00 s). Además:

- **El equipo se saturó entre 19:48 y 19:52** (CPU del host de 88 a 98 %, memoria mínima de 319 MB), y la caída 1 tardó
  mucho más: el kill tardó 7 s en surtir efecto y Uvicorn 29,7 s en arrancar. No se pudo identificar qué saturó el
  equipo. Por eso el intento 2 agregó los 5 procesos de Windows con más CPU al muestreo.
- **El kill 1 interrumpió 21 pedidos de generación** (2 en proceso y 19 en cola). Al reiniciar, la API los marcó
  `interrupted` con un mensaje para el docente. Locust solo contó 5 como fallo, porque considera `interrupted` un
  estado final.

Detalle en [run3/intento-1/diagnostico.md](run3/intento-1/diagnostico.md).

### 10.6. Limitaciones

- **Muestra pequeña:** el MTTR oficial sale de 2 caídas válidas.
- **Un solo equipo:** Locust, el monitor y la pila corren en el mismo equipo portátil. Las cifras no se trasladan a
  Render ni a Neon.
- **Caída del proceso, no del equipo:** `kill -9` simula un fallo del proceso de la API (como el OOM killer). No cubre
  la caída de la base de datos, de nginx ni de la VM.
- **Trabajo de generación en el proceso de la API:** si el proceso muere, los pedidos en curso o en cola se
  interrumpen y el docente tiene que volver a pedirlos.

### 10.7. Archivos de evidencia

- **Resumen del monitor y caídas:** [run3/run3-summary.md](run3/run3-summary.md), [run3/run3-incidents.csv](run3/run3-incidents.csv)
- **Revisión de huecos del monitor (MTTR oficial):** [run3/run3-probe-check.csv](run3/run3-probe-check.csv)
- **Sondeos a `/health` (hora de envío y de respuesta):** [run3/run3-health-raw.csv](run3/run3-health-raw.csv) y, con el estado evaluado, [run3/run3-health.csv](run3/run3-health.csv)
- **Inyecciones y recuperación según Docker:** [run3/run3-injections.csv](run3/run3-injections.csv), [run3/run3-recovery-docker.csv](run3/run3-recovery-docker.csv), [run3/run3-docker-events.txt](run3/run3-docker-events.txt)
- **Arranque de Uvicorn:** [run3/run3-api-startup.log](run3/run3-api-startup.log)
- **Gráfica:** [run3/run3-availability.png](run3/run3-availability.png)
- **Carga y recursos:** `run3/run3-locust/` (`requests.csv.gz`, `nginx.log.gz`, `resources.csv`, `host-processes.csv`, `connections.csv` y CSV de Locust)
- **Integridad:** [run3/sha256sums.txt](run3/sha256sums.txt)
- **Intento 1:** [run3/intento-1/](run3/intento-1/)

### 10.8. Anonimización (10/12/2026)

Anonimización (10/12/2026): en los registros crudos de `run3/` (y de su `intento-1/`) se reemplazó la ruta local de la carpeta temporal donde corrieron las pruebas por `<carpeta-temporal>` y el nombre de usuario de Windows por `<usuario>`. En `run3/run3-locust/host-processes.csv` y en la sección 10.4, el nombre de un proceso de escritorio ajeno a la pila se reemplazó por «aplicación de desarrollo». Se hizo para no publicar datos personales del equipo ni nombres de herramientas locales. Los datos medidos no cambian: tiempos, estados, porcentajes de CPU y memoria quedan igual, y los `sha256sums.txt` se actualizaron para los archivos modificados.
