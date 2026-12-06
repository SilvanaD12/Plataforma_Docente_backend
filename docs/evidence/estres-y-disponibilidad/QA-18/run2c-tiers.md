| Escalón (Tier) | Hilos concurrentes | Peticiones totales | Duración (s) | Throughput (RPS) | Latencia Media (ms) | Latencia P50 (ms) | Latencia P95 (ms) | Latencia Máx (ms) | Errores 5xx/Timeout (%) | 429 Esperados (%) | 429 RATE_LIMIT_EXCEEDED | 429 TOO_MANY_ACTIVE_REQUESTS | 429 Sin clasificar | Estado SLA |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Tier 1** | 50 | 2 286 | 114.6 s | 19.95 req/s | 288.3 ms | 120 ms | 1 249 ms | 9 349 ms | 0.00 % (0) | 3.89 % (89) | 0 | 89 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 2** | 100 | 4 287 | 117.4 s | 36.52 req/s | 458.5 ms | 276 ms | 1 669 ms | 4 900 ms | 0.02 % (1) | 4.95 % (212) | 0 | 212 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 3** | 200 | 5 652 | 117.4 s | 48.15 req/s | 1730.4 ms | 1 668 ms | 3 398 ms | 6 399 ms | 0.05 % (3) | 4.09 % (231) | 0 | 231 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 4** | 400 | 933 | 30.5 s | 30.60 req/s | 8154.5 ms | 8 256 ms | **17 913 ms** | 19 444 ms | 0.00 % (0) | 1.29 % (12) | 0 | 12 | 0 | **Punto de quiebre alcanzado** (`p95 > 5 s`) |
| **Tier 5** | 800 | — | — | — | — | — | — | — | — | — | — | — | — | No ejecutado (parada automática) |
