# Paso 2: escalones de carga con 1 y con 2 réplicas

- Generado: 2026-12-09 17:26:09 (hora local del host).
- Spawn rate: 2.0 usuarios/s; carga estable: 180 s por escalón, medida desde que todos los usuarios terminaron su «[preparación]».
- Orden alternado: para cada carga, primero 1 réplica y luego 2. La tabla se ordena por configuración.
- Las métricas excluyen «[preparación]», «[pedido completo]» y el 429 de negocio (se informan aparte).
- CPU: las medias son de la ventana estable; los máximos y la memoria, de todo el escalón. La CPU de los contenedores y de Locust va en % de un núcleo (como `docker stats`); la del host, en % del total.
- Criterio de conformidad: p95 ≤ 5 s y errores ≤ 5%. El primer escalón que no cumple es el punto de quiebre de esa configuración y no se sube más.
- Validez: un escalón es **inválido** si su ventana estable tiene huecos de muestreo de más de 5 s o el host baja de 300 MB disponibles. Se informa, pero no cuenta para la carga máxima conforme.
- Línea base del host en reposo (60 s, pila detenida, 2026-12-09T16:50:55): CPU media 17 % (máx. 39 %), memoria disponible media 765 MB (mín. 543 MB).

| Réplicas | Usuarios | Válido | req/s | p95 (ms) | Errores | Cumple | CPU api-1 | CPU api-2 | CPU PostgreSQL | CPU Locust | CPU host | Host mín. disp. (MB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 25 | **No**: 2 hueco(s) de muestreo de más de 5 s (máx. 5.8 s) | 15.7 | 264 | 0.00% | Sí | 36 % | — | 9 % | 2 % | 44 % | 450 |
| 1 | 50 | Sí | 30.9 | 348 | 0.00% | Sí | 75 % | — | 19 % | 6 % | 55 % | 1474 |
| 1 | 100 | **No**: 2 hueco(s) de muestreo de más de 5 s (máx. 5.7 s) | 51.5 | 2 379 | 0.00% | Sí | 132 % | — | 32 % | 16 % | 76 % | 1270 |
| 1 | 200 | **No**: 1 hueco(s) de muestreo de más de 5 s (máx. 5.5 s) | 62.3 | 3 277 | 0.00% | Sí | 132 % | — | 23 % | 15 % | 73 % | 1047 |
| 2 | 25 | Sí | 16.0 | 108 | 0.00% | Sí | 20 % | 22 % | 9 % | 2 % | 42 % | 1050 |
| 2 | 50 | Sí | 31.5 | 357 | 0.00% | Sí | 43 % | 42 % | 20 % | 7 % | 57 % | 1484 |
| 2 | 100 | Sí | 58.0 | 728 | 0.00% | Sí | 100 % | 95 % | 54 % | 13 % | 86 % | 1283 |
| 2 | 200 | Sí | 84.8 | 2 451 | 0.00% | Sí | 105 % | 104 % | 50 % | 20 % | 90 % | 1046 |

| Réplicas | Usuarios | Peticiones | p50 (ms) | p99 (ms) | Fallos | Pedido completo p95 (ms) | Swap VM máx. (MB) | Conexiones PostgreSQL máx. | Reparto por réplica |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 25 | 2823 | 20 | 1 592 | 0 | 2 418 | 0 | 14 | 172.30.0.3:8000: 3071 |
| 1 | 50 | 5555 | 40 | 1 745 | 0 | 2 338 | 0 | 15 | 172.30.0.3:8000: 6215 |
| 1 | 100 | 9276 | 441 | 3 091 | 0 | 37 047 | 0 | 15 | 172.30.0.3:8000: 11139 |
| 1 | 200 | 11211 | 1 968 | 5 470 | 0 | 117 489 | 0 | 15 | 172.30.0.3:8000: 16028 |
| 2 | 25 | 2888 | 16 | 376 | 0 | 1 198 | 0 | 10 | 172.30.0.3:8000: 1566, 172.30.0.4:8000: 1565 |
| 2 | 50 | 5675 | 27 | 1 699 | 0 | 1 445 | 0 | 24 | 172.30.0.3:8000: 3172, 172.30.0.4:8000: 3172 |
| 2 | 100 | 10435 | 155 | 1 143 | 0 | 3 870 | 0 | 29 | 172.30.0.3:8000: 6232, 172.30.0.4:8000: 6233 |
| 2 | 200 | 15269 | 1 130 | 3 253 | 0 | 107 149 | 0 | 30 | 172.30.0.3:8000: 10514, 172.30.0.4:8000: 10514 |

## Carga máxima conforme (solo escalones válidos)

- **1 réplica(s):** máxima conforme = 50 usuarios; punto de quiebre = no se alcanzó en los escalones probados.
- **2 réplica(s):** máxima conforme = 200 usuarios; punto de quiebre = no se alcanzó en los escalones probados.

## Conclusión aceptada (2026-12-09; comparación válida y exploratoria separadas el 2026-12-11)

> Nota agregada después de la corrida. Las tablas de arriba son las que generó el script y no se cambiaron.

- **Carga máxima medida:** 200 usuarios con 2 réplicas, sin punto de quiebre.
- **Carga máxima conforme válida con 1 réplica:** 50 usuarios.
- **Escalones inválidos:** los escalones de 1 réplica con 25, 100 y 200 usuarios se marcaron inválidos. Su ventana
  estable tuvo huecos de muestreo de 5,5 a 5,8 s (el límite es 5 s). Se dejan en las tablas con sus valores y el motivo:
  - cumplen el criterio de p95 y de errores;
  - no cuentan para la carga máxima conforme.
- **Comparación válida de 1 y 2 réplicas:** solo con **50 usuarios**, la única carga en la que los dos escalones son
  válidos. No hay diferencia apreciable: 30,9 frente a 31,5 req/s y p95 de 348 frente a 357 ms.
- **Comparación exploratoria:** 25, 100 y 200 usuarios, porque el escalón de 1 réplica es inválido (huecos de 5,8, 5,7
  y 5,5 s). Resultados exploratorios con 2 réplicas frente a 1, que no se presentan como resultado válido:
  - 25 usuarios: 16,0 frente a 15,7 req/s; p95 de 108 frente a 264 ms;
  - 100 usuarios: +13 % de req/s (58,0 frente a 51,5) y −69 % de p95 (728 frente a 2 379 ms);
  - 200 usuarios: +36 % de req/s (84,8 frente a 62,3) y −25 % de p95 (2 451 frente a 3 277 ms).
- **Evidencia válida de la mejora con 2 réplicas:** el paso 3 (válido, sin huecos). En la misma corrida, con
  100 usuarios, al entrar la segunda réplica el p50 bajó de 379 a 154 ms y el p95 de 1 050 a 799 ms
  ([`../paso3/resultados-paso3.md`](../paso3/resultados-paso3.md)).
- **Gráfica:** [`comparacion.png`](comparacion.png) se volvió a dibujar el 2026-12-11 desde `results.json`, con los
  escalones inválidos en tramo discontinuo y la etiqueta «inválido». Los datos no cambiaron.
- **No se repitieron.** Cerca de cada hueco, el p95 fue más alto que el del escalón completo:

  | Escalón | p95 cerca del hueco | p95 del escalón |
  |---|---|---|
  | 1 réplica, 25 usuarios | 529 ms | 264 ms |
  | 1 réplica, 100 usuarios | 3 384 ms | 2 379 ms |
  | 1 réplica, 200 usuarios | 5 300 ms | 3 277 ms |

  Así que el host sí se trabó un momento, y el criterio de validez no se cambió después de ver los datos. Con el
  muestreo ampliado, el intervalo mediano entre muestras fue de unos 3 s.
- **`run3`:** usa el 70 % de 50 usuarios, unos **35 usuarios con 1 réplica**.

### Limitación: pedidos de generación

Los pedidos de generación de punta a punta («[pedido completo] creado→final») no entran en el criterio de p95, pero
con 200 usuarios su p95 llega a **107 s con 2 réplicas y 117 s con 1 réplica**. Está cerca del límite de espera de
120 s de Locust (`LOCUST_REQUEST_TIMEOUT`). Con más carga, esos pedidos empezarían a contarse como fallidos por tiempo
de espera aunque la API siga respondiendo.

## Detalle por escalón

### 1 réplica(s), 25 usuarios

- Carpeta: `r1-u025`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 125 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 271, fallidos 0.
- Host: disponible mín. 450 MB. VM: disponible mín. 2742 MB, swap máx. 0 MB.
- CPU del host (% del total de 4 hilos): media 44 %.
  - `locust (host)`: CPU media 2 %, máx. 9 %, memoria máx. 64 MB
  - `platform5e-scale-api-1`: CPU media 36 %, máx. 246 %, memoria máx. 99 MB
  - `platform5e-scale-db-1`: CPU media 9 %, máx. 63 %, memoria máx. 60 MB
  - `platform5e-scale-lb-1`: CPU media 1 %, máx. 3 %, memoria máx. 10 MB
- Conexiones a PostgreSQL, máximo por cliente: 172.30.0.3: 14, total: 14 (max_connections = 100).

### 1 réplica(s), 50 usuarios

- Carpeta: `r1-u050`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 250 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 545, fallidos 0.
- Host: disponible mín. 1474 MB. VM: disponible mín. 2696 MB, swap máx. 0 MB.
- CPU del host (% del total de 4 hilos): media 55 %.
  - `locust (host)`: CPU media 6 %, máx. 26 %, memoria máx. 66 MB
  - `platform5e-scale-api-1`: CPU media 75 %, máx. 207 %, memoria máx. 99 MB
  - `platform5e-scale-db-1`: CPU media 19 %, máx. 81 %, memoria máx. 69 MB
  - `platform5e-scale-lb-1`: CPU media 2 %, máx. 19 %, memoria máx. 11 MB
- Conexiones a PostgreSQL, máximo por cliente: 172.30.0.3: 15, local: 1, total: 15 (max_connections = 100).

### 1 réplica(s), 100 usuarios

- Carpeta: `r1-u100`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 500 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 339, fallidos 0.
- Host: disponible mín. 1270 MB. VM: disponible mín. 2636 MB, swap máx. 0 MB.
- CPU del host (% del total de 4 hilos): media 76 %.
  - `locust (host)`: CPU media 16 %, máx. 34 %, memoria máx. 80 MB
  - `platform5e-scale-api-1`: CPU media 132 %, máx. 184 %, memoria máx. 110 MB
  - `platform5e-scale-db-1`: CPU media 32 %, máx. 52 %, memoria máx. 85 MB
  - `platform5e-scale-lb-1`: CPU media 3 %, máx. 19 %, memoria máx. 11 MB
- Conexiones a PostgreSQL, máximo por cliente: 172.30.0.3: 15, total: 15 (max_connections = 100).

### 1 réplica(s), 200 usuarios

- Carpeta: `r1-u200`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 1000 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 218, fallidos 0.
- Host: disponible mín. 1047 MB. VM: disponible mín. 2524 MB, swap máx. 0 MB.
- CPU del host (% del total de 4 hilos): media 73 %.
  - `locust (host)`: CPU media 15 %, máx. 39 %, memoria máx. 95 MB
  - `platform5e-scale-api-1`: CPU media 132 %, máx. 223 %, memoria máx. 118 MB
  - `platform5e-scale-db-1`: CPU media 23 %, máx. 57 %, memoria máx. 90 MB
  - `platform5e-scale-lb-1`: CPU media 3 %, máx. 12 %, memoria máx. 13 MB
- Conexiones a PostgreSQL, máximo por cliente: 172.30.0.3: 15, total: 15 (max_connections = 100).

### 2 réplica(s), 25 usuarios

- Carpeta: `r2-u025`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 125 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 278, fallidos 0.
- Host: disponible mín. 1050 MB. VM: disponible mín. 2649 MB, swap máx. 0 MB.
- CPU del host (% del total de 4 hilos): media 42 %.
  - `locust (host)`: CPU media 2 %, máx. 11 %, memoria máx. 65 MB
  - `platform5e-scale-api-1`: CPU media 20 %, máx. 68 %, memoria máx. 92 MB
  - `platform5e-scale-api-2`: CPU media 22 %, máx. 104 %, memoria máx. 92 MB
  - `platform5e-scale-db-1`: CPU media 9 %, máx. 24 %, memoria máx. 75 MB
  - `platform5e-scale-lb-1`: CPU media 1 %, máx. 1 %, memoria máx. 10 MB
- Conexiones a PostgreSQL, máximo por cliente: 172.30.0.3: 5, 172.30.0.4: 5, total: 10 (max_connections = 100).

### 2 réplica(s), 50 usuarios

- Carpeta: `r2-u050`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 250 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 600, fallidos 0.
- Host: disponible mín. 1484 MB. VM: disponible mín. 2584 MB, swap máx. 0 MB.
- CPU del host (% del total de 4 hilos): media 57 %.
  - `locust (host)`: CPU media 7 %, máx. 25 %, memoria máx. 67 MB
  - `platform5e-scale-api-1`: CPU media 43 %, máx. 137 %, memoria máx. 96 MB
  - `platform5e-scale-api-2`: CPU media 42 %, máx. 120 %, memoria máx. 97 MB
  - `platform5e-scale-db-1`: CPU media 20 %, máx. 65 %, memoria máx. 82 MB
  - `platform5e-scale-lb-1`: CPU media 2 %, máx. 9 %, memoria máx. 10 MB
- Conexiones a PostgreSQL, máximo por cliente: 172.30.0.3: 15, 172.30.0.4: 9, total: 24 (max_connections = 100).

### 2 réplica(s), 100 usuarios

- Carpeta: `r2-u100`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 500 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 1001, fallidos 0.
- Host: disponible mín. 1283 MB. VM: disponible mín. 2528 MB, swap máx. 0 MB.
- CPU del host (% del total de 4 hilos): media 86 %.
  - `locust (host)`: CPU media 13 %, máx. 30 %, memoria máx. 70 MB
  - `platform5e-scale-api-1`: CPU media 100 %, máx. 167 %, memoria máx. 103 MB
  - `platform5e-scale-api-2`: CPU media 95 %, máx. 157 %, memoria máx. 102 MB
  - `platform5e-scale-db-1`: CPU media 54 %, máx. 78 %, memoria máx. 110 MB
  - `platform5e-scale-lb-1`: CPU media 3 %, máx. 18 %, memoria máx. 11 MB
- Conexiones a PostgreSQL, máximo por cliente: 172.30.0.3: 14, 172.30.0.4: 15, local: 1, total: 29 (max_connections = 100).

### 2 réplica(s), 200 usuarios

- Carpeta: `r2-u200`.
- Ventana estable: 180 s.
- Fallos por tipo: ninguno; 429 de negocio: 0.
- Preparación: 1000 peticiones, 0 fallidas (excluidas de las métricas).
- Pedido completo: 409, fallidos 0.
- Host: disponible mín. 1046 MB. VM: disponible mín. 2359 MB, swap máx. 0 MB.
- CPU del host (% del total de 4 hilos): media 90 %.
  - `locust (host)`: CPU media 20 %, máx. 32 %, memoria máx. 92 MB
  - `platform5e-scale-api-1`: CPU media 105 %, máx. 150 %, memoria máx. 111 MB
  - `platform5e-scale-api-2`: CPU media 104 %, máx. 171 %, memoria máx. 98 MB
  - `platform5e-scale-db-1`: CPU media 50 %, máx. 81 %, memoria máx. 128 MB
  - `platform5e-scale-lb-1`: CPU media 4 %, máx. 16 %, memoria máx. 13 MB
- Conexiones a PostgreSQL, máximo por cliente: 172.30.0.3: 15, 172.30.0.4: 15, total: 30 (max_connections = 100).

