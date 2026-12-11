# Paso 4: caída de una réplica con 2 réplicas y 100 usuarios

- Válido: Sí.
- Huecos de muestreo de más de 5 s: ninguno.
- Réplica tirada: `platform5e-scale-api-1`, con `kill -9` al PID 48474 desde la VM de Docker, a las 2026-12-09T20:51:47.298-05:00.
- Muerte del proceso (`FinishedAt`): 2026-12-09T20:51:50.200-05:00. Rearranque (`StartedAt`): 2026-12-09T20:51:50.579-05:00. Healthy: 2026-12-09T20:51:57.985-05:00.
- Muerte → rearranque: 0.38 s. Muerte → healthy: **7.78 s** (según Docker).
- Muerte que ve el tráfico (primer fallo de la carga): 2026-12-09T20:51:49.190-05:00, 1.01 s antes de `FinishedAt`. Desde ahí hasta healthy: **8.8 s**. Los tramos de abajo usan esta hora.
- Disponibilidad durante la caída (X = correctas ÷ peticiones de la carga): 220 ÷ 226 = **97.35%**.
- `/health` por el balanceador durante la caída (muerte → healthy): ¿siempre 200? Sí. 8 sondeos, latencia máxima 1351 ms, mayor intervalo entre envíos 1.01 s.
- `/health` por el balanceador en toda la ventana estable: ¿siempre 200? Sí. 240 sondeos, latencia máxima 1797 ms, mayor intervalo entre envíos 1.07 s.
- `RestartCount`: 0 → 1. Reinicio automático: Sí.
- Errores de nginx (`[error]`) durante la caída: 21 (detalle en `nginx-errors.txt`).

## Quién atendió durante la caída (muerte → healthy, ±1 s por la resolución del registro de nginx)

| Réplica | Respuestas | Correctas (< 500) | 502 | Reintentadas desde la otra réplica |
|---|---|---|---|---|
| platform5e-scale-api-2 | 302 | 302 | 0 | 15 |
| platform5e-scale-api-1 | 8 | 2 | 6 | 0 |

## Antes, durante y después

| Tramo | Duración (s) | Peticiones | req/s | p95 (ms) | Errores | 502 |
|---|---|---|---|---|---|---|
| antes de la caída | 62.0 | 3304 | 53.3 | 1 139 | 1 (0.03%) | 1 |
| caída (muerte → healthy) | 8.8 | 226 | 25.7 | 2 907 | 6 (2.65%) | 6 |
| después de healthy | 169.2 | 9539 | 56.37 | 1 005 | 0 (0.00%) | 0 |

## Por tramos de 5 s

