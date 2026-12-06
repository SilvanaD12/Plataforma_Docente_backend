# Desglose por endpoint (run2)

| Endpoint | Muestras | Errores 5xx/Timeout (%) | 429 Total (%) | 429 RATE_LIMIT_EXCEEDED | 429 TOO_MANY_ACTIVE_REQUESTS | 429 Sin clasificar |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `GET /api/v1/courses` | 4 289 | 0.02 % (1) | 0.00 % (0) | 0 | 0 | 0 |
| `GET /api/v1/documents/search` | 2 916 | 0.17 % (5) | 0.00 % (0) | 0 | 0 | 0 |
| `GET /api/v1/generation-requests/{id}` | 324 | 0.00 % (0) | 0.00 % (0) | 0 | 0 | 0 |
| `GET /health` | 5 837 | 0.05 % (3) | 0.00 % (0) | 0 | 0 | 0 |
| `POST /api/v1/generation-requests` | 1 399 | 0.00 % (0) | 75.70 % (1059) | 1018 | 41 | 0 |
| `POST /api/v1/sessions` | 750 | 0.00 % (0) | 0.00 % (0) | 0 | 0 | 0 |
| **Total Global** | **15 515** | **0.06 % (9)** | **6.83 % (1059)** | **1018** | **41** | **0** |
