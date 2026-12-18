# Evidencia OBS-07-08 · Interoperabilidad LMS y reimportación en producción

Cierra las observaciones **7** (SCORM en Moodle, Canvas y Chamilo, incluyendo cuestionario resuelto de principio a fin en Chamilo) y **8** (reimportación de preguntas de producción en XML con verificación de integridad).

## Entorno

- **Fecha:** 2026-12-18
- **URL de producción:** `https://plataformadocente.tech`
- **LMS / versiones:** Moodle Sandbox 5.2, Canvas Lite (cuenta gratuita rol *Teacher*), Chamilo (Free Campus)
- **Commit / Release:** `3be9e40` (`v1.0.1`)

## Resumen de pruebas

| LMS         | Formato                     | Archivo                         | Resultado    | Captura                                                                                         |
| :---------- | :-------------------------- | :------------------------------ | :----------- | :---------------------------------------------------------------------------------------------- |
| Moodle      | Moodle XML                  | `red-150-unidad-1-moodle.xml` | OK           | `capturas/01-moodle-import-xml.png`, `capturas/02-moodle-banco-preguntas.png`               |
| Moodle      | SCORM                       | `red-150-unidad-1-scorm.zip`  | OK           | `capturas/03-moodle-import-scorm.png`                                                         |
| Canvas      | SCORM                       | `red-150-unidad-1-scorm.zip`  | Observación | `capturas/04-canvas-import-scorm.png`, `capturas/04b-canvas-import-issues.png` *(05 N/A)* |
| Chamilo     | SCORM                       | `red-150-unidad-1-scorm.zip`  | OK           | `capturas/06-chamilo-import-scorm.png`, `capturas/07-chamilo-cuestionario-resuelto.png`     |
| Producción | Moodle XML (reimportación) | `red-150-unidad-1-moodle.xml` | OK           | `capturas/08-reimport-produccion.png`                                                         |

> **Observación sobre Canvas Lite (`04`, `04b` y `05`):** En la cuenta gratuita *Canvas Lite* (rol *Teacher*), la herramienta nativa de importación **SCORM** no está habilitada en `Settings → Navigation`, y `Import Content` solo admite *Canvas Course Export Package*, *Copy a Canvas Course* y *Common Cartridge 1.x Package* (`.imscc`). Al intentar importar `red-150-unidad-1-scorm.zip` como *Common Cartridge*, Canvas devuelve estado **`Failed` (1 issue)** (`04-canvas-import-scorm.png` y `04b-canvas-import-issues.png`). No se alteró el paquete original para preservar su integridad y hash SHA-256, por lo que `05-canvas-contenido.png` queda como **N/A** por limitación de la plataforma gratuita.

## Integridad (SHA-256)

- `red-150-unidad-1-scorm.zip`: `26459DA711DDF7E08D0B30EE0D935DD7C3406ED0C131021D884940D695901FAE`
- `red-150-unidad-1-moodle.xml`: `E002A40BB049C8AFAFD97D51C0B7F5B4525439D653E956D02AE6A676B481F6CE`

## Conclusión

La exportación SCORM y Moodle XML sobre `v1.0.1` (`3be9e40`) se verificó correctamente en **Moodle Sandbox 5.2**, **Chamilo (Free Campus)** y en la reimportación de producción sin alterar `QA-03` ni `HU-009`. En **Canvas Lite**, la prueba dejó evidencia de la limitación propia del plan gratuito al no habilitar la herramienta nativa SCORM. Los hashes SHA-256 respaldan la trazabilidad exacta de los archivos evaluados.
