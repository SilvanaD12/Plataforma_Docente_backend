# Paso 2: escalones de carga con 1 y con 2 réplicas

- Generado: 2026-12-09 15:04:22 (hora local del host).
- Spawn rate: 2.0 usuarios/s; carga estable: 180 s por escalón, medida desde que todos los usuarios terminaron su «[preparación]».
- Las métricas excluyen «[preparación]», «[pedido completo]» y el 429 de negocio (se informan aparte).
- Criterio de conformidad: p95 ≤ 5 s y errores ≤ 5%. El primer escalón que no cumple es el punto de quiebre de esa configuración y no se sube más.

| Réplicas | Usuarios | Peticiones | req/s | p50 (ms) | p95 (ms) | p99 (ms) | Errores | Cumple | Pedido completo p95 (ms) | Host mín. disp. (MB) | Swap VM máx. (MB) | Reparto por réplica |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 25 | 2902 | 16.1 | 18 | 114 | 183 | 0 (0.00%) | Sí | 1 214 | 772 | 0 | 172.30.0.3:8000: 3149 |
| 1 | 50 | 5709 | 31.7 | 39 | 221 | 387 | 0 (0.00%) | Sí | 1 448 | 771 | 0 | 172.30.0.3:8000: 6386 |
| 1 | 100 | 9125 | 50.7 | 531 | 2 191 | 2 796 | 1 (0.01%) | Sí | 47 868 | 404 | 0 | 172.30.0.3:8000: 10988 |
| 1 | 200 | 7605 | 42.2 | 2 948 | 6 650 | 8 127 | 0 (0.00%) | **No** | 128 996 | 350 | 0 | 172.30.0.3:8000: 11902 |
| 2 | 25 | 2682 | 14.9 | 20 | 740 | 2 022 | 0 (0.00%) | Sí | 2 812 | 330 | 0 | 172.30.0.3:8000: 1497, 172.30.0.4:8000: 1419 |
| 2 | 50 | 4315 | 24.0 | 143 | 2 115 | 3 661 | 0 (0.00%) | Sí | 6 398 | 1009 | 0 | 172.30.0.3:8000: 2488, 172.30.0.4:8000: 2488 |

## Carga máxima conforme

- **1 réplica(s):** máxima conforme = 100 usuarios; punto de quiebre = 200.
- **2 réplica(s):** máxima conforme = 50 usuarios; punto de quiebre = no se alcanzó en los escalones probados.

## Detalle por escalón

### 1 réplica(s), 25 usuarios

- Carpeta: `r1-u025`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 125 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 285, fallidos 0.
- Host: disponible mín. 772 MB. VM: disponible mín. 2785 MB, swap máx. 0 MB.
  - `platform5e-scale-api-1`: CPU máx. 121 %, memoria máx. 92 MB
  - `platform5e-scale-db-1`: CPU máx. 26 %, memoria máx. 57 MB
  - `platform5e-scale-lb-1`: CPU máx. 1 %, memoria máx. 10 MB

### 1 réplica(s), 50 usuarios

- Carpeta: `r1-u050`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 250 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 564, fallidos 0.
- Host: disponible mín. 771 MB. VM: disponible mín. 2750 MB, swap máx. 0 MB.
  - `platform5e-scale-api-1`: CPU máx. 178 %, memoria máx. 97 MB
  - `platform5e-scale-db-1`: CPU máx. 41 %, memoria máx. 67 MB
  - `platform5e-scale-lb-1`: CPU máx. 3 %, memoria máx. 10 MB

### 1 réplica(s), 100 usuarios

- Carpeta: `r1-u100`.
- Ventana estable: 180 s.
- Fallos por tipo: {'5xx': 1}; 429 de negocio: 0.
- Preparación: 500 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 296, fallidos 0.
- Host: disponible mín. 404 MB. VM: disponible mín. 2673 MB, swap máx. 0 MB.
  - `platform5e-scale-api-1`: CPU máx. 318 %, memoria máx. 111 MB
  - `platform5e-scale-db-1`: CPU máx. 60 %, memoria máx. 88 MB
  - `platform5e-scale-lb-1`: CPU máx. 26 %, memoria máx. 11 MB

### 1 réplica(s), 200 usuarios

- Carpeta: `r1-u200`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 1000 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 180, fallidos 90.
- Host: disponible mín. 350 MB. VM: disponible mín. 2572 MB, swap máx. 0 MB.
  - `platform5e-scale-api-1`: CPU máx. 297 %, memoria máx. 118 MB
  - `platform5e-scale-db-1`: CPU máx. 58 %, memoria máx. 90 MB
  - `platform5e-scale-lb-1`: CPU máx. 5 %, memoria máx. 13 MB

### 2 réplica(s), 25 usuarios

- Carpeta: `r2-u025`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 125 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 260, fallidos 0.
- Host: disponible mín. 330 MB. VM: disponible mín. 2643 MB, swap máx. 0 MB.
  - `platform5e-scale-api-1`: CPU máx. 221 %, memoria máx. 96 MB
  - `platform5e-scale-api-2`: CPU máx. 185 %, memoria máx. 95 MB
  - `platform5e-scale-db-1`: CPU máx. 80 %, memoria máx. 89 MB
  - `platform5e-scale-lb-1`: CPU máx. 6 %, memoria máx. 10 MB

### 2 réplica(s), 50 usuarios

- Carpeta: `r2-u050`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 250 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 428, fallidos 0.
- Host: disponible mín. 1009 MB. VM: disponible mín. 2598 MB, swap máx. 0 MB.
  - `platform5e-scale-api-1`: CPU máx. 196 %, memoria máx. 101 MB
  - `platform5e-scale-api-2`: CPU máx. 176 %, memoria máx. 99 MB
  - `platform5e-scale-db-1`: CPU máx. 146 %, memoria máx. 110 MB
  - `platform5e-scale-lb-1`: CPU máx. 9 %, memoria máx. 10 MB

