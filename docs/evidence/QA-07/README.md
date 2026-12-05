# Evidencia de Ejecución — QA-07 (Evaluación RAG con `pgvector` y Ragas)

- **Fecha de corrida:** `2026-11-15`
- **Commit:** `<COMMIT_QA07>`

## 1. Script

- **Recolección de muestras:** `backend/evaluation/collect_samples.py` sobre `backend/evaluation/cases_t067.json` y el corpus `backend/evaluation/corpus_t067/` (`C-01` a `C-05`).
- **Calificación con Ragas:** `backend/evaluation/run_ragas.py` (`qa07-gemini38`), evaluando `faithfulness`, `answer_relevancy` (`strictness=1`), `context_precision` y `context_recall` en modo `retrieved` (hasta 8 fragmentos recuperados por caso).

## 2. Comando

Desde `backend/` con el entorno de evaluación y `GEMINI_API_KEY` configurados:

```bash
    python evaluation/collect_samples.py --cases evaluation/cases_t067.json --corpus evaluation/corpus_t067
    python evaluation/run_ragas.py --samples evaluation/results/samples.jsonl --contexts retrieved --out evaluation/results --delay 4
```

## 3. Entorno

- **Dependencia Ragas:** `ragas==0.4.3` (`backend/evaluation/requirements.txt`).
- **Juez y embeddings:** `gemini-3.8-flash` y `gemini-embedding-001` vía endpoint compatible con OpenAI de Gemini (`https://generativelanguage.googleapis.com/v1beta/openai/`), con `RunConfig(max_workers=1, timeout=180, max_retries=5)` y `answer_relevancy_strictness=1`.
- **Recuperación:** Modo híbrido (`pgvector` HNSW + BM25) sobre `corpus_t067` (`5` muestras en etapa `explain`).

## 4. Resultado

- **Muestras evaluadas:** `5` (`contexts: "retrieved"`, `skipped: []`, `traceability_I22: "5/5"`).
- **Promedios globales:** `faithfulness = 0.9778`, `answer_relevancy = 0.8972`, `context_precision = 0.5758`, `context_recall = 0.6` (`>= 0.60`).
- **Aislamiento del distractor:** `0 / 40` fragmentos recuperados del documento distractor en los casos `C-01` a `C-05`.

## 5. Archivos

- `README.md`: Documentación de ejecución (script, comando, entorno, resultado y archivos).
- `summary.md`: Resumen analítico de resultados globales y por caso (`C-01` a `C-05`).
- `summary.json`: Salida JSON generada por `run_ragas.py` para la corrida `qa07-gemini38`.
- `scores.csv`: Puntajes por muestra y métrica generados por `run_ragas.py`.
- `ragas_output.log`: Salida cruda de consola/resumen de la ejecución de `run_ragas.py`.
