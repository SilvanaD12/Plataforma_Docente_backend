| Escalón (Tier) | Hilos concurrentes | Peticiones totales | Duración (s) | Throughput (RPS) | Latencia Media (ms) | Latencia P50 (ms) | Latencia P95 (ms) | Latencia Máx (ms) | Errores 5xx/Timeout (%) | 429 Esperados (%) | 429 RATE_LIMIT_EXCEEDED | 429 TOO_MANY_ACTIVE_REQUESTS | 429 Sin clasificar | Estado SLA |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Tier 1** | 50 | 2 414 | 115.8 s | 20.85 req/s | 193.8 ms | 100 ms | 693 ms | 2 310 ms | 0.00 % (0) | 4.60 % (111) | 103 | 8 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 2** | 100 | 4 692 | 116.9 s | 40.12 req/s | 237.0 ms | 161 ms | 744 ms | 4 013 ms | 0.06 % (3) | 7.35 % (345) | 325 | 20 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 3** | 200 | 7 480 | 117.3 s | 63.75 req/s | 791.8 ms | 736 ms | 1 739 ms | 3 890 ms | 0.08 % (6) | 8.01 % (599) | 586 | 13 | 0 | **Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`) |
| **Tier 4** | 400 | 929 | 30.7 s | 30.21 req/s | 7569.1 ms | 7 747 ms | **15 469 ms** | 18 126 ms | 0.00 % (0) | 0.43 % (4) | 4 | 0 | 0 | **Punto de quiebre alcanzado** (`p95 > 5 s`) |
| **Tier 5** | 800 | — | — | — | — | — | — | — | — | — | — | — | — | No ejecutado (parada automática) |
