# Resumen de disponibilidad, MTTR y MTBF — QA-18

- **URL monitoreada:** `http://localhost:8080/health`
- **Ventana observada:** `2026-12-09T20:31:16-05:00` a `2026-12-09T20:49:20-05:00` (`1084.19 s` / `18.07 min`)
- **Sondeos:** `1088`
- **Fuente evaluada:** Sondeos `/health` + tasa de error por segundo de la prueba de carga
- **Criterios:** caída al primero de `2` sondeos seguidos sin `200` (o más lentos que `10 s`), o al inicio de una racha de `30 s` con más del `5 %` de errores; recuperación en el primer sondeo con `200` en menos de `1000 ms` seguido de `30 s` limpios (menos del `1 %` de errores).
- **MTTR y MTBF:** el MTTR se calcula con las caídas inyectadas. El MTBF solo con las fallas espontáneas: una caída inyectada la provoca la prueba y no dice nada de la confiabilidad del servicio.

## Métricas

| Métrica | Valor |
| :--- | :--- |
| Caídas detectadas (total / cerradas) | 3 / 3 |
| Caídas inyectadas / espontáneas | 3 / 0 |
| Tiempo total caído | 32.81 s |
| Tiempo total en servicio | 1051.38 s (17.52 min) |
| Disponibilidad con fallas inyectadas cada 4 min (no es la disponibilidad real del sistema) | 96.97 % |
| **MTTR** (caídas inyectadas) | **10.94 s** |
| **MTBF** (fallas espontáneas) | **0 fallas espontáneas en 18.07 min (MTBF > 18.07 min)** |

## Fallas de la prueba de carga (`*_failures.csv`)

| Tipo | Ocurrencias |
| :--- | ---: |
| Errores 5xx | 398 |
| Conexión o *timeout* | 1 |
| 429 (límites; se cuentan aparte, no son falla) | 0 |
| Otros | 0 |

## Incidentes

| Incidente | Inicio | Fin (recuperación) | Duración (s) | Disparador | Origen | Estado |
| :---: | :--- | :--- | :---: | :--- | :--- | :--- |
| #1 | `2026-12-09T20:34:59.594-05:00` | `2026-12-09T20:35:13.569-05:00` | 13.97 | /health no respondió 200 en sondeos seguidos | inyectada | Recuperado |
| #2 | `2026-12-09T20:38:58.513-05:00` | `2026-12-09T20:39:08.366-05:00` | 9.85 | /health no respondió 200 en sondeos seguidos | inyectada | Recuperado |
| #3 | `2026-12-09T20:42:55.554-05:00` | `2026-12-09T20:43:04.549-05:00` | 8.99 | /health no respondió 200 en sondeos seguidos | inyectada | Recuperado |
