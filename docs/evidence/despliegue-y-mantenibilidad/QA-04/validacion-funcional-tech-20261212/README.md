# Validación funcional final en producción — 12/12/2026

- **Responsable de la ejecución manual:** Silvana Díaz.
- **Entorno:** `https://plataformadocente.tech`, Chrome, cuenta de prueba.
- **Curso:** QA-1212 — QA - Validación final; periodo 2026-II.
- **Unidad:** Fundamentos de redes. RA1: Diferenciar los protocolos TCP y UDP y sus aplicaciones.
- **Alcance:** recorrido funcional manual de un docente, sin pruebas de carga ni cambios de infraestructura. La exportación se comprueba por análisis XML; no se realizó una nueva importación efectiva en Moodle.

## Resultados

| Paso | Resultado observado | Estado |
| --- | --- | --- |
| Acceso | Vista Mis cursos disponible con sesión iniciada; el recorrido nuevo se realizó con una cuenta de prueba. | Cumple |
| Curso y unidad | Curso QA-1212 y unidad Fundamentos de redes creados; sumilla y logro visibles. | Cumple |
| Material | Material_QA_TCP_UDP.txt, 2,4 KB, una página, estado Procesado, dos fragmentos. | Cumple |
| Plan | Recurso individual, modalidad Textual, etapa Evaluar, RA1, dos preguntas de opción múltiple. Con instrucciones «TCP y UDP» se obtuvo Borrador v1, dos conceptos propios y dos fragmentos de respaldo. | Cumple tras ajuste |
| Aprobación y generación | Plan Aprobado v1; pedido en cola y posteriormente dos recursos pendientes en Revisión. | Cumple |
| Revisión | Dos preguntas con respaldo vigente, una respuesta correcta y tres distractores cada una. Se revisaron los distractores y se aprobaron ambos recursos. Estado final: 0 pendientes, 2 aprobados, 0 descartados. | Cumple |
| Exportación | Descarga de qa-1212-unidad-1-moodle.xml; el archivo real se validó con el validador del backend. | Cumple |
| Historial | Registro Moodle del 12/12/2026 a las 10:07 a. m. (hora mostrada en el navegador), curso y unidad correctos. | Cumple |

## Observaciones

1. **Cobertura temática:** la primera planificación se rechazó al interpretar expresiones de las instrucciones extensas (como «utilizando únicamente», «material proporcionado» y «retroalimentación») como términos temáticos no cubiertos. El tema TCP/UDP sí estaba presente en el material. Reducir las instrucciones a «TCP y UDP», manteniendo cantidad, tipo de recurso y contexto, permitió crear el plan. Es una limitación observada de la comprobación de cobertura, no un rechazo por ausencia real del tema. Esta limitación de la cobertura léxica ya está descrita en [QA-05 — Límites](../../../calidad-ia/QA-05/README.md#límites).
2. **Aviso de posible duplicación:** la interfaz registró 90 % de similitud entre los enunciados. Se revisaron ambas preguntas: una evalúa TCP y la otra UDP, con respuestas correctas diferentes y pertinentes. El aviso fue informativo; no bloqueó la aprobación. No se interpreta esta comprobación como una medición de una tasa general de duplicación.

3. **Aspectos de presentación del XML:** la retroalimentación de TCP incluye marcas de referencia [F1] y [F1, F2] visibles para el estudiante. En la pregunta de UDP se observaron textos sin tildes. Son oportunidades de mejora de presentación que no impidieron la validación estructural ni la exportación. Se conserva el XML original sin modificaciones.

## Evidencias reproducibles

- [Material utilizado](Material_QA_TCP_UDP.txt), texto original de prueba.
- [XML exportado](qa-1212-unidad-1-moodle.xml), conservado sin cambios.
- [Salida del validador](validacion-moodle.txt).

SHA-256 del XML: `5e68967e09a835cb38a658231d11066f8c033a8ae27f65913036b2978f7f7708`.

Se comprobó que el archivo contiene raíz `quiz`, una categoría, dos preguntas `multichoice`, cuatro alternativas por ítem (una con fraction=100 y tres con fraction=0), retroalimentación y `single=true`. El validador oficial del backend aceptó su estructura. Esto no sustituye una prueba de importación en Moodle.

Las capturas de la ejecución manual se conservan como respaldo privado; en este paquete se incluye la transcripción de sus resultados, sin datos de cuenta. Esta ejecución complementa la evidencia histórica de QA-04; no acredita las comprobaciones de carga, infraestructura, audio detonante ni todos los smoke tests de QA-04.
