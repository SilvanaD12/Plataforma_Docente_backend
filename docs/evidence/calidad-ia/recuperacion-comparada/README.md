# Comparación de recuperación · Obs. 13 (`cases_t067.json`)

Evaluación comparativa de métodos de recuperación sobre el corpus `corpus_t067` (127 fragmentos) y los 6 casos etiquetados de `cases_t067.json` (`C-01`–`C-05` puntuados con `topK=8`, y `C-06` como control de ausencia de evidencia).

## Metadatos de ejecución

- **Fecha:** `2026-12-18`
- **Modelo de embeddings (`densa`):** `gemini-embedding-001`
- **Fusión (`rrf` y `convex`):** `BM25 + densa` (`alpha = 0.5`, `rrf_k = 60`)
- **Método adicional de referencia:** `lexica_tfidf` (similitud coseno TF-IDF local)
- **Fragmentos indexados:** `127`
- **Archivo de resultados:** `results_t067.json`

## Comando ejecutado

Desde `backend/` con el entorno virtual activo y `LLM_API_KEY` exportada como `GEMINI_API_KEY`:

```powershell
python evaluation/compare_retrieval_t067.py `
  --cases evaluation/cases_t067.json `
  --corpus evaluation/corpus_t067 `
  --out ../docs/evidence/calidad-ia/recuperacion-comparada/results_t067.json
```

## Tabla de resultados (`C-01` a `C-05`, `topK = 8`)

| Método                                         |     Recall@k     |       MRR       | Doc Precision@k | C-06 (`no_evidence`) |
| :---------------------------------------------- | :--------------: | :--------------: | :--------------: | :--------------------: |
| **`bm25`**                              | **1.0000** | **1.0000** |      0.4750      |       PASS (1/1)       |
| **`densa`** (`gemini-embedding-001`)  | **1.0000** |      0.9000      | **0.6250** |       PASS (1/1)       |
| **`rrf`** (`bm25 + densa`)            | **1.0000** |      0.8667      |      0.5000      |       PASS (1/1)       |
| **`convex`** (`bm25 + densa`, α=0.5) | **1.0000** | **1.0000** |      0.5750      |       PASS (1/1)       |
| **`lexica_tfidf`** (referencia)         | **1.0000** |      0.8500      |      0.4750      |       PASS (1/1)       |

## Análisis breve

- Todos los métodos lograron **Recall@8 = 1.0000** y pasaron el control **`C-06` (`no_evidence`)**.
- **`densa` (`gemini-embedding-001`)** obtuvo la mayor **`doc_precision_at_k` (0.6250)**, recuperando más fragmentos del documento fuente correcto dentro del top-8 (p. ej., 8/8 en `C-01` y `C-05`), aunque en `C-04` ubicó el documento esperado en posición 2 (`MRR = 0.5`).
- **`convex` (`BM25 + densa`, α=0.5)** combinó lo mejor de ambos mundos: mantuvo **`MRR = 1.0000`** (primer resultado correcto en los 5 casos) y mejoró la **`doc_precision_at_k`** de `0.4750` (BM25) a **`0.5750`** (+0.1000).
- **Nota metodológica:** al evaluarse sobre 5 consultas puntuadas (`C-01`–`C-05`), una variación en un solo caso altera el MRR promedio (como ocurrió en `C-02` para `rrf` y en `C-04` para `densa` y `lexica_tfidf`).
