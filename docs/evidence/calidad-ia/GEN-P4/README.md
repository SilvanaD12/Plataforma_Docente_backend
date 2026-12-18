# GEN-P4 v6: repetición entre recursos con y sin plan

Evidencia de la v6 de GEN-P4 ([specs/006](../../../../specs/006-plan-de-generacion/spec.md), [research R7](../../../../specs/006-plan-de-generacion/research.md#r7-medición-de-la-duplicación-p4)). Las versiones v1 a v5 están en esta misma carpeta (`v1-…` a `v5-…`); la v5 se descartó porque se generó con otro modelo.

> **Estado:** la generación está completa. El recálculo con embeddings y la fidelidad (`--recompute --faithfulness`) **no se pudieron hacer por el límite diario de 1 000 solicitudes de embeddings del plan gratuito de Google AI Studio** (error 429 `RESOURCE_EXHAUSTED`; ver [límite de cuota](limite-cuota-20261218.md)). El recálculo se detuvo en los embeddings, así que la fidelidad con plan no llegó a calificarse. Las cifras de repetición de este README salen de la **similitud léxica (provisional)** y la fidelidad con plan queda **pendiente por cuota de la API**.

## Objetivo

Responde a dos observaciones del profesor:

- **Observación 14:** medir una línea base propia para la versión actual del plan, con el mismo código, servidor, base y modelo que la corrida con plan. Antes se comparaba con líneas base de versiones anteriores.
- **Observación 15:** repetir P4 con más solicitudes (10 por grupo como objetivo, frente a 5 en la v3r), comparar solo lo que generó el modelo (`aiOnly`) y medir la fidelidad con plan.

## Configuración

| Parámetro | Valor |
| --- | --- |
| Fechas (hora de Lima, UTC−5) | 17/12/2026: pilotos y línea base (informe a las 23:33). 18/12/2026: intentos con plan de 00:03 a 00:46 e informe con plan a las 00:50 |
| Código | backend sin cambios desde `3be9e40` (PR #120, el modelo de generación). Evidencia sobre el commit `d469c1a` de la rama `evidence/gen-p4-v6-cierre` |
| Entorno | local, SQLite (`p4.db`), la misma base y el mismo servidor para los dos grupos |
| Generación | `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, `LLM_TEMPERATURE=0` |
| Juez de Ragas (para la fidelidad) | `gemini-3.8-flash` |
| Línea base | `GENERATION_IMPLICIT_PLAN=false` |
| Con plan | `GENERATION_IMPLICIT_PLAN=true` (plan implícito, aprobado sin cambios) |
| Pedido | corpus `corpus_t067`, 8 tipos de recurso × 2 recursos = 16 recursos por corrida, las mismas indicaciones (TCP y UDP) |
| Similitud de los informes `-gen` | léxica, la que usa el script sin embeddings: τ = 0,85 por par y Jaccard ≥ 0,6 por oración |
| Similitud del recálculo (pendiente) | embeddings `gemini-embedding-001`, umbrales calibrados τ = 0,885 por par y 0,865 por oración |

Los informes `-gen` se generaron con similitud léxica para no gastar cuota de embeddings durante la generación. La comparación definitiva debía salir del recálculo con embeddings, que no se pudo hacer.

## Historia de la corrida

1. **Piloto con `gemini-3.8-flash` (17/12).** 0 de 8 pasos los redactó el modelo: todos cayeron al generador por reglas por errores 503, 429 y `ReadTimeout` de Google. Una llamada mínima tardó 3 min 10 s, frente a 2,1 s con `gemini-3.5-flash-lite`. No se guardó informe de este piloto.
2. **Cambio de modelo.** El equipo fijó `gemini-3.5-flash-lite` para generar: es el de Render, el del código (PR #120) y el de las mediciones v1 a v4. El juez de Ragas sigue siendo `gemini-3.8-flash`, que solo califica y no tiene el tope de 60 s de la generación.
3. **Piloto con `gemini-3.5-flash-lite`** ([`v6-piloto-baseline.json`](v6-piloto-baseline.json)): 1 corrida de línea base, 6 de 8 pasos con IA (2 respaldos por 503), con embeddings y los umbrales 0,885 y 0,865. Solo sirvió para comprobar que el modelo respondía.
4. **Línea base** ([`v6-gemini-baseline-gen.json`](v6-gemini-baseline-gen.json)): 10 corridas seguidas, todas terminadas.
5. **Primera tanda con plan, descartada.** 10 corridas seguidas, sin pausa. 6 de los 10 planes cayeron al planificador por reglas, y los pasos fueron 44 con IA y 36 con respaldo, por errores 503 y 429 de Google. Con el plan por reglas no se mide el plan que se quiere evaluar, así que la tanda se descartó. Su informe se sobrescribió con la segunda tanda: estas cifras quedan registradas solo aquí.
6. **Segunda tanda con plan, con una regla declarada antes de correr:** una corrida vale solo si el plan lo redactó Gemini (`planGenerator.source = "ai"`). Objetivo de 10 válidas y un máximo de 18 intentos, con 90 s entre intentos para no agotar la cuota por minuto.
   - **Resultado: 8 válidas de 18.** Los intentos 1 y 8 tuvieron plan por reglas. Del 11 al 18, todos cayeron al respaldo por cuota (429 en 7 u 8 de los 8 pasos), así que se llegó al máximo sin las 10.
   - Registro completo: [`v6-plan-intentos/registro.json`](v6-plan-intentos/registro.json) y un informe por intento, `intento-NN.json`.
7. **Informe con plan** ([`v6-gemini-plan-gen.json`](v6-gemini-plan-gen.json)): armado con `--from-requests` con las 8 corridas válidas (intentos 2, 3, 4, 5, 6, 7, 9 y 10), sin generar otra vez.
8. **Recálculo con embeddings y fidelidad:** no se pudo hacer por la cuota de la API. No existen `v6-gemini-baseline.json` ni `v6-gemini-plan.json`.

## Resultados (similitud léxica, provisional)

### Pasos con IA y con respaldo

Cada corrida tiene 8 pasos, uno por tipo. Un paso «de respaldo» lo redactó el generador por reglas porque el modelo falló.

| Corrida | Línea base: IA / respaldo | Con plan: intento | Con plan: IA / respaldo | Origen del plan |
| --- | --- | --- | --- | --- |
| 1 | 6 / 2 | 2 | 5 / 3 | ai |
| 2 | 6 / 2 | 3 | 1 / 7 | ai |
| 3 | 5 / 3 | 4 | 6 / 2 | ai |
| 4 | 5 / 3 | 5 | 5 / 3 | ai |
| 5 | 6 / 2 | 6 | 6 / 2 | ai |
| 6 | 8 / 0 | 7 | 7 / 1 | ai |
| 7 | 8 / 0 | 9 | 3 / 5 | ai |
| 8 | 6 / 2 | 10 | 1 / 7 | ai |
| 9 | 7 / 1 | | | |
| 10 | 6 / 2 | | | |
| **Total** | **63 / 17** (79 % con IA) | | **34 / 30** (53 % con IA) | 8 ai, 0 reglas |

- **Motivos del respaldo en la línea base:** 13 por 503, 2 por 429 y 2 por tiempo de espera.
- **Con plan:** 16 por 503, 8 por 429, 2 por tiempo de espera, 3 sin respuesta de Gemini y 1 sin citas válidas.
- **Recursos no entregados:** 4 de 160 pedidos en la línea base y 11 de 128 con plan.
- **Avisos del plan:** 3 recursos desarrollaron un concepto que el plan asignaba a otro.

### Oraciones y pares

| | Línea base (10) | Con plan (8) |
| --- | --- | --- |
| Recursos | 156 | 117 |
| Pares duplicados (τ = 0,85): todos | 0 de 1 140 | 0 de 803 |
| Pares duplicados: entre tipos | 0 de 1 064 | 0 de 750 |
| Pares duplicados: variantes del mismo tipo | 0 de 76 | 0 de 53 |
| Oraciones casi repetidas: todas | 115 de 632 (18,2 %) | 35 de 443 (7,9 %) |
| Oraciones casi repetidas: entre tipos | 45 de 632 (7,1 %) | 17 de 443 (3,8 %) |
| Oraciones casi repetidas: variantes | 70 de 632 (11,1 %) | 18 de 443 (4,1 %) |
| **aiOnly:** recursos del modelo | 122 | 66 |
| aiOnly: oraciones casi repetidas entre tipos | 6 de 464 (1,3 %) | 0 de 235 (0 %) |
| aiOnly: oraciones casi repetidas, variantes | 4 de 464 (0,9 %) | 12 de 235 (5,1 %) |
| Conceptos explicados otra vez por corrida (conceptos de la evidencia) | 0,70 | 0,75 |
| aiOnly: conceptos explicados otra vez por corrida | 0,60 | 0,125 |

Con la similitud léxica ningún par de recursos llega a τ = 0,85: la tasa de pares duplicados es 0 en los dos grupos y no discrimina. La métrica principal es la de oraciones.

### Estadística (`p4_stats.py`)

La métrica es la tasa por corrida de oraciones casi repetidas entre tipos distintos: oraciones con una casi igual en un recurso de otro tipo ÷ oraciones de la corrida. **La comparación principal es aiOnly**, porque varias corridas válidas con plan tienen mucho respaldo (las corridas 2 y 8 solo tienen 1 paso con IA). Con todos los recursos, la comparación mide en parte al generador por reglas, no al modelo.

Salida completa en [`v6-p4-stats.txt`](v6-p4-stats.txt) y [`v6-p4-stats.json`](v6-p4-stats.json):

```
Todos los recursos:
  mediana línea base 5.02 % · mediana con plan 4.26 %
  media línea base 6.82 % · media con plan 3.87 %
  n = 10 frente a 8 · U = 50
  p exacto por permutación: unilateral = 0.1972 · bilateral = 0.3925
  scipy asymptotic (corrección por empates y continuidad): unilateral = 0.1981 · bilateral = 0.3962
  biserial por rangos = 0.25 · r = z/√N = 0.21

aiOnly (solo recursos del modelo):
  mediana línea base 0.00 % · mediana con plan 0.00 %
  media línea base 1.21 % · media con plan 0.00 %
  n = 10 frente a 8 · U = 52
  p exacto por permutación: unilateral = 0.1471 · bilateral = 0.2157
  scipy asymptotic (corrección por empates y continuidad): unilateral = 0.0577 · bilateral = 0.1153
  biserial por rangos = 0.30 · r = z/√N = 0.39
```

**Lectura:**

- **aiOnly:**
  - con plan, ninguna de las 8 corridas tiene oraciones del modelo repetidas entre tipos; en la línea base, 3 de 10 sí;
  - la dirección favorece al plan, pero la diferencia **no es significativa**: p exacto unilateral 0,147;
  - el p exacto es justamente la probabilidad de que las 3 corridas con repetición caigan todas en la línea base por azar, C(10,3)/C(18,3).
- **Todos los recursos:** p = 0,197, tampoco significativo.
- **Qué p se informa:** el exacto por permutación. Con tantos empates en 0, la aproximación normal de scipy (0,058 en aiOnly) subestima el p.

## Fidelidad

**Pendiente por cuota de la API.** La fidelidad (`faithfulness` de Ragas, juez `gemini-3.8-flash`) se calcula con `--recompute --faithfulness` sobre los informes `-gen`, y no se pudo correr. Cuando se haga:

- se informa por tipo de recurso, con y sin plan;
- la meta de 0,90 se aplica solo a los tipos de contenido (`explicacion`, `glosario` y similares), como dice [research R7](../../../../specs/006-plan-de-generacion/research.md#r7-medición-de-la-duplicación-p4). Aplicada a las actividades, ninguna generación la cumpliría, con plan o sin él.

## Limitaciones

- **Errores de Google (503 y 429):** obligaron a descartar la primera tanda con plan y dejaron la segunda en 8 válidas de 18. En los intentos 11 a 18 de esa tanda, 62 de 64 pasos cayeron al respaldo por 429. Las corridas válidas tienen mucho respaldo: 30 de 64 pasos con plan, frente a 17 de 80 en la línea base.
- **n = 10 frente a 8:** la muestra es chica y no llegó al objetivo de 10 con plan; con este n solo se detectan efectos grandes.
- **Más respaldo con plan que sin plan:** la comparación con todos los recursos mezcla el efecto del plan con el del generador por reglas. Por eso la principal es aiOnly, que a su vez se apoya en menos recursos (66 con plan).
- **Similitud léxica:** el Jaccard de palabras capta copias casi literales, no paráfrasis. Las cifras son provisionales hasta el recálculo con embeddings y no se comparan con las v3r y v4, que usaron embeddings. El piloto (embeddings) tampoco es comparable con los informes `-gen`.
- **Cuota diaria de embeddings:** el plan gratuito de Google AI Studio permite 1 000 solicitudes de embeddings por día, y se agotó (429 `RESOURCE_EXHAUSTED`; ver [límite de cuota](limite-cuota-20261218.md)). Por eso no hubo recálculo con embeddings, y QA-06 y QA-17 con el modelo real no se intentaron.
- **Fidelidad sin medir:** falta la parte de la observación 15 que pide la fidelidad con plan. No llegó a calificarse porque el recálculo se detuvo antes, en los embeddings.

## Comandos

Desde `backend/`. La clave de Gemini y la contraseña de la cuenta de medición se leen sin eco y no se escriben en ningún archivo. Los comandos de medición se reconstruyeron de los campos que guarda cada informe: modo, corpus, cantidad, similitud, umbrales y, en el de plan, `fromRequests`.

**Backend** (una terminal; se reinicia entre los dos grupos con la misma base):

```bash
export DATABASE_URL="sqlite:///$(pwd)/p4.db" LLM_PROVIDER=gemini GENERATION_REQUIRE_PLAN=false
export LLM_MODEL=gemini-3.5-flash-lite LLM_TEMPERATURE=0
read -rs LLM_API_KEY && export LLM_API_KEY
GENERATION_IMPLICIT_PLAN=false .venv/bin/python -m uvicorn platform5e.main:create_application --factory \
  --app-dir src --host 127.0.0.1 --port 8000   # línea base; para el plan, GENERATION_IMPLICIT_PLAN=true
```

**Medición** (otra terminal; siempre la misma cuenta, la única que puede leer después sus pedidos):

```bash
export EVAL_EMAIL=<cuenta de medición>
read -rs EVAL_PASSWORD && export EVAL_PASSWORD

# Línea base: 10 corridas
.venv/bin/python evaluation/measure_duplication.py --mode baseline --corpus evaluation/corpus_t067 --runs 10 \
  --quantity 2 --similarity lexical --out ../docs/evidence/calidad-ia/GEN-P4/v6-gemini-baseline-gen.json

# Con plan: un intento por vez, 90 s entre intentos, hasta 10 válidas o 18 intentos (NN = 01 … 18)
.venv/bin/python evaluation/measure_duplication.py --mode plan --corpus evaluation/corpus_t067 --runs 1 \
  --quantity 2 --similarity lexical --out ../docs/evidence/calidad-ia/GEN-P4/v6-plan-intentos/intento-NN.json

# Informe con plan con las 8 corridas válidas (los requestId de "validos" en registro.json)
.venv/bin/python evaluation/measure_duplication.py --mode plan --corpus evaluation/corpus_t067 --quantity 2 \
  --similarity lexical --from-requests $(python3 -c "import json; print(' '.join(json.load(open(
  '../docs/evidence/calidad-ia/GEN-P4/v6-plan-intentos/registro.json'))['validos']))") \
  --out ../docs/evidence/calidad-ia/GEN-P4/v6-gemini-plan-gen.json
