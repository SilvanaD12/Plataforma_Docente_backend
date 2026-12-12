# QA-04 · Comprobaciones en producción

Evidencia de la lista de verificación para el despliegue ([report.md, sección 4](../../../../specs/005-atributos-calidad/report.md#4-lista-de-verificación-para-el-despliegue-checklist-de-producción)).

## Corrida del 04/12/2026

- **Hora:** 19:32 a 19:34 (hora de Lima; las respuestas de la API registran 2026-12-05 00:32 a 00:34 UTC).
- **Desde:** PowerShell en la PC de Juan, con `curl.exe`, contra la API publicada `https://api.plataformadocente.dev`.
- **Contexto:** ese día el backend había fallado al arrancar en Render con «password authentication failed for user 'neondb_owner'». Estas comprobaciones son posteriores a la corrección.

### Comandos

```powershell
curl.exe -s https://api.plataformadocente.dev/health
curl.exe -s https://api.plataformadocente.dev/health/dependencies
curl.exe -sI https://api.plataformadocente.dev/health
```

### Resultados

| Comprobación | Resultado | ¿Cumple? |
| :--- | :--- | :---: |
| `GET /health` | `{"status":"ok"}` | Sí |
| `GET /health/dependencies` | `status: "ok"`; `database` en `up` (551,5 ms, «conexión activa»), `gemini` en `up` (442,1 ms, «metadatos del modelo obtenidos») y `wikipedia` en `up` (539,8 ms, «consulta de información del sitio exitosa») | Sí |
| Cabeceras de seguridad (QA-08) | `x-content-type-options: nosniff`, `content-security-policy: frame-ancestors 'none'` y `referrer-policy: strict-origin-when-cross-origin` | Sí |

`curl.exe -sI` envía `HEAD`, y `/health` solo acepta `GET`, así que esa respuesta es `405 Method Not Allowed` (`allow: GET`). Las tres cabeceras de seguridad aparecen igual en esa respuesta.

### Captura

- [`produccion-curl-health-20261204.png`](produccion-curl-health-20261204.png): salida de los tres comandos.

## Base de datos en Neon (04/12/2026)

Consultas en el SQL Editor de Neon (rama `Primary`, base `neondb`):

```sql
SELECT extname FROM pg_extension;
SELECT version FROM schema_migrations ORDER BY version DESC LIMIT 3;
```

| Comprobación | Resultado | ¿Cumple? |
| :--- | :--- | :---: |
| Extensiones instaladas | `plpgsql` y `vector` | Sí |
| Últimas migraciones aplicadas | `20261202000001` (referentes, PR #88), `20261125000001` y `20261123000002` | Sí |

Capturas: [`neon-01-extensiones-20261204.png`](neon-01-extensiones-20261204.png) y [`neon-02-migraciones-20261204.png`](neon-02-migraciones-20261204.png).

## Flujo de usuario básico (04/12/2026)

Curso «QA Recorrido (prueba)», unidad 1 «Matemática», en `https://plataformadocente.dev`.

| Paso | Resultado | Captura o archivo |
| :--- | :--- | :--- |
| Subir material | `Matemáticas.txt` en estado «Procesado», con 28 fragmentos | [`flujo-01-material-procesado.png`](flujo-01-material-procesado.png) |
| Generar desde un plan | Secuencia con pregunta detonante y preguntas de opción múltiple. La captura la muestra «En cola» (0 de 2 pasos) | [`flujo-02-generacion-secuencia.png`](flujo-02-generacion-secuencia.png) |
| Revisar y aprobar | 8 recursos aprobados con «Respaldo: Vigente» | [`flujo-03-revision-aprobados.png`](flujo-03-revision-aprobados.png) |
| Descargar Moodle XML | `qa-101-unidad-1-moodle.xml` | [`flujo-04-qa-101-unidad-1-moodle.xml`](flujo-04-qa-101-unidad-1-moodle.xml) |

**Estructura del XML.** Se leyó con un analizador XML (`xml.etree` de Python). Es XML bien formado, con raíz `quiz`, una pregunta `category` (`$course$/top/QA-101 · Unidad 1/Nivel 2 · Intermedio`) y dos preguntas `multichoice` de 20 puntos, cada una con 4 respuestas y una sola correcta (`fraction="100"`).

Las dos preguntas tienen el mismo nombre en el banco de Moodle («Concepto clave 1: Matemática»).

## Pendientes de la sección 4

- Índice HNSW en Neon (Sergio): `SELECT indexname FROM pg_indexes WHERE indexname = 'ep002_fragmentos_embedding_hnsw';`.
- Flujo de usuario básico: el audio detonante (no se incluyó en esta generación).
- Flujo de usuario básico: una captura de Generación con los pasos terminados.

Ya no están pendientes: `LLM_PROVIDER` (confirmado `gemini` el 09/12/2026 en Render, ver [render/README.md](../render/README.md)), CI en verde y protección de login (ver «Comprobaciones del 12/12/2026»).

## Comprobaciones del 12/12/2026

Hora de Lima. Las llamadas a la API se hicieron desde PowerShell con `curl.exe` contra `https://api.plataformadocente.tech`.

| Comprobación | Resultado | Evidencia |
| :--- | :--- | :--- |
| `Backend CI` sobre `main` | Run #315, commit `7af1cbe` (merge del PR #110): Success en 8 min 26 s; jobs `backend` y `Static Security Analysis (Bandit & Semgrep)` en verde | [`qa04-backend-ci-main.png`](qa04-backend-ci-main.png) |
| `Frontend CI` sobre `main` | Run #133, commit `f80eb95` (merge del PR #48): Success en 1 min 53 s; jobs `frontend` y `e2e` en verde | [`qa04-frontend-ci-main.png`](qa04-frontend-ci-main.png) |
| Protección de login (`POST /api/v1/sessions`, correo ficticio sin cuenta) | Intentos 1 a 5 → 401; intento 6 → 429. Un séptimo intento → 429 con `retry-after: 880` y código `TOO_MANY_LOGIN_ATTEMPTS` | [`qa04-login-429.txt`](qa04-login-429.txt) y [`qa04-login-429.png`](qa04-login-429.png) |
| `GET /docs` | 200 | [`qa04-docs-downloads.txt`](qa04-docs-downloads.txt) |
| `GET /api/v1/downloads` sin sesión | 401 | [`qa04-docs-downloads.txt`](qa04-docs-downloads.txt) |

La llamada autenticada a `/api/v1/downloads` no se comprobó este día.

## Actualización de dominio — 11/12/2026

El dominio de referencia pasó a `https://plataformadocente.tech` (Vercel) y `https://api.plataformadocente.tech` (Render). La [validación QA-12](../QA-12/README.md) documenta DNS, HTTPS, CORS e inicio de sesión y consulta autenticada de cursos. Los comandos, capturas y resultados del 04/12 se conservan sin cambios; esta actualización no acredita una nueva ejecución de todos los smoke tests de QA-04.
