# Evidencia QA-16 · Protección contra denegación de servicio

- **Tarea:** QA-16 (`[BE] Sergio`)
- **Atributo ISO/IEC 25010:** Fiabilidad (Disponibilidad y Tolerancia a fallos)
- **Medidas ISO/IEC 25023:** RAv-1-G, RFt-1-G ($X = A / B$)
- **Fecha de medición:** 2026-11-19

## 1. Controles implementados

- **`IpRateLimitMiddleware`** (`backend/src/platform5e/infrastructure/http/security.py`): límite deslizante por IP cliente (resolviendo `X-Forwarded-For` únicamente desde `TRUSTED_PROXIES`) en las 7 rutas costosas (`POST /api/v1/generation-requests`, `POST /api/v1/generation-requests/interpret`, `POST /api/v1/documents`, `POST /api/v1/documents/from-topic`, `POST /api/v1/documents/{document_id}/process`, `POST /api/v1/units/{unit_id}/exports` y `POST /api/v1/units/{unit_id}/resources/{resource_id}/regenerations`). Responde `429 Too Many Requests` con encabezado `Retry-After` y código `RATE_LIMIT_EXCEEDED`. Configurable mediante `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS` (defecto: `60`) y `EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS` (defecto: `60`).
- **`PayloadSizeLimitMiddleware`** (`backend/src/platform5e/infrastructure/http/security.py`): middleware ASGI puro que inspecciona `Content-Length` antes de leer el cuerpo (y controla el stream entrante) devolviendo `413 Payload Too Large` (`PAYLOAD_TOO_LARGE`) cuando se superan `25 MB` (`MAX_UPLOAD_BODY_BYTES`) en `POST /api/v1/documents` o `1 MB` (`MAX_JSON_BODY_BYTES`) en rutas JSON.

## 2. Pruebas E2E (`pytest-qa16.txt`)

Comando ejecutado:

```bash
python -m pytest backend/tests/e2e/test_rate_limit_and_body_size.py -v
```

Resultado: **`2 passed, 1 warning in 3.56s`** (`test_rate_limit_on_expensive_routes_returns_429_with_retry_after` y `test_payload_size_limit_rejects_oversized_json_and_upload_with_413`).

## 3. Prueba de ráfaga con Locust (`burst.html`, `burst_*.csv`)

### Entorno de ejecución

- **Equipo de ejecución:** Estación local **Lenovo `83JC`** (`LAPTOP-B4O5L33J`), ejecutado en local contra `http://127.0.0.1:8001` (el mismo entorno Windows utilizado para `pytest`).
- **Hardware y SO:** Windows 11 Home Single Language 64 bits (compilación 26300), procesador **AMD Ryzen 5 7235HS** (8 CPUs, ~3,2 GHz), **12 GB RAM** (`12288 MB`), GPU NVIDIA GeForce RTX 3050 6GB Laptop GPU.
- **Runtime:** Python `3.12.8` (`venv`), Locust (`backend/performance/locust/locustfile.py`).
- **Ventana de medición:** `2026-11-19T08:28:47Z` a `2026-11-19T08:30:46Z` (`1 min 59 s`).
- **Generador utilizado:** Modo reglas (`LLM_PROVIDER=rules` / generador por reglas local, sin proveedor LLM externo, conforme al contrato de `locustfile.py`; no se consignó explícitamente en el registro original de la corrida).
- **Variables del backend:** `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=60`, `EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS=60`.
- **Variables y parámetros del perfil de ráfaga en Locust:** `LOCUST_PROFILE=burst`, `-u 200` (`HealthUser` ~64,3 % / `TeacherUser` ~35,7 %), `-r 50` (`50 usuarios/s`), `-t 2m`.

### Comandos ejecutados

1. **Arranque del servidor backend (terminal 1):**

```bash
EXPENSIVE_RATE_LIMIT_MAX_REQUESTS=60 \
EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS=60 \
uvicorn platform5e.main:app --app-dir backend/src --host 127.0.0.1 --port 8001
```

