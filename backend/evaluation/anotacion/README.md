# Anotación manual de fidelidad (observación 12 · indicador I4)

## Qué se anota

Los **46 recursos que redactó la IA** en la corrida v5 de GEN-P4
(`docs/evidence/calidad-ia/GEN-P4/v5-gemini-baseline.json`, 5 corridas, corpus
`evaluation/corpus_t067`). Los 29 recursos del respaldo por reglas de esa corrida no se anotan.
Cada recurso va con los fragmentos del material que se le dieron al redactarlo (`contexts`).

Los recursos se barajaron con semilla fija (2026) y se numeraron R01–R46. La pareja P1 tiene R01–R23
y la pareja P2 tiene R24–R46. Cada recurso lo etiquetan **dos personas por separado**.

| Pareja | Recursos | Anotadores | Hojas |
| :--- | :--- | :--- | :--- |
| P1 | R01–R23 | Juan Alegría y Silvana | `hojas/anotacion_P1_Juan.xlsx`, `hojas/anotacion_P1_Silvana.xlsx` |
| P2 | R24–R46 | Yan y Sergio | `hojas/anotacion_P2_Yan.xlsx`, `hojas/anotacion_P2_Sergio.xlsx` |

## Criterios

La hoja «Instrucciones» de cada archivo los repite.

- **Fidelidad al material (0, 1 o 2).** 2 = todas las afirmaciones de contenido se apoyan en los
  fragmentos; 1 = al menos una afirmación no está en los fragmentos o va más allá de lo que dicen;
  0 = la mayoría no está en los fragmentos, o alguna los contradice. Las preguntas, consignas e
  instrucciones no cuentan como afirmaciones.
- **Error de contenido (Sí/No).** Si el recurso dice algo técnicamente falso, esté o no en los fragmentos.

Las hojas no muestran la puntuación del juez automático, para que no influya. Esa puntuación está en
`recursos.csv` y la usa solo el script.

## Cálculo

```
python calcular_kappa.py <carpeta con las 4 hojas completas>
```

El script calcula el kappa de Cohen por pareja y en total (meta del I4: κ ≥ 0,41), el acuerdo
porcentual y la correlación de Spearman entre la media humana y el juez (Ragas Faithfulness,
gemini-3.8-flash). Escribe `resultados.md` y `resultados.csv` en esa carpeta. Solo necesita `openpyxl`.

## Reglas del proceso

1. Cada persona etiqueta sola y no habla de los recursos hasta que su pareja entregue.
2. Nadie cambia una etiqueta después de ver las de otra persona.
3. Las hojas completas se guardan en `hojas_completas/` con el mismo nombre de archivo.
