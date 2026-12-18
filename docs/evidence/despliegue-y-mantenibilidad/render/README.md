# Despliegue del backend en Render

- **Responsable:** Juan (backend en Render). Neon: Sergio. Vercel y CORS del frontend: Silvana.
- **Alcance:** cómo está desplegada la API, cómo se configura, cómo se aplican las migraciones, cómo se revierte un
  despliegue y cómo se verifica. Este documento no ejecuta pruebas de carga: **nunca se apunta una prueba de carga o de
  estrés a producción** (`api.plataformadocente.tech`, Render, Neon ni Vercel).
- **Marca «COMPLETAR desde el panel de Render»:** lo que no está en el repositorio y no se puede comprobar desde aquí.
  Juan lo llenó con las capturas del panel (sección 7); quedan pocos casos marcados.

## 1. Arquitectura de producción

```text
Navegador del docente
   │
   ├──► https://plataformadocente.tech ─────────► Vercel (frontend React + Vite)
   │                                                │  VITE_API_URL = https://api.plataformadocente.tech
   │                                                ▼
   └──► https://api.plataformadocente.tech ──CNAME──► plataforma-docente-api.onrender.com
                                                    │  Render: Web Service con la API FastAPI
                                                    │  (rootDir: backend)
                                                    ▼
                                                 Neon: PostgreSQL con la extensión vector (pgvector)
```