| Desde (s) | req/s | p95 (ms) | Fallos | 502 | Respuestas por réplica |
|---|---|---|---|---|---|
| 0 | 55.6 | 928 | 0 | 0 | platform5e-scale-api-2: 160, platform5e-scale-api-1: 155 |
| 5 | 48.2 | 973 | 0 | 0 | platform5e-scale-api-2: 116, platform5e-scale-api-1: 113 |
| 10 | 56.8 | 1 055 | 0 | 0 | platform5e-scale-api-2: 144, platform5e-scale-api-1: 147 |
| 15 | 42.8 | 2 536 | 0 | 0 | platform5e-scale-api-2: 105, platform5e-scale-api-1: 104 |
| 20 | 54.4 | 486 | 0 | 0 | platform5e-scale-api-2: 147, platform5e-scale-api-1: 142 |
| 25 | 58.8 | 548 | 0 | 0 | platform5e-scale-api-2: 145, platform5e-scale-api-1: 152 |
| 30 | 55.6 | 633 | 0 | 0 | platform5e-scale-api-2: 146, platform5e-scale-api-1: 144 |
| 35 | 52.8 | 747 | 0 | 0 | platform5e-scale-api-2: 132, platform5e-scale-api-1: 129 |
| 40 | 56.4 | 890 | 0 | 0 | platform5e-scale-api-2: 143, platform5e-scale-api-1: 144 |
| 45 | 58.0 | 889 | 0 | 0 | platform5e-scale-api-2: 142, platform5e-scale-api-1: 155 |
| 50 | 50.2 | 1 310 | 0 | 0 | platform5e-scale-api-2: 122, platform5e-scale-api-1: 130 |
| 55 | 54.2 | 1 140 | 0 | 0 | platform5e-scale-api-2: 146, platform5e-scale-api-1: 131 |
| 60 | 27.8 | 2 763 | 6 | 6 | platform5e-scale-api-2: 128, platform5e-scale-api-1: 24 |
| 65 | 33.4 | 2 885 | 0 | 0 | platform5e-scale-api-2: 118 |
| 70 | 53.4 | 2 733 | 0 | 0 | platform5e-scale-api-2: 266, platform5e-scale-api-1: 55 |
| 75 | 61.6 | 989 | 0 | 0 | platform5e-scale-api-2: 145, platform5e-scale-api-1: 150 |
| 80 | 66.4 | 660 | 0 | 0 | platform5e-scale-api-2: 175, platform5e-scale-api-1: 180 |
| 85 | 61.2 | 394 | 0 | 0 | platform5e-scale-api-2: 154, platform5e-scale-api-1: 150 |
| 90 | 62.0 | 759 | 0 | 0 | platform5e-scale-api-2: 160, platform5e-scale-api-1: 166 |
| 95 | 57.4 | 612 | 0 | 0 | platform5e-scale-api-2: 130, platform5e-scale-api-1: 138 |
| 100 | 54.0 | 913 | 0 | 0 | platform5e-scale-api-2: 156, platform5e-scale-api-1: 146 |
| 105 | 50.4 | 1 283 | 0 | 0 | platform5e-scale-api-2: 119, platform5e-scale-api-1: 104 |
| 110 | 54.0 | 1 367 | 0 | 0 | platform5e-scale-api-2: 141, platform5e-scale-api-1: 158 |
| 115 | 58.0 | 986 | 0 | 0 | platform5e-scale-api-2: 143, platform5e-scale-api-1: 140 |
| 120 | 59.8 | 710 | 0 | 0 | platform5e-scale-api-2: 165, platform5e-scale-api-1: 162 |
| 125 | 59.0 | 678 | 0 | 0 | platform5e-scale-api-2: 135, platform5e-scale-api-1: 131 |
| 130 | 54.4 | 520 | 0 | 0 | platform5e-scale-api-2: 152, platform5e-scale-api-1: 152 |
| 135 | 62.0 | 244 | 0 | 0 | platform5e-scale-api-2: 150, platform5e-scale-api-1: 149 |
| 140 | 53.0 | 985 | 0 | 0 | platform5e-scale-api-2: 145, platform5e-scale-api-1: 139 |
| 145 | 56.0 | 1 172 | 0 | 0 | platform5e-scale-api-2: 126, platform5e-scale-api-1: 133 |
| 150 | 51.8 | 917 | 0 | 0 | platform5e-scale-api-2: 147, platform5e-scale-api-1: 150 |
| 155 | 55.8 | 832 | 0 | 0 | platform5e-scale-api-2: 135, platform5e-scale-api-1: 140 |
| 160 | 61.6 | 820 | 0 | 0 | platform5e-scale-api-2: 160, platform5e-scale-api-1: 146 |
| 165 | 52.6 | 844 | 0 | 0 | platform5e-scale-api-2: 127, platform5e-scale-api-1: 136 |
| 170 | 58.6 | 860 | 0 | 0 | platform5e-scale-api-2: 158, platform5e-scale-api-1: 150 |
| 175 | 45.6 | 1 324 | 0 | 0 | platform5e-scale-api-2: 111, platform5e-scale-api-1: 112 |
| 180 | 53.4 | 968 | 0 | 0 | platform5e-scale-api-2: 149, platform5e-scale-api-1: 158 |
| 185 | 51.4 | 1 256 | 0 | 0 | platform5e-scale-api-2: 122, platform5e-scale-api-1: 103 |
| 190 | 58.4 | 1 050 | 0 | 0 | platform5e-scale-api-2: 148, platform5e-scale-api-1: 163 |
| 195 | 53.6 | 623 | 0 | 0 | platform5e-scale-api-2: 126, platform5e-scale-api-1: 124 |
| 200 | 57.4 | 879 | 0 | 0 | platform5e-scale-api-2: 157, platform5e-scale-api-1: 158 |
| 205 | 51.4 | 1 025 | 0 | 0 | platform5e-scale-api-2: 129, platform5e-scale-api-1: 128 |
| 210 | 56.6 | 769 | 0 | 0 | platform5e-scale-api-2: 142, platform5e-scale-api-1: 144 |
| 215 | 54.8 | 1 334 | 0 | 0 | platform5e-scale-api-2: 135, platform5e-scale-api-1: 126 |
| 220 | 57.6 | 1 106 | 0 | 0 | platform5e-scale-api-2: 150, platform5e-scale-api-1: 161 |
| 225 | 52.0 | 723 | 0 | 0 | platform5e-scale-api-2: 135, platform5e-scale-api-1: 129 |
| 230 | 59.0 | 1 030 | 0 | 0 | platform5e-scale-api-2: 154, platform5e-scale-api-1: 154 |
| 235 | 54.2 | 632 | 0 | 0 | platform5e-scale-api-2: 127, platform5e-scale-api-1: 130 |

Gráfica: `caida-timeline.png`. Eventos de Docker: `docker-events.txt`. Inyección: `injections.csv`. Sondeos a /health: `health-health-raw.csv` (hora de envío y de respuesta de cada uno).
