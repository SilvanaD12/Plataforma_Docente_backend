# Paso 4: caída de una réplica con 2 réplicas y 100 usuarios

- Válido: Sí.
- Huecos de muestreo de más de 5 s: 2026-12-09T19:43:06.100-05:00 (5.4 s, durante una caída inyectada: esperado).
- Réplica tirada: `platform5e-scale-api-1`, con `kill -9` al PID 62010 desde la VM de Docker, a las 2026-12-09T19:43:02.597-05:00.
- Muerte del proceso (`FinishedAt`): 2026-12-09T19:43:08.147-05:00. Rearranque (`StartedAt`): 2026-12-09T19:43:08.721-05:00. Healthy: 2026-12-09T19:43:23.784-05:00.
- Muerte → rearranque: 0.57 s. Muerte → healthy: **15.64 s**.
- `RestartCount`: 0 → 1. Reinicio automático: Sí.
- Errores de nginx (`[error]`) durante la caída: 1 (detalle en `nginx-errors.txt`).

## Quién atendió durante la caída (muerte → healthy, ±1 s por la resolución del registro de nginx)

| Réplica | Respuestas | Correctas (< 500) | 502 | Reintentadas desde la otra réplica |
|---|---|---|---|---|
| platform5e-scale-api-1 | 136 | 136 | 0 | 0 |
| platform5e-scale-api-2 | 488 | 488 | 0 | 33 |

## Antes, durante y después

| Tramo | Duración (s) | Peticiones | req/s | p95 (ms) | Errores | 502 |
|---|---|---|---|---|---|---|
| antes de la caída | 65.7 | 3144 | 47.87 | 2 209 | 12 (0.38%) | 12 |
| caída (muerte → healthy) | 15.6 | 526 | 33.64 | 5 562 | 0 (0.00%) | 0 |
| después de healthy | 158.7 | 9000 | 56.72 | 1 119 | 0 (0.00%) | 0 |

## Por tramos de 5 s

