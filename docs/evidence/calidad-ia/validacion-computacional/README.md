# Validación computacional reproducible (Google Colab)

Evidencia de la ejecución del notebook [`notebooks/validacion_computacional.ipynb`](../../../../notebooks/validacion_computacional.ipynb) en Google Colab sobre el commit de entrega. El notebook repite, sin consumir la API de Gemini, las pruebas automáticas del backend, QA-05, la recuperación con BM25, la latencia del plan (T020) y la prueba de Mann–Whitney de GEN-P4. Cómo correrlo: [`notebooks/README.md`](../../../../notebooks/README.md).

## Corrida

| Campo | Valor |
| :--- | :--- |
| Fecha | 2026-12-07 05:55 UTC |
| Commit | `f150da526d46461ad5e131b0566923cfeb99d602` (`main`, merge del PR #99), **verificado** contra `COMMIT_ESPERADO` |
| Origen del código | ZIP del commit descargado de GitHub; el notebook comprobó el SHA guardado en el ZIP |
| Entorno | Google Colab, Python 3.13.16, Linux x86_64 |
| Gemini | Sin `GEMINI_API_KEY`: la celda 7 se omitió y no se consumieron créditos |
| Carpeta | [`20261207T055529Z_f150da5/`](20261207T055529Z_f150da5/), tal como la generó el notebook (resumen, salida de cada celda, informes JUnit y CSV) |

## Resultados

| Validación | Estado | Detalle |
| :--- | :--- | :--- |
| 1. Preparación | lista | Commit `f150da5` verificado |
| 2. Pruebas automáticas | 2065 de 2066 | 2065 aprobadas, 1 fallida y 1 omitida (ver abajo) |
| 3. QA-05 rechazo sin evidencia | cumple | 24 de 24, incluido C-06 de punta a punta |
| 4. Recuperación BM25 | cumple | 0 fragmentos del distractor en 40; documento fuente presente en 5 de 5 casos |
| 5. T020 latencia del plan | cumple | p50 202,1 ms, p95 234,8 ms, máximo 418,0 ms (20 de 20 planes; umbral p95 < 1 s) |
| 6. GEN-P4 Mann–Whitney | reproduce | U = 42, p = 0,020 unilateral (0,040 bilateral), r biserial por rangos = 0,68 |
| 7. Gemini (opcional) | omitida | Sin `GEMINI_API_KEY` |

Pruebas por suite:

| Suite | Pruebas | Aprobadas | Fallidas | Omitidas |
| :--- | ---: | ---: | ---: | ---: |
| Unitarias | 1462 | 1461 | 0 | 1 |
| Integración | 139 | 138 | 1 | 0 |
| Arquitectura | 346 | 346 | 0 | 0 |
| E2E (SQLite) | 120 | 120 | 0 | 0 |

El estado de la celda 2 en `resumen.md` dice «NO cumple» porque el notebook marca así cualquier prueba fallida. Las dos excepciones se explican a continuación.

### La prueba fallida: versión de FastAPI de Colab

`tests/integration/test_openapi_documentation.py::test_versioned_openapi_is_up_to_date` compara el contrato que genera la aplicación con `docs/api/openapi.json`. En esta corrida, el entorno quedó con **FastAPI 0.141.1**, la versión que Colab trae preinstalada (se ve en `resumen.md`, sección «Versiones»). `docs/api/openapi.json` se generó con FastAPI 0.165, que agrega `"format": "binary"` al campo de subida de archivos; con 0.141.1 esa línea no aparece y la comparación falla.

- No es un fallo del sistema: el contrato no cambió y no hay ninguna otra diferencia.
- Con FastAPI 0.165 la misma prueba pasa, como en el CI del repositorio, que instala en un entorno nuevo. En un entorno con las dependencias actualizadas, la suite completa da 2066 aprobadas, 1 omitida y 0 fallidas.
- La celda 1 instala con `--upgrade --upgrade-strategy eager` (PR #99) para tomar las mismas versiones que el CI, pero en esta corrida Colab mantuvo FastAPI 0.141.1. La instalación corre en modo silencioso (`-q`), así que su salida (`01_pip_install.txt`) está vacía y no muestra por qué no se actualizó.

### La prueba omitida

`tests/unit/test_run_ragas.py::test_the_judge_embeddings_send_raw_text_to_the_gemini_endpoint` necesita `langchain_openai`, que solo se instala en la celda 7 (Gemini). Como esa celda se omitió, la omisión es la esperada.

## Corridas anteriores

Antes de esta corrida, el notebook se ejecutó dos veces en Colab y cada una dejó un ajuste en el repositorio:

| Commit | Resultado | Causa | Ajuste |
| :--- | :--- | :--- | :--- |
| `41bd513` | 344 aprobadas y 72 errores de recolección | Colab trae una librería con un paquete `tests` que tapaba el de `backend/tests` | PR #98: `backend/tests` pasó a ser un paquete regular |
| `0d85332` | 2065 aprobadas, 1 fallida y 1 omitida | FastAPI 0.141.1 preinstalado | PR #99: instalación con `--upgrade-strategy eager` |

En las tres corridas, BM25 dio 0 fragmentos del distractor en 40, T020 cumplió el umbral (p95 entre 235 y 393 ms) y la prueba de Mann–Whitney reprodujo U = 42 y p = 0,020.
