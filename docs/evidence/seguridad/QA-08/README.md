# Evidencia de Ejecución — QA-08 (Rate Limit 429, Cabeceras de Seguridad y Auditoría)

- **Fecha de corrida:** `2026-12-05`
- **Commit:** `9ea0671`

## 1. Script

- **Pruebas E2E de autenticación y seguridad:** `backend/tests/e2e/test_auth_security.py` (bloqueo `429` con `Retry-After` al 6.º intento fallido en ventana de 15 min sin enumerar correos, reserva atómica ante concurrencia y cabeceras HTTP defensivas).
- **Pruebas E2E de rate limit y tamaño de cuerpo:** `backend/tests/e2e/test_rate_limit_and_body_size.py` (respuesta `429` con `Retry-After` y código `RATE_LIMIT_EXCEEDED` en rutas costosas, junto con cabeceras de seguridad).
- **Controles HTTP y middleware:** `backend/src/platform5e/infrastructure/http/security.py` y `backend/src/platform5e/infrastructure/http/routers/accounts.py`.

## 2. Comando

Desde la raíz del repositorio con el entorno virtual activo:a

```bash
    python -m pytest backend/tests/e2e/test_auth_security.py backend/tests/e2e/test_rate_limit_and_body_size.py -v 2>&1 | Out-File -Encoding utf8 docs/evidence/seguridad/QA-08/pytest_security_output.log
```

## 3. Entorno

- **Entorno de ejecución:** Python / `pytest` en entorno del proyecto (`backend/tests/e2e/`).
- **Controles verificados:** limitación de intentos en inicio de sesión (`LoginRateLimiter`), limitación por IP (`IpRateLimitMiddleware`) y cabeceras HTTP (`X-Content-Type-Options: nosniff`, `Content-Security-Policy: frame-ancestors 'none'`, `Retry-After`).

## 4. Resultado

- **Pruebas aprobadas:** `8/8` aprobadas (`8 passed`).
- **Salida de pruebas:** Registrada en UTF-8 en `docs/evidence/seguridad/QA-08/pytest_security_output.log` tras ejecutar `test_auth_security.py` y `test_rate_limit_and_body_size.py`.
- **Comportamiento verificado:** Respuesta HTTP `429` con cabecera `Retry-After`, control atómico de intentos sin revelar existencia de correo y presencia de cabeceras de seguridad en las respuestas.

## 5. Archivos

- `README.md`: Documentación de ejecución (script, comando, entorno, resultado y archivos).
- `pytest_security_output.log`: Salida cruda en UTF-8 de la ejecución de `pytest` sobre las pruebas E2E de seguridad y rate limiting.