2. **Ejecución de la ráfaga en Locust (terminal 2):**

```bash
LOCUST_PROFILE=burst \
locust -f backend/performance/locust/locustfile.py \
  --headless \
  --host http://127.0.0.1:8001 \
  -u 200 \
  -r 50 \
  -t 2m \
  --csv burst \
  --html burst.html
```

*(Nota: si se ejecuta en PowerShell de Windows, definir las variables previamente con `$env:EXPENSIVE_RATE_LIMIT_MAX_REQUESTS="60"`, `$env:EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS="60"` en la terminal del backend, y `$env:LOCUST_PROFILE="burst"` en la terminal de Locust).*

### Resumen de resultados

| Endpoint / Evento Locust                                | Eventos / Peticiones | 429 (`RATE_LIMIT_EXCEEDED`) |    Éxitos (2xx) | Mediana (ms) |      p95 (ms) |              RPS |
| :------------------------------------------------------ | -------------------: | ----------------------------: | ---------------: | -----------: | ------------: | ---------------: |
| `GET /health`                                         |               19 816 |                             0 |           19 816 |           84 |           160 |           167,48 |
| `GET /api/v1/courses`                                 |                2 746 |                             0 |            2 746 |          140 |           250 |            23,21 |
| `GET /api/v1/documents/search`                        |                2 701 |                             0 |            2 701 |          160 |           280 |            22,83 |
| `GET /api/v1/generation-requests/[id]`                |                   60 |                             0 |               60 |          170 |           320 |             0,51 |
| `POST /api/v1/generation-requests`                    |                  897 |                           837 |               60 |           30 |           220 |             7,58 |
| `[preparación] POST /api/v1/accounts`                |                  182 |                             0 |              182 |        5 000 |         5 700 |             1,54 |
| `[preparación] POST /api/v1/sessions`                |                  182 |                             0 |              182 |        4 700 |         5 300 |             1,54 |
| `[preparación] POST /api/v1/courses`                 |                  182 |                             0 |              182 |        5 200 |         7 700 |             1,54 |
| `[preparación] POST /api/v1/documents`               |                  182 |                           132 |               50 |          300 |         3 700 |             1,54 |
| `[preparación] POST /api/v1/documents/[id]/process`  |                   50 |                            40 |               10 |          540 |         4 000 |             0,42 |
| `[pedido completo] creado→final` *(evento Locust)* |                   60 |                             0 |               60 |        1 400 |         1 700 |             0,51 |
| **Total de eventos de Locust (Aggregated)**       |     **27 058** |               **1 009** | **26 049** | **93** | **250** | **228,69** |

> **Nota sobre el total de eventos:** El agregado de **27 058** corresponde al total de eventos registrados por Locust (`26 998` peticiones HTTP reales + `60` eventos personalizados `[pedido completo] creado→final`).

### Hallazgos y cálculo ISO/IEC 25023

- **Cero errores de servidor y cero excepciones (`burst_exceptions.csv` vacío):** No se registró ningún `5xx` ni fallo de conexión durante la ráfaga de 200 usuarios simultáneos.
- **Contención efectiva de abuso:** Las `1 009` respuestas de fallo registradas en `burst_failures.csv` corresponden íntegramente al control `HTTP 429 RATE_LIMIT_EXCEEDED` sobre las rutas costosas (`89,37 %` de las `1 129` peticiones costosas fueron frenadas en ~30–540 ms, protegiendo el pipeline de generación).
- **RAv-1-G (Disponibilidad):**
  $$
  X = \frac{19\,816\text{ respuestas }200\text{ de }\texttt{/health}}{19\,816\text{ consultas}} = 1{,}00 \quad (100\,\%)
  $$
- **RFt-1-G (Tolerancia a fallos / Mitigación de ráfaga):** El servicio mantuvo operativa la lectura y los `60` flujos completos (`creado→final` con p95 de `1,7 s`) bajo saturación de solicitudes de generación.
