# Acuerdo entre anotadores · fidelidad de 46 recursos (GEN-P4 v5)

Meta del indicador I4: κ ≥ 0.41. Resultado: **κ = 0.445 (moderado), cumple**.

| Pareja | Recursos | Acuerdo (fidelidad) | κ fidelidad | Acuerdo (error) | κ error |
| :--- | ---: | ---: | ---: | ---: | ---: |
| P1 (Juan y Silvana) | 23 | 82.6% | 0.511 (moderado) | 82.6% | 0.246 |
| P2 (Sergio y Yan) | 23 | 78.3% | 0.439 (moderado) | 73.9% | 0.000 |
| **Total** | 46 | 80.4% | **0.445** | 78.3% | 0.102 |

Correlación de Spearman entre la media de las dos personas y la puntuación del juez automático (Ragas Faithfulness, gemini-3.8-flash): ρ = -0.288.

Escala de Landis y Koch: ≤0,20 leve; 0,21–0,40 aceptable; 0,41–0,60 moderado; 0,61–0,80 sustancial; >0,80 casi perfecto.
El detalle por recurso está en `resultados.csv`.

## Notas para interpretar

- **Cómo se calculó el total.** Cada recurso tiene dos etiquetas de personas distintas: pareja P1 (R01–R23) y pareja P2 (R24–R46). El κ total junta las 46 parejas de etiquetas en una sola tabla. El κ de cada pareja aparece en la tabla de arriba; su promedio es 0,475.
- **Error de contenido.** El acuerdo en esta columna es bajo (κ = 0,10): hubo pocos «Sí» (Juan 2 y Silvana 4 en P1; Sergio 0 y Yan 6 en P2) y casi no coincidieron en los mismos recursos. Se informa como dato complementario; el indicador I4 se mide con la fidelidad.
- **Juez automático frente a las personas.** La correlación entre la media humana y la puntuación del juez es negativa y no significativa (ρ = −0,29; p = 0,052; τ de Kendall = −0,23; p = 0,060). El juez dio en promedio 0,46 a los 31 recursos que las dos personas calificaron como fieles (2 y 2). En español y con este material, el juez Ragas con `gemini-3.8-flash` no reproduce el criterio de los anotadores, así que sus puntajes de fidelidad deben leerse con esa reserva.
- **Origen de los recursos.** Los 46 recursos son los que redactó la IA en la corrida v5 de GEN-P4, que se ejecutó con `gemini-3.8-flash` y no con el modelo de producción (`specs/006-plan-de-generacion/research.md`, «v5 (descartada)»). El acuerdo entre anotadores no depende del modelo, pero el resultado de fidelidad corresponde a esos recursos.
- **Fecha de la anotación:** 17 y 18 de diciembre de 2026. Cada persona etiquetó sola, sin ver la puntuación del juez ni las etiquetas de su pareja.
