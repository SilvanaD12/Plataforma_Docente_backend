"""Escalamiento con Docker (fase 2 de QA-18): registra cada petición de Locust y marca la ventana estable.

Se carga junto al locustfile sin cambiarlo:
    locust -f performance/locust/locustfile.py,performance/locust/request_recorder.py ...
Si LOCUST_REQUEST_LOG no está definido, no hace nada, así que las corridas de QA-16 y QA-17 quedan igual.

Escribe un CSV con una fila por petición (hora de fin, tipo, nombre, tiempo en ms, éxito, código HTTP y error) y filas
MARK con los hitos del escalón:
- spawning_complete: todos los usuarios virtuales ya arrancaron.
- steady_start: además, todos terminaron su «[preparación]» (con éxito o con fallo). Desde aquí corre la carga estable.
- ready_timeout: la preparación no terminó a tiempo y la ventana estable empezó igual (queda anotado).
- steady_end: pasaron LOCUST_STEADY_SECONDS de carga estable; Locust se detiene.

Variables de entorno:
- LOCUST_REQUEST_LOG       ruta del CSV (sin ella, el módulo no se activa).
- LOCUST_STEADY_SECONDS    duración de la carga estable (180).
- LOCUST_READY_TIMEOUT     segundos máximos de espera de la preparación después del arranque de todos (120).
Nunca se escriben tokens, contraseñas ni cuerpos de respuesta.
"""

from __future__ import annotations

import csv
import os
import time

import gevent
from locust import events

PREPARATION_PREFIX = "[preparación]"
PREPARATION_LAST_STEP = "[preparación] POST /api/v1/documents/[id]/process"
LOG_PATH = os.environ.get("LOCUST_REQUEST_LOG", "")
STEADY_SECONDS = float(os.environ.get("LOCUST_STEADY_SECONDS", "180") or 180)
READY_TIMEOUT = float(os.environ.get("LOCUST_READY_TIMEOUT", "120") or 120)
FIELDS = ["timestamp", "request_type", "name", "response_time_ms", "success", "status_code", "error"]


class _Recorder:
    def __init__(self, path: str) -> None:
        self._file = open(path, "w", newline="", encoding="utf-8")  # noqa: SIM115 - se cierra en quitting
        self._writer = csv.writer(self._file)
        self._writer.writerow(FIELDS)
        self.environment = None
        self.prepared_users = 0
        self.spawning_complete = False
        self.steady_started = False

    def row(self, request_type: str, name: str, response_time: float, success: bool, status: str, error: str) -> None:
        self._writer.writerow([f"{time.time():.3f}", request_type, name, f"{response_time:.1f}", int(success),
                               status, error[:120]])

    def mark(self, label: str) -> None:
        self.row("MARK", label, 0.0, True, "", "")
        self._file.flush()

    def target_users(self) -> int:
        runner = self.environment.runner if self.environment else None
        return int(getattr(runner, "target_user_count", 0) or 0)

    def maybe_start_steady(self, reason: str = "steady_start") -> None:
        if self.steady_started or not self.spawning_complete:
            return
        if reason == "steady_start" and self.prepared_users < self.target_users():
            return
        self.steady_started = True
        if reason != "steady_start":
            self.mark(reason)
        self.mark("steady_start")
        gevent.spawn_later(STEADY_SECONDS, self.finish)

    def finish(self) -> None:
        self.mark("steady_end")
        if self.environment and self.environment.runner:
            self.environment.runner.quit()

    def close(self) -> None:
        self._file.flush()
        self._file.close()


RECORDER = _Recorder(LOG_PATH) if LOG_PATH else None

if RECORDER is not None:

    @events.init.add_listener
    def _on_init(environment, **_kwargs) -> None:
        RECORDER.environment = environment

    @events.request.add_listener
    def _on_request(request_type, name, response_time, response=None, exception=None, **_kwargs) -> None:
        status = str(getattr(response, "status_code", "") or "")
        RECORDER.row(request_type, name, response_time or 0.0, exception is None, status,
                     type(exception).__name__ + ": " + str(exception) if exception else "")
        if name.startswith(PREPARATION_PREFIX) and (exception is not None or name == PREPARATION_LAST_STEP):
            RECORDER.prepared_users += 1
            RECORDER.maybe_start_steady()

    @events.spawning_complete.add_listener
    def _on_spawning_complete(user_count, **_kwargs) -> None:
        if RECORDER.spawning_complete:
            return
        RECORDER.spawning_complete = True
        RECORDER.mark("spawning_complete")
        RECORDER.maybe_start_steady()
        gevent.spawn_later(READY_TIMEOUT, RECORDER.maybe_start_steady, "ready_timeout")

    @events.quitting.add_listener
    def _on_quitting(**_kwargs) -> None:
        RECORDER.close()