| Pieza | Servicio | Dato | Fuente |
| :--- | :--- | :--- | :--- |
| API | Render, Web Service `plataforma-docente-api` | `https://plataforma-docente-api.onrender.com`, con el dominio propio `https://api.plataformadocente.tech` | [`backend/README.md`](../../../../backend/README.md), [QA-12](../QA-12/README.md) |
| Dominio de la API | Name.com | `api.plataformadocente.tech` → CNAME `plataforma-docente-api.onrender.com` (resuelto el 11/12/2026) | [QA-12](../QA-12/README.md), sección 5 |
| Base de datos | Neon | PostgreSQL con `vector` (pgvector), rama `production` según [ficha Neon](../QA-12/neon-database-20261211.md), base `neondb`, conexión con *pooling* y SSL | [QA-04](../QA-04/README.md), [report.md, 4.1 y 4.2](../../../../specs/005-atributos-calidad/report.md#4-lista-de-verificación-para-el-despliegue-checklist-de-producción) |
| Frontend | Vercel | `https://plataformadocente.tech` (y `www`, con redirección 308) | [QA-12](../QA-12/README.md) |

- **Sesiones en la base de datos:** el token de sesión es aleatorio y solo se guarda su huella SHA-256. No hay clave de
  firma (`SECRET_KEY`) que configurar.
- **Generaciones en el proceso de la API:** los pedidos de generación corren en un `ThreadPoolExecutor` dentro del
  proceso (`GENERATION_MAX_WORKERS`, 2 por defecto). Si Render reinicia el servicio, los pedidos en curso se marcan
  `interrupted` al arrancar.

## 2. Configuración del Web Service

### 2.1. Lo que define el repositorio

| Ajuste | Valor | Fuente |
| :--- | :--- | :--- |
| Repositorio | `SilvanaD12/Plataforma_Docente_backend` | `git remote` del repositorio |
| Root directory | `backend` | [`backend/README.md`](../../../../backend/README.md) («`rootDir: backend`») |
| Versión de Python que exige el paquete | `>=3.11` | [`backend/pyproject.toml`](../../../../backend/pyproject.toml) (`requires-python`) |
| Archivo de despliegue | No hay `render.yaml` ni `Dockerfile` usado por Render: el servicio se configuró en el panel. El `backend/Dockerfile` de este repositorio es para la prueba de escalamiento local (QA-18) | Árbol del repositorio |
| Migraciones | Las aplica la propia API al arrancar (ver sección 3) | [`migration_runner.py`](../../../../backend/src/platform5e/infrastructure/persistence/migration_runner.py) |
| Rutas de salud | `GET /health` → `{"status":"ok"}`; `GET /salud` (ruta anterior, fuera del esquema); `GET /health/dependencies` (QA-02) | [`routers/health.py`](../../../../backend/src/platform5e/infrastructure/http/routers/health.py) |

### 2.2. Lo que está en el panel de Render

Estos valores no están en el repositorio. No se inventan: salen de las capturas del panel del 9/12/2026 (sección 7) o,
cuando la captura no los muestra, los confirmó Juan en el panel ese mismo día.

| Ajuste | Valor | Fuente | Dónde verlo |
| :--- | :--- | :--- | :--- |
| Repositorio | `SilvanaD12/Plataforma_Docente_backend` | [`render-01`](render-01-build-deploy.png), [`render-03`](render-03-instancia-region.png) | Settings → Build & Deploy → Source |
| Rama desplegada | `main` | [`render-01`](render-01-build-deploy.png) | Settings → Build & Deploy → Branch |
| Root directory | `backend` | [`render-01`](render-01-build-deploy.png) | Settings → Build & Deploy → Root Directory |
| Build command | `python -m pip install .` (se ejecuta en `backend/`) | [`render-01`](render-01-build-deploy.png) | Settings → Build & Deploy → Build Command |
| Pre-Deploy command | Ninguno: el campo está bloqueado en el plan gratuito. Las migraciones las aplica la API al arrancar (sección 3) | [`render-01`](render-01-build-deploy.png) | Settings → Build & Deploy → Pre-Deploy Command |
| Start command | `uvicorn platform5e.main:app --host 0.0.0.0 --port $PORT` (se ejecuta en `backend/`). Render asigna el puerto: en el último deploy, Uvicorn escuchó en el `10000` | [`render-01`](render-01-build-deploy.png) (cortado en la captura; comando completo confirmado por Juan en el panel el 9/12/2026 (no aparece en las capturas)), [`render-05`](render-05-events.png) (puerto) | Settings → Build & Deploy → Start Command |
| Auto-Deploy | `On Commit` | [`render-01`](render-01-build-deploy.png) | Settings → Build & Deploy → Auto-Deploy |
| Health check path | `/health` | [`render-02`](render-02-health-check.png) | Settings → Health Checks → Health Check Path |
| Plan (instancia) | `Free`. Se suspende por inactividad (ver «Limitaciones», sección 8) | [`render-03`](render-03-instancia-region.png), [`render-05`](render-05-events.png) | Settings → Instance Type |
| Región | Oregón (EE. UU. oeste). Coincide con el DNS del 18/11/2026, que resolvió `plataforma-docente-api.onrender.com` a `gcp-us-west1-1.origin.onrender.com` ([QA-12](../QA-12/README.md)) | confirmado por Juan en el panel el 9/12/2026 (no aparece en las capturas) | Settings → Region |
| Versión de Python | `3.12.8` (variable `PYTHON_VERSION`; la cabecera del servicio dice «Python 3») | [`render-04`](render-04-environment-nombres.png) (nombre), [`render-03`](render-03-instancia-region.png); valor confirmado por Juan en el panel el 9/12/2026 (no aparece en las capturas) | Environment → `PYTHON_VERSION` |
| Dominio propio (captura del 09/12) | `api.plataformadocente.dev`, «Verified» y «Certificate Issued». El subdominio `plataforma-docente-api.onrender.com` sigue habilitado | [`render-06`](render-06-custom-domain.png) | Settings → Custom Domains |
| Último deploy documentado el 09/12 | Commit `ccc8c53` (PR #101), 9/12/2026 a las 21:34:09 (GMT-5), exitoso («Deploy succeeded · Live»), iniciado a mano desde el panel, duración 1 min 35 s | [`render-05`](render-05-events.png) (detalle del deploy) | Events → el deploy |

### 2.3. Variables de entorno

Solo los nombres y para qué sirven, **nunca los valores**. Salen de [`backend/.env.example`](../../../../backend/.env.example),
[`settings.py`](../../../../backend/src/platform5e/infrastructure/settings.py),
[`security.py`](../../../../backend/src/platform5e/infrastructure/http/security.py) y
[`database.py`](../../../../backend/src/platform5e/infrastructure/persistence/database.py).

| Variable | Para qué sirve | En producción |
| :--- | :--- | :--- |
| `DATABASE_URL` | Conexión a PostgreSQL en Neon. Sin ella, la API usa SQLite local | Obligatoria. Host con *pooling* y `sslmode=require` ([report.md 4.1](../../../../specs/005-atributos-calidad/report.md#41-configuración-y-variables-de-entorno-antes-de-desplegar)) |
| `CORS_ALLOWED_ORIGINS` | Orígenes del frontend, separados por comas | Obligatoria. Los cuatro orígenes `.tech` y `.dev` (con y sin `www`), validados el 11/12 por preflight ([QA-12](../QA-12/README.md)) |
| `LLM_PROVIDER` | `gemini`, `anthropic`, `openai` o `rules`. Sin definir: `gemini` si hay clave, si no `rules` | `gemini` ([`render-04`](render-04-environment-nombres.png) para el nombre; valor confirmado por Juan en el panel el 9/12/2026 (no aparece en las capturas)) |
| `LLM_API_KEY` | Clave del proveedor de IA. No existe `GEMINI_API_KEY` | Definida en Render (el 04/12/2026 `gemini: up` en `/health/dependencies`, [QA-04](../QA-04/README.md)) |
| `LLM_MODEL` | Modelo; opcional | `gemini-3.5-flash-lite`, el mismo que el modelo por defecto del código ([`render-04`](render-04-environment-nombres.png) para el nombre; confirmado por Juan en el panel el 9/12/2026). El 17/12/2026 se probó `gemini-3.8-flash` y se volvió a `gemini-3.5-flash-lite` el mismo día: en el plan gratuito respondía con 503, 429 y tiempos de espera, y la generación caía al generador por reglas |
| `LLM_BASE_URL` | Para proxies o servicios compatibles con OpenAI; opcional | No se espera |
| `LLM_TIMEOUT_SECONDS` | Tiempo de espera de cada operación de red con el proveedor; nunca pasa de `LLM_CALL_DEADLINE_SECONDS` | `60` ([`render-04`](render-04-environment-nombres.png) para el nombre; valor confirmado por Juan en el panel el 10/12/2026) |
| `LLM_CALL_DEADLINE_SECONDS` | Tiempo límite total de cada llamada a Gemini (60 por defecto y como máximo) | No se define: vale 60 por defecto |
| `LLM_TEMPERATURE` | Temperatura de las llamadas de texto; opcional | No está en la lista de `render-04`: se usan los valores por defecto |
| `TRUSTED_PROXIES` | Proxies cuyo `X-Forwarded-For` se acepta para resolver la IP del cliente (limitadores de QA-08 y QA-16) | **No está definida** ([`render-04`](render-04-environment-nombres.png)). Sin ella, el límite por IP de QA-16 podría contar la IP del proxy de Render en lugar de la de cada usuario (sección 8) |
| `EXPENSIVE_RATE_LIMIT_MAX_REQUESTS` y `EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS` | Límite por IP de las rutas costosas (QA-16; 60 por 60 s por defecto) | No está en la lista de `render-04`: se usan los valores por defecto (60 por 60 s) |
| `TOPIC_SEARCH_ENABLED` | Búsqueda de material por tema en Wikipedia | `True` ([`render-04`](render-04-environment-nombres.png) para el nombre; valor confirmado por Juan en el panel el 10/12/2026) |
| `MEDIA_GENERATION_ENABLED`, `IMAGE_MODEL`, `SPEECH_MODEL`, `SPEECH_VOICE` | Imágenes y voz con Gemini | No está en la lista de `render-04`: se usan los valores por defecto |
| `EMBEDDINGS_ENABLED`, `EMBEDDING_MODEL` | Embeddings de los fragmentos con Gemini (EN-013) | No está en la lista de `render-04`: se usan los valores por defecto |
| `GENERATION_REQUIRE_PLAN` | Exige un plan aprobado para crear un pedido (por defecto `true`) | No se cambia |
| `GENERATION_IMPLICIT_PLAN` | Solo para medir GEN-P4. **Nunca en `false` en Render** | No se define |
| `GENERATION_MAX_WORKERS`, `GENERATION_REQUEST_DEADLINE_SECONDS`, `GENERATION_SWEEP_INTERVAL_SECONDS`, `GENERATION_REGENERATION_WAIT_SECONDS` | Ejecución de los pedidos de generación | No está en la lista de `render-04`: se usan los valores por defecto |
| `TOPIC_COVERAGE_THRESHOLD`, `REVIEW_DUPLICATE_THRESHOLD` | Umbrales de QA-05 y REV-P3 | No está en la lista de `render-04`: se usan los valores por defecto (0,5 y 0,70) |
| `BOOTSTRAP_TEACHER_EMAIL`, `BOOTSTRAP_TEACHER_PASSWORD` | Cuenta inicial configurada en el servidor; opcional | No está en la lista de `render-04`: se usan los valores por defecto |
| `DEMO_CATALOG` | Solo pruebas | `false` ([`render-04`](render-04-environment-nombres.png) para el nombre; valor confirmado por Juan en el panel el 10/12/2026). Con `false` la API no siembra la cuenta de demostración; debe seguir así en producción |
| `PYTHON_VERSION` | Versión de Python que instala Render | `3.12.8` ([`render-04`](render-04-environment-nombres.png) para el nombre; valor confirmado por Juan en el panel el 9/12/2026 (no aparece en las capturas)) |

La lista de [`render-04`](render-04-environment-nombres.png) tiene 9 variables: `CORS_ALLOWED_ORIGINS`, `DATABASE_URL`, `DEMO_CATALOG`, `LLM_API_KEY`,
`LLM_MODEL`, `LLM_PROVIDER`, `LLM_TIMEOUT_SECONDS`, `PYTHON_VERSION` y `TOPIC_SEARCH_ENABLED`. Las demás no están
definidas en el servicio, salvo que vengan de un grupo de entorno (Environment Groups), que no aparece en las capturas.
`DEMO_CATALOG` está definida en producción con el valor `false`, así que la API no crea la cuenta de demostración al
arrancar.

Los nombres anteriores en español (`CORS_ORIGENES`, `IA_PROVEEDOR`, `IA_API_KEY`, `IA_MODELO`, `IA_URL_BASE`,
`IA_TIEMPO_MAX`, `BUSQUEDA_POR_TEMA`, `EP002_DOCENTE_EMAIL`, `EP002_DOCENTE_PASSWORD`, `CATALOGO_DEMO`) todavía se leen
si falta el nombre en inglés (`LEGACY_NAMES` en `settings.py`). Conviene comprobar en el panel que no quede ninguno.

## 3. Migraciones en Neon

- **Quién las aplica:** la API, al arrancar. Al cargarse
  [`database.py`](../../../../backend/src/platform5e/infrastructure/persistence/database.py), si `DATABASE_URL` es de
  PostgreSQL, crea el motor y llama a `apply_database_migrations`
  ([`migration_runner.py`](../../../../backend/src/platform5e/infrastructure/persistence/migration_runner.py)). Esa
  función lee los `.sql` de `database/migrations/` (relativo al directorio de trabajo, que en Render es `backend/`) en
  orden, aplica los que no estén en la tabla `schema_migrations` y registra cada versión.
- **Si una falla, la API no arranca:** con PostgreSQL, si no encuentra la carpeta de migraciones o una migración da
  error, el proceso se detiene antes de abrir el puerto y el deploy falla. Eso pasó el 04/12/2026 por otro motivo (la
  contraseña de Neon), según [QA-04](../QA-04/README.md).
- **Conexión a Neon:** el motor usa `pool_pre_ping=True` y `pool_recycle=240` (Neon suspende la base tras 5 min sin
  uso), sin sentencias preparadas (`prepare_threshold=None`, compatible con el *pooler* de Neon) y con
  `connect_timeout` de 15 s.
- **Hoy hay 11 migraciones**; la más reciente es `20261202000001_referents.sql`. El 04/12/2026, Neon tenía aplicadas
  `20261202000001`, `20261125000001` y `20261123000002` como las tres últimas ([QA-04](../QA-04/README.md)).
- **Extensión `vector`:** la primera migración la activa solo si está disponible. Se comprueba aparte en el SQL Editor
  de Neon con `SELECT extname FROM pg_extension;` (el 04/12/2026: `plpgsql` y `vector`).
- **Copia antes de una migración grande:** Neon permite crear una rama de la base antes de desplegar. Es tarea de
  Sergio (Neon). COMPLETAR si se usó en algún despliegue.

Comprobar las últimas migraciones aplicadas (SQL Editor de Neon, rama `production` según [ficha del 11/12](../QA-12/neon-database-20261211.md), base `neondb`):

```sql
SELECT version FROM schema_migrations ORDER BY version DESC LIMIT 3;
```

## 4. Reversión (rollback)

1. Render → servicio `plataforma-docente-api` → **Events**.
2. Elegir el último deploy estable anterior («Deploy live for `<commit>`») y pulsar **Rollback**.
3. Verificar con la sección 5.

- **Compatibilidad con la base:** Render revierte el código, no la base de datos. Revertir es seguro si las migraciones
  posteriores solo agregan tablas o columnas, como `20261202000001_referents.sql`. Si una migración cambia o borra
  columnas, el código anterior puede fallar: en ese caso hay que coordinar con Sergio antes de revertir.
- **Último deploy documentado:** `7af1cbe` (PR #110), en vivo el 12/12/2026 a las 8:34, iniciado a mano desde el
  panel ([`render-07`](render-07-events-20261212.png)).
- **Deploys anteriores documentados:** `ccc8c53` (PR #101), desplegado a mano el 9/12/2026 a las 21:34 (GMT-5)
  ([`render-05`](render-05-events.png)), y `6c63b3b` (PR #84, 28/11/2026), según
  [report.md, 4.5](../../../../specs/005-atributos-calidad/report.md#45-procedimiento-de-reversión-rollback-plan).
- **Frontend:** en Vercel se promueve el despliegue anterior a producción (Silvana).

## 5. Verificación después de desplegar

Comandos en PowerShell (solo lectura, una petición cada uno):

```powershell
curl.exe -s https://api.plataformadocente.tech/health
curl.exe -s https://api.plataformadocente.tech/health/dependencies
curl.exe -s -o NUL -w "%{http_code}`n" https://api.plataformadocente.tech/docs
```

| Comprobación | Resultado esperado | Última evidencia |
| :--- | :--- | :--- |
| `GET /health` | 200 `{"status":"ok"}` | 11/12/2026: HTTP 200 en `.tech` ([QA-12](../QA-12/README.md)) |
| `GET /health/dependencies` | 200 con `status: "ok"` y `database`, `gemini` y `wikipedia` en `up`; 503 solo si la base está caída | 04/12/2026: `ok`, `database` 551,5 ms, `gemini` 442,1 ms y `wikipedia` 539,8 ms ([QA-04](../QA-04/README.md); criterios en [QA-02](../../fiabilidad/QA-02/README.md)) |
| `GET /docs` | 200 (Swagger) | 12/12/2026: HTTP 200 en `.tech` ([salida](../QA-04/qa04-docs-downloads.txt)) |
| Cabeceras de seguridad (QA-08) | `x-content-type-options`, `content-security-policy` y `referrer-policy` | 11/12/2026 (hora de Lima): HTTP 200 y las tres cabeceras presentes en `.tech` ([salida](security-headers-tech-20261211.txt)). Se conserva la evidencia del 04/12 en [QA-04](../QA-04/README.md). |
| Dominio propio con HTTPS | `api.plataformadocente.tech` responde con certificado válido | 11/12/2026: HTTPS sin desactivar verificación TLS ([QA-12](../QA-12/README.md)) |
| Llamada autenticada | `GET /api/v1/downloads` con sesión → 200; sin sesión → 401 | 12/12/2026: sin sesión → 401 (ver [`qa04-docs-downloads.txt`](../QA-04/qa04-docs-downloads.txt)); con sesión, consulta autenticada de cursos 200 el 11/12 en [QA-12](../QA-12/README.md); `/downloads` con sesión pendiente |

## 6. Cambio de dominio a `.tech` (validado el 11/12/2026)

El 10/12 Juan añadió `api.plataformadocente.tech` en Render. La verificación pública del 11/12 confirmó DNS, acceso HTTPS y el funcionamiento del frontend con la API nueva. Los dominios `.dev` continúan activos durante la transición. Las capturas del panel del 09/12 (sección 7) se conservan como evidencia histórica.

- [x] **Vercel (Silvana):** dominios `plataformadocente.tech` y `www.plataformadocente.tech` configurados; www redirige con 308 al dominio principal.
- [x] **Render (Juan) y DNS (Sergio):** CNAME api → `plataforma-docente-api.onrender.com`; el dominio nuevo responde por HTTPS sin desactivar la verificación TLS y `GET /health` devuelve 200. El 12/12/2026, Custom Domains muestra `api.plataformadocente.dev` y `api.plataformadocente.tech` en «Verified» y «Certificate Issued» (2 de 2 dominios del plan; [`render-08`](render-08-custom-domains-20261212.png)).
- [x] **CORS (Juan):** los cuatro orígenes (.tech y .dev, con y sin www) responden 200 al preflight con su cabecera de origen correspondiente.
- [x] **Vercel (Silvana):** `VITE_API_URL=https://api.plataformadocente.tech`, redeploy completado, bundle apuntando a la API nueva e inicio de sesión y consulta de cursos verificados.
- [x] **Documentación:** [QA-12](../QA-12/README.md), README y report.md.
- [x] **Alias de Vercel:** redirección 308 hacia `plataformadocente.tech` validada el 12/12/2026; HTTP 200 en el destino y en la API `/health` ([QA-12](../QA-12/README.md), sección 6).
- [ ] **Retiro de dominios anteriores:** coordinar con el equipo el retiro de `.dev`, sin modificar todavía los orígenes CORS ni los registros DNS.

Evidencias y salidas reproducibles: [QA-12, sección 5](../QA-12/README.md).

## 7. Capturas

Tomadas por Juan desde el panel de Render el 9/12/2026 (`render-01` a `render-06`) y el 12/12/2026 (`render-07` y `render-08`), sin valores de variables, tokens ni `DATABASE_URL`. En
`render-01` se tapó a propósito el correo de Git Credentials.

| Captura | Qué muestra | Para |
| :--- | :--- | :--- |
| [`render-01`](render-01-build-deploy.png) `render-01-build-deploy.png` | Settings → Build & Deploy: repositorio, rama, root directory, build command, pre-deploy bloqueado, start command (cortado) y auto-deploy | Sección 2.2 |
| [`render-02`](render-02-health-check.png) `render-02-health-check.png` | Settings → Health Checks: Health Check Path `/health` | Sección 2.2 |
| [`render-03`](render-03-instancia-region.png) `render-03-instancia-region.png` | Cabecera del servicio: plan `Free`, runtime «Python 3», rama `main` y commit en vivo `ccc8c53`. No muestra la región | Sección 2.2 |
| [`render-04`](render-04-environment-nombres.png) `render-04-environment-nombres.png` | Environment con los **nombres** de las 9 variables y los valores ocultos | Sección 2.3 |
| [`render-05`](render-05-events.png) `render-05-events.png` | Detalle del último deploy (`ccc8c53`, estado, duración, disparador y log de arranque). No es la lista de Events con el botón Rollback | Secciones 2.2 y 4 |
| [`render-06`](render-06-custom-domain.png) `render-06-custom-domain.png` | Custom Domains con `api.plataformadocente.dev` verificado y el subdominio de Render habilitado | Secciones 1 y 2.2 |
| [`render-07`](render-07-events-20261212.png) `render-07-events-20261212.png` | 12/12/2026: Events con «Deploy live» de `7af1cbe` (PR #110) a las 8:34 y su «Deploy started», iniciado a mano desde el panel | Sección 4 |
| [`render-08`](render-08-custom-domains-20261212.png) `render-08-custom-domains-20261212.png` | 12/12/2026: Custom Domains con `api.plataformadocente.dev` y `api.plataformadocente.tech`, ambos «Verified» y «Certificate Issued» (2 de 2) | Sección 6 |

## 8. Limitaciones

- **Plan gratuito:** el servicio se suspende por inactividad y la primera petición después de la suspensión puede tardar
  50 s o más ([`render-05`](render-05-events.png)). Afecta a la primera carga de la demo y a cualquier medición de latencia en producción.
- **Sin Pre-Deploy command** en el plan gratuito: las migraciones dependen de que la API las aplique al arrancar.
- **Generaciones en el proceso:** si Render reinicia o suspende el servicio, los pedidos en curso se marcan
  `interrupted` (sección 1).
- **`TRUSTED_PROXIES` sin definir:** el límite por IP de QA-16 podría aplicarse a la IP del proxy de Render en lugar de a
  cada usuario. Lo coordina Juan con Sergio.

## 9. Evidencia relacionada

- [QA-02](../../fiabilidad/QA-02/README.md): diagnóstico de dependencias (`/health/dependencies`).
- [QA-04](../QA-04/README.md): comprobaciones en producción del 04/12/2026 (salud, Neon y flujo de usuario) y del 12/12/2026 (CI, protección de login, `/docs` y `/downloads` sin sesión).
- [QA-12](../QA-12/README.md): dominio propio con HTTPS.
- [report.md, sección 4](../../../../specs/005-atributos-calidad/report.md#4-lista-de-verificación-para-el-despliegue-checklist-de-producción):
  lista de verificación del despliegue.
