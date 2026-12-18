# Evidencia OBS-07-08 · Interoperabilidad LMS y reimportación en producción

Cierra las observaciones **7** (SCORM en Moodle, Canvas y Chamilo, incluyendo cuestionario resuelto de principio a fin en Chamilo) y **8** (reimportación de preguntas de producción en XML con verificación de integridad).

## Entorno

- **Fecha:** 2026-12-18
- **URL de producción:** `https://plataformadocente.tech`
- **LMS / versiones:** Moodle Sandbox 5.2, Canvas Lite (cuenta gratuita rol *Teacher*), Chamilo (Free Campus)
- **Commit / Release:** `3be9e40` (`v1.0.1`)

## Resumen de pruebas

| LMS         | Formato                     | Archivo                         | Resultado    | Captura                                                                                                                                          |
| :---------- | :-------------------------- | :------------------------------ | :----------- | :----------------------------------------------------------------------------------------------------------------------------------------------- |
| Moodle      | Moodle XML                  | `red-150-unidad-1-moodle.xml` | OK           | `capturas/01-moodle-import-xml.png`, `capturas/02-moodle-banco-preguntas.png`                                                                |
| Moodle      | SCORM                       | `red-150-unidad-1-scorm.zip`  | OK           | `capturas/03-moodle-import-scorm.png`                                                                                                          |
| Canvas      | SCORM                       | `red-150-unidad-1-scorm.zip`  | Observación | `capturas/04-canvas-import-scorm.png`, `capturas/04b-canvas-import-issues.png` *(05 N/A)*                                                  |
| Chamilo     | SCORM                       | `red-150-unidad-1-scorm.zip`  | OK           | `capturas/06-chamilo-import-scorm.png`, `capturas/07-chamilo-cuestionario-resuelto.png`, `capturas/07b-chamilo-evaluacion-por-niveles.png` |
| Producción | Moodle XML (reimportación) | `red-150-unidad-1-moodle.xml` | OK           | `capturas/08-reimport-produccion.png`                                                                                                          |

> **Observación sobre Canvas Lite (`04`, `04b` y `05`):** En la cuenta gratuita *Canvas Lite* (rol *Teacher*), la herramienta nativa de importación **SCORM** no está habilitada en `Settings → Navigation`, y `Import Content` solo admite *Canvas Course Export Package*, *Copy a Canvas Course* y *Common Cartridge 1.x Package* (`.imscc`). Al intentar importar `red-150-unidad-1-scorm.zip` como *Common Cartridge*, Canvas devuelve estado **`Failed` (1 issue)** (`04-canvas-import-scorm.png` y `04b-canvas-import-issues.png`). No se alteró el paquete original para preservar su integridad y hash SHA-256, por lo que `05-canvas-contenido.png` queda como **N/A** por limitación de la plataforma gratuita.

## Integridad (SHA-256)

- `red-150-unidad-1-scorm.zip`: `26459DA711DDF7E08D0B30EE0D935DD7C3406ED0C131021D884940D695901FAE`
- `red-150-unidad-1-moodle.xml`: `E002A40BB049C8AFAFD97D51C0B7F5B4525439D653E956D02AE6A676B481F6CE`

## Reexportación sobre v1.0.2 (3ff811c)

- *Fecha:* 2026-12-18
- *Motivo:* comprobar en producción la corrección de los marcadores de cita (observación 3, PR #124).
- *Archivos:* red-150-unidad-1-moodle-v1.0.2.xml y red-150-unidad-1-scorm-v1.0.2.zip, exportados desde https://plataformadocente.tech.
- *Búsqueda de marcadores* (patrón \[F\d|\(F\d): 0 coincidencias en el XML y 0 en los archivos del paquete SCORM. La exportación de v1.0.1 tenía 4 en el XML y otras en sco/05.html.
- *SHA-256:*
  - `red-150-unidad-1-moodle-v1.0.2.xml`: `8AD886491F74D951D77171D4A0C0343B70F398EA02C41DFD2E85A32BEFE9DAFB`
  - `red-150-unidad-1-scorm-v1.0.2.zip`: `F561BF255DCD1BE3E8395AFCE65F04ECFDC167B8837E55933633C77C681E3D9C`
- *Chamilo, evaluación por niveles (CP-REV-24):* paquete v1.0.2 importado y evaluación por niveles respondida; la fila «Evaluación por niveles» aparece en el progreso de la lección (capturas/07b-chamilo-evaluacion-por-niveles.png).

## Conclusión

La exportación SCORM y Moodle XML sobre `v1.0.1` (`3be9e40`) se verificó correctamente en **Moodle Sandbox 5.2**, **Chamilo (Free Campus)** y en la reimportación de producción sin alterar `QA-03` ni `HU-009`. En **Canvas Lite**, la prueba dejó evidencia de la limitación propia del plan gratuito al no habilitar la herramienta nativa SCORM. Los hashes SHA-256 respaldan la trazabilidad exacta de los archivos evaluados.