| Desde (s) | req/s | p95 (ms) | Fallos | 502 | Respuestas por réplica |
|---|---|---|---|---|---|
| 0 | 64.2 | 385 | 0 | 0 | platform5e-scale-api-1: 153, platform5e-scale-api-2: 160 |
| 5 | 47.8 | 582 | 0 | 0 | platform5e-scale-api-1: 104, platform5e-scale-api-2: 106 |
| 10 | 52.2 | 2 285 | 0 | 0 | platform5e-scale-api-1: 148, platform5e-scale-api-2: 142 |
| 15 | 57.8 | 212 | 0 | 0 | platform5e-scale-api-1: 147, platform5e-scale-api-2: 145 |
| 20 | 57.6 | 352 | 0 | 0 | platform5e-scale-api-1: 141, platform5e-scale-api-2: 148 |
| 25 | 57.8 | 646 | 0 | 0 | platform5e-scale-api-1: 149, platform5e-scale-api-2: 141 |
| 30 | 62.2 | 404 | 0 | 0 | platform5e-scale-api-1: 154, platform5e-scale-api-2: 158 |
| 35 | 53.6 | 899 | 0 | 0 | platform5e-scale-api-1: 124, platform5e-scale-api-2: 122 |
| 40 | 43.2 | 1 425 | 0 | 0 | platform5e-scale-api-1: 118, platform5e-scale-api-2: 104 |
| 45 | 24.2 | 3 574 | 0 | 0 | platform5e-scale-api-1: 70, platform5e-scale-api-2: 69 |
| 50 | 44.4 | 3 281 | 0 | 0 | platform5e-scale-api-1: 99, platform5e-scale-api-2: 110 |
| 55 | 39.2 | 2 423 | 0 | 0 | platform5e-scale-api-1: 88, platform5e-scale-api-2: 90 |
| 60 | 20.4 | 3 094 | 12 | 12 | platform5e-scale-api-1: 46, platform5e-scale-api-2: 65 |
| 65 | 17.0 | 7 672 | 0 | 0 | platform5e-scale-api-2: 107 |
| 70 | 43.8 | 4 148 | 0 | 0 | platform5e-scale-api-2: 203 |
| 75 | 36.2 | 2 494 | 0 | 0 | platform5e-scale-api-1: 71, platform5e-scale-api-2: 101 |
| 80 | 56.2 | 2 599 | 0 | 0 | platform5e-scale-api-1: 149, platform5e-scale-api-2: 165 |
| 85 | 62.4 | 638 | 0 | 0 | platform5e-scale-api-1: 157, platform5e-scale-api-2: 134 |
| 90 | 65.0 | 818 | 0 | 0 | platform5e-scale-api-1: 157, platform5e-scale-api-2: 166 |
| 95 | 54.2 | 1 997 | 0 | 0 | platform5e-scale-api-1: 129, platform5e-scale-api-2: 146 |
| 100 | 66.0 | 573 | 0 | 0 | platform5e-scale-api-1: 172, platform5e-scale-api-2: 161 |
| 105 | 58.8 | 1 026 | 0 | 0 | platform5e-scale-api-1: 140, platform5e-scale-api-2: 145 |
| 110 | 47.0 | 1 718 | 0 | 0 | platform5e-scale-api-1: 129, platform5e-scale-api-2: 109 |
| 115 | 53.0 | 1 410 | 0 | 0 | platform5e-scale-api-1: 117, platform5e-scale-api-2: 137 |
| 120 | 57.0 | 1 310 | 0 | 0 | platform5e-scale-api-1: 139, platform5e-scale-api-2: 152 |
| 125 | 44.4 | 1 859 | 0 | 0 | platform5e-scale-api-1: 127, platform5e-scale-api-2: 114 |
| 130 | 58.4 | 1 568 | 0 | 0 | platform5e-scale-api-1: 137, platform5e-scale-api-2: 138 |
| 135 | 55.0 | 873 | 0 | 0 | platform5e-scale-api-1: 138, platform5e-scale-api-2: 140 |
| 140 | 61.4 | 600 | 0 | 0 | platform5e-scale-api-1: 158, platform5e-scale-api-2: 153 |
| 145 | 53.8 | 960 | 0 | 0 | platform5e-scale-api-1: 138, platform5e-scale-api-2: 131 |
| 150 | 64.0 | 559 | 0 | 0 | platform5e-scale-api-1: 157, platform5e-scale-api-2: 169 |
| 155 | 55.8 | 491 | 0 | 0 | platform5e-scale-api-1: 141, platform5e-scale-api-2: 129 |
| 160 | 61.0 | 646 | 0 | 0 | platform5e-scale-api-1: 144, platform5e-scale-api-2: 156 |
| 165 | 52.2 | 1 131 | 0 | 0 | platform5e-scale-api-1: 137, platform5e-scale-api-2: 140 |
| 170 | 56.8 | 579 | 0 | 0 | platform5e-scale-api-1: 128, platform5e-scale-api-2: 123 |
| 175 | 50.0 | 1 306 | 0 | 0 | platform5e-scale-api-1: 135, platform5e-scale-api-2: 143 |
| 180 | 61.0 | 705 | 0 | 0 | platform5e-scale-api-1: 154, platform5e-scale-api-2: 146 |
| 185 | 54.8 | 470 | 0 | 0 | platform5e-scale-api-1: 146, platform5e-scale-api-2: 142 |
| 190 | 59.6 | 710 | 0 | 0 | platform5e-scale-api-1: 138, platform5e-scale-api-2: 144 |
| 195 | 52.8 | 754 | 0 | 0 | platform5e-scale-api-1: 140, platform5e-scale-api-2: 143 |
| 200 | 58.6 | 897 | 0 | 0 | platform5e-scale-api-1: 149, platform5e-scale-api-2: 141 |
| 205 | 54.8 | 983 | 0 | 0 | platform5e-scale-api-1: 127, platform5e-scale-api-2: 130 |
| 210 | 59.0 | 459 | 0 | 0 | platform5e-scale-api-1: 149, platform5e-scale-api-2: 156 |
| 215 | 55.6 | 690 | 0 | 0 | platform5e-scale-api-1: 133, platform5e-scale-api-2: 129 |
| 220 | 59.8 | 724 | 0 | 0 | platform5e-scale-api-1: 153, platform5e-scale-api-2: 152 |
| 225 | 56.0 | 243 | 0 | 0 | platform5e-scale-api-1: 140, platform5e-scale-api-2: 139 |
| 230 | 58.0 | 409 | 0 | 0 | platform5e-scale-api-1: 152, platform5e-scale-api-2: 154 |
| 235 | 50.0 | 1 298 | 0 | 0 | platform5e-scale-api-1: 113, platform5e-scale-api-2: 113 |

Gráfica: `caida-timeline.png`. Eventos de Docker: `docker-events.txt`. Inyección: `injections.csv`.
