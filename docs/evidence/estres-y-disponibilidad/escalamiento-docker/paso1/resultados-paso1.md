# Paso 1: verificación de la pila de escalamiento (2026-12-09)

Pila local `platform5e-scale` (`backend/docker-compose.scale.yml`) con `LLM_PROVIDER=rules` y sin claves de IA. No se usó producción.

## Máquina y memoria

| Dato | Valor |
|---|---|
| Host | Windows 10 Pro 19045, Intel i3-1005G1, 7,79 GB de RAM |
| Memoria libre del host al iniciar | 1,28 GB |
| Docker | Docker Desktop 28.0.4 (backend WSL 2) |
| Límite de la VM de Docker/WSL | 4 CPU, `MemTotal=3992178688` (≈3,99 GB, límite por defecto; no hay `.wslconfig`) |

## Construcción y migraciones

- Imagen `platform5e-api:scale` construida en 95 s, 371 MB (`build.log`).
- dbmate aplicó las 11 migraciones una sola vez antes de levantar la API (`migrate.log`). Así las réplicas no compiten por aplicar migraciones.

## Healthcheck

- El `HEALTHCHECK` usa `python -c` con `urllib.request` contra `http://127.0.0.1:8000/health`. La imagen no trae `curl`.
- La réplica llegó a `healthy` 6 s después de arrancar, y la segunda réplica en 2 s tras el `--scale`.

## nginx

- Versión fijada: `nginx:1.28.0-alpine`. `nginx -t` acepta `zone`, `resolve` y `resolver 127.0.0.11` (`nginx-t.txt`).
- El `resolver` vuelve a resolver `api` cada 2 s, así que nginx detecta las réplicas que entran o salen sin recargarse.
- Reintento en la otra réplica: `proxy_next_upstream error timeout http_502 http_503`, con `proxy_next_upstream_tries 2`, `max_fails=1` y `fail_timeout=5s`. Si una réplica falla una vez, nginx la saca 5 s del reparto.
- **Limitación:** nginx no reintenta métodos no idempotentes (POST, PATCH) salvo con `non_idempotent`, que no se activó para no duplicar escrituras. Un POST que esté en curso en la réplica que cae puede fallar con 502. Los GET sí se reintentan en la otra réplica.

## Reparto entre réplicas

Con 2 réplicas, 20 peticiones a `GET http://localhost:8080/health` se repartieron por igual (`reparto-2-replicas.txt`):

| Réplica | IP | Respuestas (`X-Upstream`) |
|---|---|---|
| `api-1` | 172.30.0.3 | 10 |
| `api-2` | 172.30.0.5 | 10 |

## Comparación de métodos de caída

Se probaron tres métodos sobre `api-1`, con `restart: unless-stopped`. Las trazas de sondeo cada 250 ms están en `caida-*.txt`, y los eventos de Docker en `docker-events-caidas.txt`.

| Método | ¿Sube `RestartCount`? | Código de salida | Salida → arranque | Inicio → `healthy` | ¿Reinicio automático? |
|---|---|---|---|---|---|
| `docker compose exec api sh -c "kill 1"` | Sí (0 → 1) | 0 (apagado ordenado) | 0,10 s | 8,9 s | Sí |
| `docker kill --signal=SIGKILL <contenedor>` | No (se quedó en 1) | 137 | — | — | **No**: quedó `exited` durante los 120 s de espera |
| `kill -9` al PID del proceso desde la VM (`docker run --rm --pid=host nginx:1.28.0-alpine kill -9 <PID>`) | Sí (0 → 1) | 137 | 0,72 s | 12,2 s desde la muerte del proceso | Sí |

Notas sobre la tabla:

- Para `kill 1`, la salida se toma de `FinishedAt` y el arranque de `StartedAt` en `docker inspect`. El tiempo a `healthy` se midió desde que se lanzó el comando.
- Para `kill -9`, los tiempos salen de `docker events`: `die` a las 19:28:51.653Z, `start` a las 19:28:52.374Z y `healthy` a las 19:29:03.878Z. Se miden desde la muerte del proceso porque arrancar el contenedor auxiliar tarda unos 3,5 s.
- Al hacer `docker start` a mano después de `docker kill`, `RestartCount` volvió a 0.

Lectura:

- `kill 1` envía SIGTERM al proceso PID 1 (Uvicorn). Los logs muestran `Shutting down … Finished server process [1]` (`logs-api1-kill1.txt`): el apagado es ordenado y la salida es limpia. Docker lo reinicia, pero no representa una falla real.
- `docker kill` pasa por la API de Docker, que lo trata como una parada manual. Por eso la política `unless-stopped` no lo reinicia.
- `kill -9` al proceso desde fuera de la API de Docker mata Uvicorn sin apagado (código 137). Es lo mismo que pasa cuando falla el proceso o actúa el OOM killer, y Docker sí lo reinicia.

**Método elegido para la prueba de caída y para las inyecciones de `run3`:** `kill -9` al PID del proceso desde la VM. Dispara el reinicio automático y simula mejor una caída real: sin apagado ordenado, con las conexiones cortadas a mitad. La decisión anterior de usar `kill 1` se cambia por este motivo.
