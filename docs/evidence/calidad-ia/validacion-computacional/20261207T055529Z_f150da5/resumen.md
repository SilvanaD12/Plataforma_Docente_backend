# Validación computacional · resumen

- **Fecha (UTC):** 2026-12-07 05:55
- **Carpeta de evidencia:** `/content/evidencia/20261207T055529Z_f150da5`
- **Repositorio:** https://github.com/SilvanaD12/Plataforma_Docente_backend.git · `main`
- **Commit:** `f150da526d46461ad5e131b0566923cfeb99d602` · verificado
- **Entorno:** Google Colab

## Versiones

- python: 3.13.16
- sistema: Linux-6.6.159+-x86_64-with-glibc2.39
- platform5e: 0.2.0
- fastapi: 0.141.1
- pydantic: 2.14.4
- sqlalchemy: 2.1.9
- httpx: 0.28.1
- uvicorn: 0.54.0
- pytest: 8.4.2
- numpy: 2.4.6
- scipy: 1.16.3
- pypdf: 7.3.0
- python-pptx: 1.0.2

## Resultado por validación

| Validación | Estado | Detalle |
| --- | --- | --- |
| 1. Preparación | lista | ZIP subido; commit f150da526d46 (verificado); Python 3.13.16 |
| 2. Pruebas automáticas | NO cumple | 2065 aprobadas, 1 fallidas, 1 omitidas |
| 3. QA-05 rechazo sin evidencia | cumple | 24 de 24 pruebas aprobadas (incluye C-06 de punta a punta) |
| 4. Recuperación BM25 | cumple | 0 fragmentos del distractor en 40 recuperados; documento fuente presente en 5 de 5 casos |
| 5. T020 latencia del plan | cumple | p50 202.1 ms, p95 234.8 ms, máximo 418.0 ms (20 de 20 planes) |
| 6. GEN-P4 Mann–Whitney | reproduce | U = 42, p unilateral = 0.020, p bilateral = 0.040, r biserial = 0.68 (z/√N = 0.54) |
| 7. Gemini (opcional) | omitida | sin GEMINI_API_KEY |

Las celdas 2 a 6 no usan ninguna API. La 7 usa Gemini con `LLM_TEMPERATURE=0` y solo corre con `GEMINI_API_KEY`.
