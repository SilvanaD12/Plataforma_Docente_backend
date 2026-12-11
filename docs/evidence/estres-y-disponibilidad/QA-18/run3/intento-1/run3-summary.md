# Resumen de disponibilidad, MTTR y MTBF — QA-18

- **URL monitoreada:** `http://localhost:8080/health`
- **Ventana observada:** `2026-12-09T19:46:26-05:00` a `2026-12-09T20:04:33-05:00` (`1087.00 s` / `18.12 min`)
- **Sondeos:** `1088`
- **Fuente evaluada:** Sondeos `/health` + tasa de error por segundo de la prueba de carga
- **Criterios:** caída al primero de `2` sondeos seguidos sin `200` (o más lentos que `10 s`), o al inicio de una racha de `30 s` con más del `5 %` de errores; recuperación en el primer sondeo con `200` en menos de `1000 ms` seguido de `30 s` limpios (menos del `1 %` de errores).
- **MTTR y MTBF:** el MTTR se calcula con las caídas inyectadas. El MTBF solo con las fallas espontáneas: una caída inyectada la provoca la prueba y no dice nada de la confiabilidad del servicio.

## Métricas

| Métrica | Valor |
| :--- | :--- |
| Caídas detectadas (total / cerradas) | 3 / 3 |
| Caídas inyectadas / espontáneas | 3 / 0 |
| Tiempo total caído | 178.91 s |
| Tiempo total en servicio | 908.09 s (15.13 min) |
| Disponibilidad observada | 83.54 % |
| **MTTR** (caídas inyectadas) | **59.64 s** |
| **MTBF** (fallas espontáneas) | **0 fallas espontáneas en 18.12 min (MTBF > 18.12 min)** |

## Fallas de la prueba de carga (`*_failures.csv`)

| Tipo | Ocurrencias |
| :--- | ---: |
| Errores 5xx | 1129 |
| Conexión o *timeout* | 0 |
| 429 (límites; se cuentan aparte, no son falla) | 0 |
| Otros | 5 |

## Incidentes

| Incidente | Inicio | Fin (recuperación) | Duración (s) | Disparador | Origen | Estado |
| :---: | :--- | :--- | :---: | :--- | :--- | :--- |
| #1 | `2026-12-09T19:50:13.041-05:00` | `2026-12-09T19:52:52.960-05:00` | 159.92 | /health no respondió 200 en sondeos seguidos | inyectada | Recuperado |
| #2 | `2026-12-09T19:54:07.732-05:00` | `2026-12-09T19:54:15.732-05:00` | 8.00 | /health no respondió 200 en sondeos seguidos | inyectada | Recuperado |
| #3 | `2026-12-09T19:58:06.737-05:00` | `2026-12-09T19:58:17.732-05:00` | 10.99 | /health no respondió 200 en sondeos seguidos | inyectada | Recuperado |
