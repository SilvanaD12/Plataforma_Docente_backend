# Paso 3: entrada de la segunda réplica con 100 usuarios

- Válido: Sí.
- Huecos de muestreo de más de 5 s: ninguno.
- Orden de escalado (`up -d --scale api=2 --no-recreate`): 2026-12-09T19:37:41.215-05:00.
- Segunda réplica healthy: 2026-12-09T19:37:51.299-05:00 (10.08 s después de la orden).
- Primera respuesta atendida por la segunda réplica (registro de nginx, resolución de 1 s): 2026-12-09T19:37:52.000-05:00 (10.8 s después de la orden).
- Réplicas: `platform5e-scale-api-1` = 172.30.0.3:8000, `platform5e-scale-api-2` = 172.30.0.5:8000.

## Antes y después

| Tramo | Duración (s) | Peticiones | req/s | p50 (ms) | p95 (ms) | Errores | 502 |
|---|---|---|---|---|---|---|---|
| antes (1 réplica) | 120.0 | 7086 | 59.05 | 379 | 1 050 | 0 (0.00%) | 0 |
| transición (orden → healthy) | 10.1 | 477 | 47.3 | 753 | 1 390 | 0 (0.00%) | 0 |
| después (2 réplicas) | 169.9 | 10077 | 59.3 | 154 | 799 | 0 (0.00%) | 0 |

## Por tramos de 20 s

| Desde (s) | req/s | p95 (ms) | Fallos | 502 | Respuestas por réplica |
|---|---|---|---|---|---|
| 0 | 52.4 | 1 272 | 0 | 0 | platform5e-scale-api-1: 1066 |
| 20 | 61.25 | 962 | 0 | 0 | platform5e-scale-api-1: 1223 |
| 40 | 60.4 | 1 013 | 0 | 0 | platform5e-scale-api-1: 1181 |
| 60 | 60.25 | 995 | 0 | 0 | platform5e-scale-api-1: 1240 |
| 80 | 63.3 | 938 | 0 | 0 | platform5e-scale-api-1: 1256 |
| 100 | 56.7 | 1 163 | 0 | 0 | platform5e-scale-api-1: 1104 |
| 120 | 57.05 | 1 330 | 0 | 0 | platform5e-scale-api-1: 850, platform5e-scale-api-2: 322 |
| 140 | 61.9 | 670 | 0 | 0 | platform5e-scale-api-1: 616, platform5e-scale-api-2: 618 |
| 160 | 59.45 | 524 | 0 | 0 | platform5e-scale-api-1: 595, platform5e-scale-api-2: 583 |
| 180 | 57.0 | 747 | 0 | 0 | platform5e-scale-api-1: 569, platform5e-scale-api-2: 577 |
| 200 | 59.05 | 606 | 0 | 0 | platform5e-scale-api-1: 596, platform5e-scale-api-2: 596 |
| 220 | 58.5 | 721 | 0 | 0 | platform5e-scale-api-1: 583, platform5e-scale-api-2: 583 |
| 240 | 55.85 | 973 | 0 | 0 | platform5e-scale-api-1: 552, platform5e-scale-api-2: 560 |
| 260 | 58.4 | 932 | 0 | 0 | platform5e-scale-api-1: 581, platform5e-scale-api-2: 583 |
| 280 | 60.45 | 874 | 0 | 0 | platform5e-scale-api-1: 590, platform5e-scale-api-2: 580 |

## Recursos (media de toda la ventana estable)

- CPU del host: 80.0 %; Locust: 12.7 %.
- Host: disponible mín. 463 MB; swap de la VM máx. 0 MB.

Gráfica: `escalado-timeline.png`. Eventos de Docker: `docker-events.txt`.
