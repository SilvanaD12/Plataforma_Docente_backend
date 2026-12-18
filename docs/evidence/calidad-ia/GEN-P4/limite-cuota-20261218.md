# Límite de cuota de la API de Gemini (17 y 18/12/2026)

- **Qué se intentó:** las corridas de GEN-P4 v6 con plan (intentos 1 a 18) y el recálculo de GEN-P4 v6 con embeddings y fidelidad con plan (`--recompute --faithfulness`). La fidelidad con plan no llegó a calificarse porque el recálculo se detuvo antes, en los embeddings. QA-06 y QA-17 con el modelo real no se intentaron: con la cuota agotada no había margen para correrlos.
- **Comandos:**
  - Corridas con plan: `measure_duplication.py --mode plan --runs 1 --quantity 2 --similarity lexical` (un intento a la vez, cada 90 s; ver `v6-plan-intentos/registro.json`).
  - Recálculo: `measure_duplication.py --recompute --from v6-gemini-baseline-gen.json --similarity embeddings --threshold 0.885 --sentence-threshold 0.865 --faithfulness --judge-concurrency 1` (también con lotes de 20 textos y 15 s de pausa, con una modificación local que no se incluyó en el repositorio).
- **Modelos:** `gemini-3.5-flash-lite` (generación), `gemini-embedding-001` (embeddings), `gemini-3.8-flash` (juez de Ragas).
- **Horario de los intentos (hora de Lima):**
  - 18/12/2026, de 00:33 a 00:46: intentos 11 a 18 de la tanda con plan.
  - 18/12/2026, antes de las 02:31: recálculo con embeddings y consulta directa a la API.
- **Errores:**
  - Intentos 11 a 18 (64 pasos: 62 cayeron al respaldo por 429, 1 por tiempo de espera y 1 lo redactó el modelo; los 8 planes los hizo el planificador por reglas; ver v6-plan-intentos/intento-11.json a intento-18.json):
    `Gemini · gemini-3.5-flash-lite no respondió (límite de uso de Gemini alcanzado (429). Espera un minuto.). Se usó el generador por reglas.`
  - Recálculo (salida de la terminal):
    `Embeddings: límite de uso (429); espero 65 s (intento 9 de 10)`
    `AIProviderError: límite de uso de Gemini alcanzado en los embeddings (429).`
  - Respuesta de la API a una solicitud directa de 20 embeddings:
    `"code": 429, "status": "RESOURCE_EXHAUSTED"`
    `Quota exceeded for metric: generativelanguage.googleapis.com/embed_content_free_tier_requests, limit: 1000, model: gemini-embedding-1.0 (sic), description: Embed content requests per day limit exceeded on Free Tier.`
- **Antecedente (17/12/2026):** un piloto con `gemini-3.8-flash` obtuvo 0 de 8 pasos con IA por errores 503, 429 y ReadTimeout; una llamada mínima tardó 3 min 10 s, frente a 2,1 s con `gemini-3.5-flash-lite`.
- **Plan de la clave:** gratuito de Google AI Studio (límite diario de 1 000 solicitudes de embeddings).
- **Resultado:** no se obtuvieron mediciones válidas de fidelidad con plan, del recálculo con embeddings ni del rendimiento con el modelo real; por eso estas pruebas se declaran como limitación en la sección 6.3 del informe técnico.