```

## Cómo reproducir las cifras sin generar

Esto es lo que se puede volver a ejecutar sin el backend ni la cuenta de medición.

**1. Estadística, sin API.** Lee los informes guardados; usa los recalculados si existen y si no, los `-gen`:

```bash
cd backend
.venv/bin/python evaluation/p4_stats.py
.venv/bin/python evaluation/p4_stats.py --baseline <informe> --plan <informe> --out <salida.json>   # otros informes
```

Usa scipy si está instalado. Sin scipy, los p asintóticos salen de la aproximación normal y lo avisa; el p exacto por permutación no necesita scipy.

**2. Recálculo con embeddings y fidelidad.** Recalcula con los textos guardados en los informes, sin generar, pero consume cuota de Gemini:
- embeddings para la similitud;
- el juez de Ragas para la fidelidad.

Necesita `LLM_API_KEY` (o `GEMINI_API_KEY`) en la terminal. Los umbrales se pasan explícitos: si no, `--recompute` conserva los del informe (0,85 y 0,6, los léxicos).

```bash
.venv/bin/python evaluation/measure_duplication.py --recompute \
  --from ../docs/evidence/calidad-ia/GEN-P4/v6-gemini-baseline-gen.json \
  --similarity embeddings --threshold 0.885 --sentence-threshold 0.865 --faithfulness \
  --out ../docs/evidence/calidad-ia/GEN-P4/v6-gemini-baseline.json
.venv/bin/python evaluation/measure_duplication.py --recompute \
  --from ../docs/evidence/calidad-ia/GEN-P4/v6-gemini-plan-gen.json \
  --similarity embeddings --threshold 0.885 --sentence-threshold 0.865 --faithfulness \
  --out ../docs/evidence/calidad-ia/GEN-P4/v6-gemini-plan.json \
  --compare ../docs/evidence/calidad-ia/GEN-P4/v6-gemini-baseline.json
.venv/bin/python evaluation/p4_stats.py   # ahora toma los recalculados
```

Ante un 429 en los embeddings, el script espera 65 s y reintenta el mismo lote, hasta 10 veces, sin perder lo ya calculado.
