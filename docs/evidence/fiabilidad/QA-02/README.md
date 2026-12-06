# QA-02 · Diagnóstico de dependencias (`GET /health/dependencies`)

Evidencia de ejecución de QA-02 ([escenario](../../../../specs/005-atributos-calidad/spec.md#qa-02--fiabilidad--diagnóstico-de-dependencias-en-028), [plan](../../../../specs/005-atributos-calidad/plan.md#qa-02--diagnóstico-de-dependencias-get-healthdependencies), [tareas](../../../../specs/005-atributos-calidad/tasks.md)). Responsable: Juan.

## Qué mide

Atributo ISO/IEC 25010: fiabilidad (tolerancia a fallos). `GET /health/dependencies` informa el estado de la base de datos, Gemini y Wikipedia sin gastar tokens:

- Responde 200 aunque Gemini o Wikipedia fallen o tarden. En ese caso, el estado general es `degraded` y el servicio afectado figura como `down` o `slow`.
- Responde 503 solo si la base de datos está caída.
- `not_configured` (por ejemplo, Gemini sin clave) no cuenta como falla.
- Cada sonda tiene un límite de 3 s y el resultado se guarda en caché durante 30 s.
- El detalle no muestra secretos (`redact_secrets`).

## Código medido

- Caso de uso: `backend/src/platform5e/application/use_cases/health/check_dependencies.py` (`PROBE_TIMEOUT_SECONDS = 3.0`, `DEFAULT_CACHE_TTL_SECONDS = 30.0`).
- Puerto: `backend/src/platform5e/application/ports/outbound/dependency_probe_port.py`.
- Adaptadores: `database_probe_adapter.py`, `gemini_probe_adapter.py` y `wikipedia_probe_adapter.py` en `backend/src/platform5e/infrastructure/adapters/`.
- Ruta: `backend/src/platform5e/infrastructure/http/routers/health.py`.

## Entorno

Ver [`entorno.txt`](entorno.txt):

- Fecha: 2026-12-05 17:00:53 (hora de Lima).
- Commit: `0623a28` (`main`).
- PC local con Windows 10 Pro y Python 3.12.16 (`backend/.venv`).
- `LLM_PROVIDER=rules`, sin llamadas a Gemini. Las pruebas e2e usan una base SQLite temporal y no salen a internet: las dependencias caídas o lentas se simulan.
- La consulta de producción se hizo desde la misma PC contra `https://api.plataformadocente.dev` (Render y Neon).

## Comandos

Desde `backend/`, en PowerShell:

```powershell
$env:LLM_PROVIDER = "rules"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m pytest -v tests/unit/test_check_dependencies.py tests/e2e/test_dependency_health_api.py
```

Desde la raíz del repositorio:

```powershell
curl.exe -s -w "`nHTTP %{http_code} en %{time_total} s`n" https://api.plataformadocente.dev/health/dependencies
```

## Resultados

### 1. Pruebas automáticas: 24 de 24 pasan

Salida completa: [`pytest-qa02.txt`](pytest-qa02.txt). Resultado: `24 passed, 2 warnings in 9.39s`. Las dos advertencias son de bibliotecas y de otro módulo (`starlette.testclient` y `routers/documents.py`), no de QA-02.

| Criterio | Pruebas (todas `PASSED`) |
| :--- | :--- |
| Todo en `up` → `ok` con 200 | `test_all_dependencies_up`, `test_dependency_health_all_up` |
| Gemini caído → `degraded` con 200 | `test_gemini_down_marks_degraded`, `test_dependency_health_gemini_down_responds_200_degraded` |
| Wikipedia lenta (> 3 s) → `degraded` con 200 | `test_wikipedia_slow_marks_degraded`, `test_dependency_health_wikipedia_slow_responds_200_degraded` |
| Gemini sin configurar no cuenta como falla | `test_gemini_not_configured_does_not_count_as_failure`, `test_dependency_health_gemini_not_configured_responds_200_ok` |
| Base de datos caída → 503 | `test_database_down_marks_database_down_and_degraded`, `test_dependency_health_database_down_responds_503` |
| Caché de 30 s | `test_cache_prevents_repeated_calls_within_ttl`, `test_dependency_health_caches_result_for_30_seconds` |
| Una sonda que lanza una excepción queda `down` | `test_probe_exception_captured_as_down` |
| Adaptadores con respuesta correcta, caída y tiempo agotado | `test_database_probe_adapter_sqlite`, `test_database_probe_adapter_error`, `test_gemini_probe_adapter_*` (4) y `test_wikipedia_probe_adapter_*` (3) |
| Sin secretos en el detalle | `test_no_secrets_in_detail` |
| `/health` y `/salud` siguen respondiendo `{"status": "ok"}` | `test_standard_health_endpoints_remain_unchanged` |

### 2. Producción: `ok` con las tres dependencias en `up`

Salida: [`produccion-health-dependencies.txt`](produccion-health-dependencies.txt).

| Dependencia | Estado | Latencia | Detalle |
| :--- | :---: | ---: | :--- |
| `database` | `up` | 189,2 ms | conexión activa |
| `gemini` | `up` | 472,3 ms | metadatos del modelo obtenidos |
| `wikipedia` | `up` | 515,1 ms | consulta de información del sitio exitosa |

Estado general `ok`, HTTP 200, `checkedAt` 2026-12-05T22:03:27 UTC. La petición completa tardó 53,15 s, aunque cada sonda tardó menos de 0,6 s. La diferencia coincide con el arranque del plan gratuito de Render, que apaga el servicio tras un período sin uso. El 04/12/2026 la misma consulta también salió `ok` con las tres en `up` ([`../../despliegue-y-mantenibilidad/QA-04/README.md`](../../despliegue-y-mantenibilidad/QA-04/README.md)).

## Conclusión

**Cumple.** Las 24 pruebas confirman los cinco comportamientos del criterio: 200 con `degraded`, 503 solo con la base caída, `not_configured` sin falla, caché de 30 s y detalle sin secretos. En producción la ruta responde `ok` con las tres dependencias activas.

**Lo que esta evidencia no cubre:** en producción no se provocó una caída real de Gemini ni de Wikipedia; esos casos se comprueban con dependencias simuladas en las pruebas. Tampoco se midió de punta a punta que la respuesta `degraded` llegue en menos de 4 s con una dependencia real lenta: las pruebas comprueban el límite de 3 s por sonda y el manejo del tiempo agotado.
