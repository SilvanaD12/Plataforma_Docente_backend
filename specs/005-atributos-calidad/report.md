# Informe Final de Atributos de Calidad — Sprint 2

[Ficha de Calidad](spec.md) · [Plan de Calidad](plan.md) · [Tareas](tasks.md)

**Proyecto:** Plataforma Docente  
**Ciclo:** Sprint 2 — Atributos de Calidad (Norma ISO/IEC 25010)  
**Fecha:** 16 de noviembre de 2026 (actualizado el 1 de diciembre de 2026 con QA-12 a QA-19; actualizado el 4 de diciembre de 2026 con la corrida 2 de QA-18; actualizado con QA-12 y QA-13 al 11 de diciembre de 2026)\
**Líder de Calidad y Equipo:** Juan Alegría (Líder), Yan Liu Dai, Sergio Celi Vértiz, Silvana Díaz  

---

## 1. Resumen Ejecutivo y Metodología

Durante el Sprint 2 se evaluó y reforzó la calidad del sistema **Plataforma Docente** bajo el modelo de calidad de producto de software **ISO/IEC 25010**, abarcando seis características fundamentales: **Adecuación Funcional**, **Confiabilidad**, **Seguridad**, **Usabilidad**, **Eficiencia de Desempeño** y **Portabilidad**.

Cada tarea contó con un escenario formalizado de seis partes (fuente, estímulo, entorno, artefacto, respuesta y medida), metas cuantitativas explícitas y verificación mediante pruebas automatizadas (unitarias, integración, e2e), evaluación Ragas con modelos jueces, análisis estático de dependencias y validaciones manuales en entornos reales de prueba.

Todas las métricas y evidencias registradas en este informe corresponden a resultados obtenidos y verificables en el repositorio.

---

## 2. Tabla Consolidada de Atributos de Calidad

| ID | Responsable | Atributo ISO 25010 | Escenario | Meta | Resultado Medido | ¿Cumple? | Evidencia |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| **QA-01** | Juan | N/A (Gestión) | Especificación y planificación formal de los atributos de calidad para el Sprint 2. | Ficha `spec.md`, `plan.md` y `tasks.md` en `specs/005-atributos-calidad/` con escenarios de 6 partes. | 11 escenarios estructurados con fuentes, estímulos, entornos, artefactos, respuestas y medidas verificables; dependencias trazadas en diagrama de flujo. | **Sí** | `specs/005-atributos-calidad/` (PR #46, commit `b7d2d2c`). |
| **QA-02** | Juan | Confiabilidad (Tolerancia a fallos y diagnóstico) | Diagnóstico de dependencias críticas en `GET /health/dependencies` (BD, Gemini, Wikipedia) sin consumir tokens. | Respuesta 200 siempre (503 solo si la BD está caída); `degraded` ante timeouts de 3 s; caché de 30 s; secretos censurados con `redact_secrets`. | 16 pruebas unitarias (`test_check_dependencies.py`) y 8 e2e (`test_dependency_health_api.py`) pasando (24/24); contrato OpenAPI con 32 rutas; caché de 30 s operativa. | **Sí** | `docs/evidence/fiabilidad/QA-02/` (ejecución del 05/12/2026: 24/24 pruebas y producción `ok` con las tres dependencias en `up`), `docs/api/openapi.json`, `backend/tests/unit/test_check_dependencies.py`, `backend/tests/e2e/test_dependency_health_api.py` (PR #49, commit `f073529`). |
| **QA-03** | Juan | Portabilidad / Compatibilidad | Exportación a Moodle XML de preguntas de `verdadero_falso` y `emparejamiento` (matching con ≥ 3 pares), además de opción múltiple. Importación real en Moodle 5.3.1. | Los 3 tipos se importan sin errores en Moodle 5.3.1; puntuaciones (100%/0%) y retroalimentaciones visibles. Matriz TA-006 documentada. | Importación real en sandbox Moodle 5.3.1 completada: 7 preguntas importadas (1 opción múltiple, 5 V/F, 1 matching de 6 pares), 0 errores. 11 pruebas unitarias del exportador y validador XML actualizados. Frontend actualizado. | **Sí** | `docs/compatibility/TA-006-matriz.md`, [`docs/evidence/interoperabilidad-lms/QA-03/`](../../docs/evidence/interoperabilidad-lms/QA-03/README.md) (README, 4 capturas + XML `qa03-20261115-moodle-all-types.xml`), PR #52 BE (`03c8ec4`) y PR frontend #23. |
| **QA-04** | Juan | N/A (Cierre) | Informe final de calidad y lista de verificación para el despliegue. | Tabla completa con resultados reales del repositorio; conclusiones por atributo; checklist de despliegue. | Documento `report.md` consolidado con los 11 escenarios, métricas objetivas del equipo y guía de despliegue a producción. | **Sí** | `specs/005-atributos-calidad/report.md` (este documento, PR #56). |
| **QA-05** | Yan | Adecuación Funcional | Rechazo de pedidos sin evidencia del tema (C-06 en Ragas). Generación de C-01 a C-05 con `faithfulness ≥ 0,90`. | C-06 rechazado con motivo y sin recursos; C-01 a C-05 generan; `faithfulness` promedio 0,97 (recuperado) y 0,98 (citado); C-04 0,85 por caso con contexto recuperado. Límite: filtro léxico. | C-06 rechazado con motivo y sin recursos; C-01 a C-05 generan con Gemini (5/5). `faithfulness` promedio: 0,97 (recuperado) y 0,98 (citado). Por caso con contexto recuperado: C-01 1,00, C-02 1,00, C-03 1,00, C-04 0,85, C-05 1,00 (C-04 queda en 0,85; con contexto citado alcanza 0,92). `answer_relevancy` 0,95. | **Sí (en promedio)** | `docs/evidence/calidad-ia/QA-05/` (resúmenes de Ragas, puntajes por caso y `expectations.jsonl`) y PR #57. |
| **QA-06** | Yan | Eficiencia de Desempeño | Tiempo de respuesta en creación de pedido con 5 secuencias concurrentes (p95 < 500 ms) y timeout de llamadas a Gemini (≤ 60 s). | p95 del `POST` < 500 ms con 5 solicitudes simultáneas; llamadas a Gemini interrumpidas si superan 60 s. | POST `POST /api/v1/generation-requests`: p50 80 ms, p95 96 ms, máximo 99 ms con 5 docentes (5 de 5 con HTTP 202). Límite de 60 s probado con un proveedor simulado (17 pruebas en `test_llm_call_deadline.py`), no medido con Gemini real. | **Sí** | `docs/evidence/carga-y-concurrencia/QA-06/` (`load-rules-20261116T063405Z.json`) y PR #58. |
| **QA-07** | Sergio | Adecuación Funcional | Recuperación RAG híbrida con `pgvector` HNSW + BM25 sobre corpus T067 (`C-01` a `C-05`). Aislamiento de documentos distractores. | `context_recall ≥ 0,60` con pgvector. 0 fragmentos del documento distractor en los resultados de C-01 a C-05. | Evaluación Ragas con `gemini-3.8-flash`: `context_recall = 0,6000` (`0,60`), `faithfulness = 0,9778`, `answer_relevancy = 0,8972`, `context_precision = 0,5758`. Trazabilidad I22 = 5/5. 0 fragmentos del distractor recuperados (0 / 40). | **Sí** | `docs/evidence/calidad-ia/QA-07/summary.md`, PR #51 (`c23c904`), PR follow-up #54 (`c507e47`). |
| **QA-08** | Sergio | Seguridad | Protección contra fuerza bruta en inicio de sesión, cabeceras HTTP defensivas y auditoría de dependencias. | 429 con `Retry-After` al 6.º intento fallido en 15 min sin revelar si el usuario existe. Cabeceras `nosniff`, `CSP`, `Referrer-Policy`. `pip-audit` limpio. | Pruebas e2e aprobadas en `test_auth_security.py` (429 con `Retry-After` al 6.º fallo consecutivo para la misma IP/correo con reserva atómica). Cabeceras presentes en respuestas. `pip-audit` integrado en CI sin vulnerabilidades altas. | **Sí** | `backend/src/platform5e/infrastructure/http/security.py`, `backend/tests/e2e/test_auth_security.py`, `.github/workflows/backend-ci.yml` (PR #50 y PR #54). |
| **QA-09** | Silvana | Usabilidad / Accesibilidad | Accesibilidad WCAG 2.1 AA en todas las vistas de la aplicación y recorrido completo solo con teclado. | 0 violaciones serias o críticas detectadas por axe. Recorrido completo con teclado sin bloqueos y con foco visible. | 8 vistas escaneadas con `@axe-core/playwright` (`accessibility.spec.ts`) con 0 violaciones serias o críticas. Flujo completo por teclado (Login → Curso → Unidad → Exportar Moodle XML) con `:focus-visible` verificado. | **Sí** | PR #21 de `Plataforma_Docente_frontend` integrado en `main`. |
| **QA-10** | Silvana | Eficiencia de Desempeño y Seguridad | Presupuesto de JavaScript inicial y auditoría de vulnerabilidades npm en el frontend. | JavaScript inicial < 200 kB comprimido (gzip). CI falla si se excede el presupuesto o si `npm audit` detecta vulnerabilidades altas/críticas. | Carga diferida implementada (`React.lazy` y `Suspense`). JavaScript inicial medido: **63 177 bytes gzip** (~63,2 kB, 31,6 % del límite de 200 kB). `npm audit` reporta 11 vulnerabilidades moderadas y 0 altas o críticas (código 0 en CI). | **Sí** | PR #22 de `Plataforma_Docente_frontend` integrado en `main`. |
| **QA-11** | Juan | Adecuación Funcional | Verificación frase por frase de guiones de audio (`audio_detonante` y `podcast_resumen`). Reverificación de recursos aprobados al leerlos. | Cada frase sustantiva respaldada exclusivamente en los fragmentos citados; frase sin respaldo deja el recurso `insufficient` con motivo detallado. Regla sube a v2. Audios aprobados con v1 se reverifican al leer. | `VERIFICATION_RULE_VERSION = 2`. Función `_check_audio_script` valida guiones frase a frase exclusivamente contra fragmentos citados. `upgrade_resource_verification` reverifica audios antiguos. 12 pruebas unitarias pasando en `test_audio_sentence_verification.py`. | **Sí** | `docs/evidence/calidad-ia/QA-11/` (ejecución del 05/12/2026: 12/12 pruebas); PR #55 del backend integrado en `main`. |
| **QA-12** | Juan (backend), Silvana (frontend) y Sergio (dominio) | Portabilidad / Seguridad | Dominio propio con HTTPS: `.tech` en Vercel y Render; `.dev` permanece en transición. | Certificado válido en ambos; `GET https://api.plataformadocente.tech/health` responde 200; redirección permanente de HTTP a HTTPS; 0 advertencias de contenido mixto; la dirección `.vercel.app` ya no se usa. | Histórico `.dev`: 7/7 comprobaciones (18/11 y 04/12). Migración (11/12): DNS, TLS, `/login` y `/health` 200, redirecciones 301/308, CORS para cuatro orígenes, bundle `.tech`, consulta autenticada de cursos 200 y sin errores visibles en esa vista. El 12/12 se verificó que el alias `.vercel.app` redirige con 308 a `.tech`, con HTTP 200 en el destino y en la API `/health`. Retiro de `.dev` pendiente de coordinación. | **Sí (histórico); migración y alias validados** | [QA-12: evidencia histórica y migración](../../docs/evidence/despliegue-y-mantenibilidad/QA-12/README.md), [validación del alias (12/12)](../../docs/evidence/despliegue-y-mantenibilidad/QA-12/alias-vercel-20261212.txt) y [PR #108](https://github.com/SilvanaD12/Plataforma_Docente_backend/pull/108) |
| **QA-13** | Silvana | Mantenibilidad | Limpieza de ramas remotas integradas y borrado automático de ramas al fusionar un PR. | 0 ramas remotas ya integradas en `main` (sin contar `main` ni `origin/HEAD`); «Automatically delete head branches» activado en ambos repositorios. | Verificación del 11/12/2026: 0 ramas remotas integradas pendientes en backend y frontend. Solo permanece main y el borrado automático está activado en ambos repositorios. | **Sí** | [Evidencia de QA-13](../../docs/evidence/despliegue-y-mantenibilidad/QA-13/README.md) y [PR #109](https://github.com/SilvanaD12/Plataforma_Docente_backend/pull/109) |
| **QA-14** | Silvana | Usabilidad / Eficiencia de desempeño | Auditoría Lighthouse de las pantallas principales, en local y en producción. | Escritorio: Rendimiento ≥ 90, Accesibilidad ≥ 95, Buenas prácticas ≥ 90 y SEO ≥ 90. Móvil: Rendimiento ≥ 80. | Producción (19/11/2026, 4 pantallas × escritorio y móvil): Rendimiento 95–100, Accesibilidad 98–100, Buenas prácticas 100, SEO 91. LCP en escritorio de 550 a 1181 ms y en móvil de 1651 a 2762 ms; TBT 0 ms. | **Sí** | `Plataforma_Docente_frontend/docs/evidence/usabilidad-y-accesibilidad/QA-14/` (README, informes locales e informes de producción en zip) y Frontend CI #87. |
| **QA-15** | Sergio | Seguridad | Pruebas de inyección SQL en las rutas con entrada del usuario, análisis estático y pruebas e2e con cargas de inyección. | X = 1 − A/B = 1; 0 hallazgos altos de Bandit y Semgrep; pruebas e2e de inyección en verde. | 5 rutas probadas con comillas, comentarios SQL y operadores lógicos: 0 inyecciones, 0 errores 500 y aislamiento entre docentes (X = 1 − 0/5 = 1). Bandit: 0 altos (3 avisos B608 revisados). Semgrep: 0 bloqueantes. `test_sql_injection.py`: 2 pruebas en verde. La corrida con `sqlmap` del plan no tiene evidencia guardada. | **Sí** (sin `sqlmap`) | `docs/evidence/seguridad/QA-15/` (`summary.md`, `bandit.txt`, `semgrep.txt`, `pytest-sqli.txt`). |
| **QA-16** | Sergio | Fiabilidad | Límite por IP en las 7 rutas costosas y límite de tamaño del cuerpo; ráfaga de carga con el locustfile de QA-17. | 429 con `Retry-After`; 413 sobre 25 MB (subida) y 1 MB (JSON); durante la ráfaga, X = A/B = 1 en `/health` y el proceso no se reinicia. | Ráfaga del 19/11/2026: `/health` respondió 19 816 de 19 816 consultas sin error (X = 1,00; media 106 ms, p95 160 ms). El exceso de pedidos se rechazó con 429 (837 de 897 `POST /generation-requests`). Pruebas e2e del 429 y del 413: 2 en verde. | **Sí** | `docs/evidence/estres-y-disponibilidad/QA-16/` (`summary.md`, `burst.html`, CSV de Locust y `pytest-qa16.txt`). |
| **QA-17** | Yan | Eficiencia de desempeño | Concurrencia con Locust: 10, 25, 50 y 100 docentes simultáneos durante 3 minutos por escalón, en la pila local. | Capacidad = máximo de usuarios con p95 < 1 s y errores < 1 %. | Con 100 usuarios: 50,2 peticiones/s, p95 más alto 77 ms y 0 % de errores (0 de 9028). Media de 17,8 ms en las rutas reales. No se alcanzó el límite: capacidad ≥ 100 usuarios. | **Sí** | `docs/evidence/carga-y-concurrencia/QA-17/` (informes HTML y CSV de Locust por escalón, `docker stats`). |
| **QA-18** | Juan | Eficiencia de desempeño / Fiabilidad | Punto de quiebre con JMeter en escalones de 50 a 800 hilos y recuperación de `/health` al terminar la carga. | Punto de quiebre = primer escalón con p95 > 5 s o errores > 5 %; peticiones por segundo del último escalón que cumple; `/health` responde 200 en < 1 s en menos de 10 s. | Corrida 1 (base, 18/11): cumplen 50, 100 y 200 hilos (50,12 req/s, p95 3 236 ms, 0,07 % err); quiebre en 400 hilos (p95 12 525 ms); 0 errores 5xx; recuperación 0,00 s (227,4 ms). Corrida 2 (con QA-16, 04/12): cumplen 50, 100 y 200 hilos (63,75 req/s, p95 1 739 ms, 0,08 % err); quiebre en 400 hilos (p95 15 469 ms); 0 errores 5xx; 1 059 respuestas 429 (`1 018 RATE_LIMIT_EXCEEDED`, `41 TOO_MANY_ACTIVE_REQUESTS`); recuperación 0,00 s (354,2 ms). Control sin límite en el mismo commit (`run2c`): 48,15 req/s en 200 hilos (p95 3 398 ms), quiebre en 400 hilos (p95 17 913 ms), recuperación 0,00 s. | **Sí** | `docs/evidence/estres-y-disponibilidad/QA-18/` (`summary.md`, `run1-*`, `run2c-*`, `run2-*`). |
| **QA-19** | Juan | N/A (Cierre) | Informe final con las medidas ISO/IEC 25023 de QA-01 a QA-19. | Tabla con medida, fórmula, valor medido, meta, cumplimiento y evidencia; sin resultados inventados; lo no medido queda como pendiente. | Tabla de la sección 2.1 y conclusión final de la sección 3.7. | **Sí** | Este documento. |


### 2.1. Medidas ISO/IEC 25023 (QA-12 a QA-18)

| ID | Medida ISO/IEC 25023 | Fórmula | Valor medido | Meta | ¿Cumple? | Evidencia |
| :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| **QA-12** | Comprobaciones del dominio con HTTPS (sin medida 25023 asignada en la ficha) | X = A/B (A = comprobaciones cumplidas, B = comprobaciones) | X = 7/7 = 1 (medición histórica `.dev`); la migración y el alias se validaron el 11/12 y 12/12; no se recalcula el índice para `.tech` porque no se repitió toda la matriz histórica. | X = 1 | **Sí (histórico)** | [QA-12](../../docs/evidence/despliegue-y-mantenibilidad/QA-12/README.md) |
| **QA-13** | Ramas integradas pendientes (sin medida 25023 asignada en la ficha) | A = ramas remotas integradas en `main`, sin `main` ni `origin/HEAD` | A = 0 en backend y A = 0 en frontend (11/12/2026) | A = 0 y borrado automático activo | **Sí** | [Evidencia de QA-13](../../docs/evidence/despliegue-y-mantenibilidad/QA-13/README.md) y [PR #109](https://github.com/SilvanaD12/Plataforma_Docente_backend/pull/109) |
| **QA-14** | UAc-1-G Accesibilidad para usuarios con discapacidad | Puntaje de accesibilidad de Lighthouse | 98–100 en producción (escritorio y móvil) | ≥ 95 (escritorio) | **Sí** | `Plataforma_Docente_frontend/docs/evidence/usabilidad-y-accesibilidad/QA-14/` |
| **QA-14** | PTb-1-G Tiempo medio de respuesta | LCP medio por pantalla | Escritorio: 772 ms (550–1181). Móvil: 1936 ms (1651–2762) | Registrar LCP; Rendimiento ≥ 90 escritorio y ≥ 80 móvil | **Sí** | Ídem |
| **QA-15** | SCo-1-G Controlabilidad del acceso; SIn-2-G Prevención de corrupción de datos internos | X = 1 − A/B (A = rutas con inyección confirmada, B = rutas probadas) | X = 1 − 0/5 = 1 | X = 1 | **Sí** (sin `sqlmap`) | `docs/evidence/seguridad/QA-15/` |
| **QA-16** | RAv-1-G Disponibilidad del sistema; RFt-1-G Prevención de fallos | X = A/B (A = respuestas 200 de `/health` durante la ráfaga, B = consultas a `/health`) | X = 19 816 / 19 816 = 1,00 | X = 1 | **Sí** | `docs/evidence/estres-y-disponibilidad/QA-16/` |
| **QA-17** | PTb-1-G Tiempo medio de respuesta | Media en ms de las rutas reales por escalón | 21,2 / 18,2 / 17,0 / 17,8 ms con 10 / 25 / 50 / 100 usuarios | p95 < 1 s | **Sí** | `docs/evidence/carga-y-concurrencia/QA-17/` |
| **QA-17** | PTb-5-G Rendimiento medio | Peticiones por segundo por escalón | 5,2 / 13,0 / 25,8 / 50,2 peticiones/s | Registrar | **Sí** | Ídem |
| **QA-17** | PCa-2-G Capacidad de acceso de usuarios | Máximo de usuarios con p95 < 1 s y errores < 1 % | ≥ 100 usuarios (p95 más alto 77 ms, 0 % de errores) | Registrar el máximo | **Sí** | Ídem |
| **QA-18** | PCa-1-G Capacidad de procesamiento de transacciones | Peticiones por segundo del último escalón que cumple (p95 ≤ 5 s y errores ≤ 5 %) | Corrida 2 (con QA-16): 63,75 peticiones/s con 200 hilos; quiebre en 400 hilos (p95 15 469 ms). Control sin límite (`run2c`): 48,15 peticiones/s con 200 hilos; quiebre en 400 hilos (p95 17 913 ms). Corrida 1 base: 50,12 peticiones/s | Registrar el punto de quiebre | **Sí** | `docs/evidence/estres-y-disponibilidad/QA-18/` |
| **QA-18** | RRe-1-G Tiempo medio de recuperación | Segundos hasta que `/health` vuelve a 200 en < 1 s | 0,00 s en corrida 2 con QA-16 (sondeo 1: 200 en 354,2 ms), en control `run2c` (0,00 s; 286,6 ms) y en corrida 1 (0,00 s; 227,4 ms) | < 10 s | **Sí** | Ídem |

Todas las mediciones de QA-15 a QA-18 se hicieron en la pila local (generador por reglas, sin Gemini); QA-12 y QA-14 se midieron en producción.

En QA-18, las 63,75 peticiones/s de la corrida 2 (un 32 % más que las 48,15 del control `run2c`) no significan más capacidad de trabajo. Con el límite, el sistema aceptó 340 pedidos de generación en toda la corrida, frente a 603 sin límite, y los 1 018 rechazos `429 RATE_LIMIT_EXCEEDED` también cuentan como peticiones por segundo: el middleware los responde antes de que el pedido llegue a la generación (`docs/evidence/estres-y-disponibilidad/QA-18/run2-endpoints.md`, `run2c-endpoints.md` y `summary.md`).

---

## 3. Conclusiones por Atributo de Calidad (ISO/IEC 25010)

### 3.1. Adecuación Funcional
- **Completitud y Corrección:** La plataforma amplió su compatibilidad de exportación a tres tipos de reactivos en Moodle XML (opción múltiple, verdadero/falso y emparejamiento con validación de al menos tres pares).
- **Precisión RAG y Anclaje:** La búsqueda híbrida con `pgvector` (QA-07) demostró un `context_recall` de 0,6000 y una fidelidad (`faithfulness`) de 0,9778 con Gemini 3.8 Flash, garantizando aislamiento total del documento distractor (0 fragmentos ajenos de 40 recuperados).
- **Rigor en Contenido Multimedia:** Mediante QA-11 (integrado en PR #55), los recursos de audio (`audio_detonante` y `podcast_resumen`) cuentan con verificación frase por frase respaldada exclusivamente en los fragmentos citados, evitando alucinaciones narrativas en cápsulas de audio y actualizando de forma transparente recursos legados mediante la regla v2.
- **Rechazo ante Temas no Cubiertos (QA-05):** El caso C-06 ya se rechaza con motivo explicativo y sin recursos cuando el material no cubre el tema pedido (QA-05). Lo pendiente identificado incluye: el filtro actual es léxico (puede rechazar pedidos válidos si usan sinónimos ausentes del material), el caso individual C-04 quedó en 0,85 de `faithfulness` con contexto recuperado (por debajo del 0,90 por caso, aunque el promedio general de 0,97 cumple la meta), y queda pendiente medir el filtro con la búsqueda híbrida en producción.

### 3.2. Confiabilidad
- **Tolerancia a Fallos y Diagnóstico:** Se introdujo la ruta `GET /health/dependencies` (QA-02) que ejecuta sondas concurrentes de bajo costo (PostgreSQL, Gemini y Wikipedia) con timeout estricto de 3 segundos por dependencia y caché de 30 segundos. El sistema degrada su estado sin caerse, retornando HTTP 200 informativo y reservando HTTP 503 exclusivamente ante indisponibilidad de la base de datos principal.

### 3.3. Seguridad
- **Protección contra Abusos y Fuerza Bruta:** El endpoint de inicio de sesión incorpora limitación de tasa (QA-08) que bloquea al sexto intento fallido en una ventana de 15 minutos respondiendo HTTP 429 con cabecera `Retry-After`, con reserva atómica de intentos y sin revelar la existencia del correo electrónico.
- **Cabeceras Defensivas:** Todas las respuestas HTTP del backend incluyen cabeceras de protección estándar de la industria (`X-Content-Type-Options: nosniff`, `Content-Security-Policy: frame-ancestors 'none'`, `Referrer-Policy: strict-origin-when-cross-origin`).
- **Cadena de Suministro Segura:** Las dependencias tanto de backend (`pip-audit`) como de frontend (`npm audit --audit-level=high`) están integradas en los flujos de integración continua (CI) de GitHub Actions, reportando cero vulnerabilidades altas o críticas.

### 3.4. Usabilidad y Accesibilidad
- **Accesibilidad Universal (WCAG 2.1 AA):** El frontend alcanzó cero violaciones serias o críticas evaluadas mediante `@axe-core/playwright` sobre las 8 pantallas principales del sistema (QA-09).
- **Operabilidad Exclusiva por Teclado:** Se validó de forma automatizada que un usuario puede completar el flujo pedagógico completo (inicio de sesión, selección de curso, ingreso a la unidad y descarga de la exportación Moodle XML) utilizando únicamente el teclado (`Tab` y `Enter`), con retroalimentación de foco visible (`:focus-visible`) en todo momento.

### 3.5. Eficiencia de Desempeño
- **Optimización de Bundle Web:** Gracias a la división de código en rutas con `React.lazy` y `Suspense` (QA-10), el tamaño de JavaScript inicial transferido se redujo a **63 177 bytes comprimido (gzip)** (~63,2 kB), consumiendo solo el 31,6 % del presupuesto de rendimiento fijado en 200 kB.
- **Control de Latencia y Tiempos de Respuesta (QA-06):** El endpoint de creación de pedidos respondió con p50 de 80 ms, p95 de 96 ms y máximo de 99 ms ante 5 docentes concurrentes (cumpliendo la meta de p95 < 500 ms). Se configuró el límite de ejecución estricto de 60 segundos por llamada (`LLM_CALL_DEADLINE_SECONDS`) probado con un proveedor simulado (17 pruebas).

### 3.6. Portabilidad
- **Interoperabilidad LMS:** Se comprobó de forma empírica y automatizada la compatibilidad con Moodle versión 5.3.1 (QA-03). La exportación de cuestionarios XML respeta la taxonomía del estándar, procesa entidades HTML adecuadamente y mapea las calificaciones porcentuales exactas requeridas por Moodle.


### 3.7. Conclusión Final

De los 19 escenarios del Sprint 2, 18 cumplen su meta (QA-15 con un pendiente menor) y QA-05 cumple en promedio. Los resultados medidos muestran:

- **Seguridad y fiabilidad:** sin inyecciones SQL en las rutas probadas (QA-15), disponibilidad de 1,00 durante una ráfaga con límite por IP (QA-16) y recuperación inmediata tras el punto de quiebre (QA-18).
- **Eficiencia de desempeño:** capacidad de al menos 100 usuarios con p95 de 77 ms (QA-17) y punto de quiebre en 400 hilos, con 63,75 peticiones/s en el último escalón que cumple en la corrida 2 con QA-16 (control sin límite `run2c`: 48,15 peticiones/s; corrida 1 base: 50,12 peticiones/s) (QA-18). Ese aumento no es más capacidad: el límite rechaza parte de los pedidos de generación (340 aceptados frente a 603) y esos rechazos también cuentan como peticiones.
- **Usabilidad:** accesibilidad de 98 a 100 en Lighthouse (QA-14) y 0 violaciones serias en axe (QA-09).
- **Mantenibilidad y portabilidad:** dominio propio con HTTPS (QA-12) y repositorios sin ramas integradas pendientes (QA-13).

**Pendientes registrados (no medidos):**
- QA-15: corrida con `sqlmap` indicada en el plan.
- Las pruebas de carga se hicieron en la pila local; no se midió la capacidad del plan gratuito de Render y Neon.

---

## 4. Lista de Verificación para el Despliegue (Checklist de Producción)

Esta lista debe verificarse de manera previa, durante y posterior al despliegue en los entornos de producción (**Neon PostgreSQL**, **Render Backend** y **Vercel Frontend**):

### 4.1. Configuración y Variables de Entorno (Antes de desplegar)
- [x] `LLM_TIMEOUT_SECONDS`: En Render, configurar `LLM_TIMEOUT_SECONDS = 60` antes de desplegar (QA-06; configurado y verificado en 60 s).
- [x] `LLM_CALL_DEADLINE_SECONDS`: Límite máximo de pared por llamada a Gemini fijado en 60 s. No se define en Render: el valor por defecto es 60 s y el código no permite más de 60 (`backend/src/platform5e/infrastructure/settings.py`).
- [x] `DATABASE_URL`: Cadena de conexión PostgreSQL hacia Neon (host con pooling, `-pooler`) con SSL habilitado (`sslmode=require`). Comprobado el 04/12/2026: `GET /health/dependencies` responde `database: up` (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`). Neon solo acepta conexiones cifradas, así que una conexión correcta usa SSL.
- [x] `LLM_API_KEY`: Clave de API de Gemini (el backend lee `LLM_API_KEY`; no existe `GEMINI_API_KEY`). Definida en Render; el 04/12/2026 `GET /health/dependencies` responde `gemini: up` («metadatos del modelo obtenidos») (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`). Esa comprobación no consume tokens y no mide la cuota.
- [x] `LLM_PROVIDER`: Fijado en `gemini` para entornos desplegados (`rules` reservado para pruebas locales y CI). Confirmado el 09/12/2026 en Render → Environment: `gemini` (evidencia: `docs/evidence/despliegue-y-mantenibilidad/render/`).
- [x] **Tokens de sesión:** no requieren clave de firma (no existe `SECRET_KEY`). El backend genera un token aleatorio por sesión (`secrets.token_urlsafe`) y guarda solo su huella SHA-256 (`backend/src/platform5e/application/services/accounts/account_service.py`).
- [x] `CORS_ALLOWED_ORIGINS`: Desde el 11/12/2026, Render admite `https://plataformadocente.tech`, `https://www.plataformadocente.tech`, `https://plataformadocente.dev` y `https://www.plataformadocente.dev`. El preflight devolvió 200 con su origen correspondiente para los cuatro (QA-12).

### 4.2. Infraestructura y Base de Datos
- [x] Extensión `vector` habilitada en Neon:
  ```sql
  CREATE EXTENSION IF NOT EXISTS vector;
  ```
  Comprobado el 04/12/2026 en el SQL Editor de Neon: `SELECT extname FROM pg_extension;` devuelve `plpgsql` y `vector` (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`). Hacía falta comprobarlo aparte, porque la migración `20261029000001_unified_schema.sql` la activa solo si está disponible y un arranque correcto no lo demuestra.
- [x] Tablas y esquemas de base de datos migrados: el backend aplica al arrancar las migraciones pendientes de `backend/database/migrations` (`migration_runner.py`) y no abre el puerto si alguna falla. El 04/12/2026 arrancó y `GET /health` responde 200, y en Neon las últimas versiones de `schema_migrations` son `20261202000001` (referentes, PR #88), `20261125000001` y `20261123000002` (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`).
- [ ] Índice vectorial HNSW `ep002_fragmentos_embedding_hnsw` en la tabla de fragmentos. Pendiente de comprobar en Neon (Sergio) con `SELECT indexname FROM pg_indexes WHERE indexname = 'ep002_fragmentos_embedding_hnsw';` (se crea solo si existe `vector`).
- [x] Verificación de conectividad desde el contenedor de Render hacia Neon: `database: up` (551,5 ms) en `GET /health/dependencies` el 04/12/2026 (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`).

### 4.3. Pipeline de Integración Continua (CI/CD)
- [x] Tubería `Backend CI` en verde en GitHub Actions. Comprobado el 12/12/2026 sobre `main`: run #315, commit `7af1cbe` (merge del PR #110), Success en 8 min 26 s, con los jobs `backend` y `Static Security Analysis (Bandit & Semgrep)` en verde ([captura](../../docs/evidence/despliegue-y-mantenibilidad/QA-04/qa04-backend-ci-main.png)). Los cuatro pasos están en el job `backend` de `.github/workflows/backend-ci.yml`:
  - Exportación OpenAPI coincide con `docs/api/openapi.json` (paso «OpenAPI export matches docs/api/openapi.json»).
  - Auditoría de dependencias con `pip-audit` (paso «Audit Python dependencies (pip-audit)»; falla ante cualquier vulnerabilidad conocida, no solo las altas).
  - Cobertura de código ≥ 80 % en capas de dominio y aplicación (`--cov=platform5e.domain --cov=platform5e.application --cov-fail-under=80`).
  - Pruebas e2e sobre SQLite y PostgreSQL aprobadas (pasos «End-to-end tests over HTTP with SQLite» y «End-to-end over HTTP with PostgreSQL»).
- [x] Tubería `Frontend CI` en verde en GitHub Actions. Comprobado el 12/12/2026 sobre `main`: run #133, commit `f80eb95` (merge del PR #48), Success en 1 min 53 s, con los jobs `frontend` y `e2e` en verde ([captura](../../docs/evidence/despliegue-y-mantenibilidad/QA-04/qa04-frontend-ci-main.png)). Pasos en `.github/workflows/frontend-ci.yml` de ese commit:
  - Compilación de Vite exitosa (`npm run build`, job `frontend`).
  - Script `check-initial-bundle.mjs` valida JavaScript inicial < 200 kB gzip (`npm run check:bundle`, presupuesto de 200 000 bytes, job `frontend`).
  - Auditoría `npm audit --audit-level=high` con cero vulnerabilidades altas o críticas (job `frontend`).
  - Pruebas de accesibilidad Playwright aprobadas (`e2e/accessibility.spec.ts` con axe, en el job `e2e` con la API simulada). El job `frontend` también corre Lighthouse CI, que exige accesibilidad ≥ 0,95 en `/login` y `/registro`.

### 4.4. Verificaciones Post-Despliegue (Smoke Tests)
- [x] **Liveness Probe:**
  ```http
  GET /health
  ```
  Debe retornar HTTP 200 con `{"status": "ok"}`.
  Comprobado el 04/12/2026 en `https://api.plataformadocente.dev/health`: `{"status":"ok"}` (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`).
- [x] **Dependency Probe (QA-02):**
  ```http
  GET /health/dependencies
  ```
  Debe retornar HTTP 200 con `status: "ok"` (`degraded` si algún servicio está `down` o `slow`) y cada comprobación (`database`, `gemini` y `wikipedia`) en `up`. Los otros estados posibles de una comprobación son `slow`, `down` y `not_configured`.
  Comprobado el 04/12/2026: `status: "ok"`, con `database` (551,5 ms), `gemini` (442,1 ms) y `wikipedia` (539,8 ms) en `up` (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`).
- [x] **Cabeceras de Seguridad (QA-08):**
  Inspeccionar que la respuesta incluya:
  - `X-Content-Type-Options: nosniff`
  - `Content-Security-Policy: frame-ancestors 'none'`
  - `Referrer-Policy: strict-origin-when-cross-origin`

  Comprobado el 04/12/2026 en `https://api.plataformadocente.dev/health`: las tres cabeceras están presentes (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`).
- [x] **Protección de Login (QA-08):**
  Comprobar que, tras 5 intentos fallidos con el mismo correo, el sexto responda HTTP 429 `TOO_MANY_LOGIN_ATTEMPTS` con `Retry-After` (ventana de 15 minutos).
  Comprobado el 12/12/2026 (hora de Lima) en `POST https://api.plataformadocente.tech/api/v1/sessions` con un correo ficticio sin cuenta: intentos 1 a 5 → 401 e intento 6 → 429. Un séptimo intento devolvió 429 con `retry-after: 880` y código `TOO_MANY_LOGIN_ATTEMPTS` (evidencia: [salida](../../docs/evidence/despliegue-y-mantenibilidad/QA-04/qa04-login-429.txt) y [captura](../../docs/evidence/despliegue-y-mantenibilidad/QA-04/qa04-login-429.png)).
- [ ] **Flujo de Usuario Básico:**
  - Iniciar sesión como docente.
  - Subir un material de prueba en una unidad.
  - Generar un reactivo con Gemini.
  - Revisar y aprobar recursos (incluyendo audio detonante y preguntas Moodle).
  - Descargar el archivo Moodle XML y validar su estructura.

  Avance del 04/12/2026 (evidencia: `docs/evidence/despliegue-y-mantenibilidad/QA-04/`): material procesado, secuencia generada desde un plan, 8 recursos aprobados y un Moodle XML bien formado con 2 preguntas de opción múltiple. Falta el audio detonante.

### 4.5. Procedimiento de Reversión (Rollback Plan)
Los tres puntos son un **procedimiento documentado (no ejecutado en producción)**; el detalle está en la [sección 4 del README de Render](../../docs/evidence/despliegue-y-mantenibilidad/render/README.md#4-reversión-rollback).

- [ ] **Reversión en Render** (procedimiento documentado, no ejecutado en producción): Si el servicio backend presenta errores fatales, revertirlo de inmediato con **Rollback** en Render → Events, eligiendo el último deploy estable anterior. El último deploy estable es `7af1cbe` (PR #110), en vivo el 12/12/2026; los anteriores documentados son `ccc8c53` (PR #101, 09/12/2026) y `6c63b3b` (PR #84, 28/11/2026). La migración de referentes (`20261202000001_referents.sql`) solo agrega una tabla, así que el código anterior puede convivir con ella.
- [ ] **Reversión en Vercel** (procedimiento documentado, no ejecutado en producción): Desplegar instantáneamente el alias de producción a la versión de compilación anterior.
- [ ] **Compatibilidad de Datos** (procedimiento documentado, no ejecutado en producción): Las modificaciones de verificación (regla v2 de QA-11) son retrocompatibles y no alteran destructivamente las columnas existentes en la base de datos; la función `upgrade_resource_verification` mantiene compatibilidad con recursos legados sin verificación.

### 4.6. Dominio Propio con HTTPS (QA-12)

La evidencia histórica del dominio `.dev` (18/11 y 04/12/2026) se conserva en [QA-12](../../docs/evidence/despliegue-y-mantenibilidad/QA-12/README.md). El 11/12/2026 se validó la migración a `.tech`; ambos dominios permanecen activos.

- [x] **DNS (Name.com):** A de `plataformadocente.tech` → `216.198.79.1`; CNAME www → `57ee545a411b118f.vercel-dns-017.com`; CNAME api → `plataforma-docente-api.onrender.com`.
- [x] **Render:** `https://api.plataformadocente.tech` responde por HTTPS, `GET /health` en 200. CORS admite los cuatro orígenes de la sección 4.1.
- [x] **Vercel:** `https://plataformadocente.tech` en producción; www redirige con 308. Variable `VITE_API_URL=https://api.plataformadocente.tech`, redeploy completado y bundle apuntando a la API nueva.
- [x] **Validación:** DNS, HTTPS sin desactivar la verificación TLS, HTTP→HTTPS (308 frontend, 301 API), preflight CORS, login y consulta autenticada de cursos 200, sin errores visibles en la vista comprobada.
- [x] **Alias de Vercel:** redirección 308 hacia `.tech`, con HTTP 200 en el destino y en la API `/health` (12/12/2026; [evidencia QA-12](../../docs/evidence/despliegue-y-mantenibilidad/QA-12/alias-vercel-20261212.txt)).
- [ ] **Retiro de dominios anteriores:** coordinar con el equipo el retiro de los dominios `.dev` y sus configuraciones asociadas.

Comprobaciones reproducibles (Linux, Python 3 y curl, desde la raíz del backend):

```bash
python3 docs/evidence/despliegue-y-mantenibilidad/QA-12/verify-tech.py --out docs/evidence/despliegue-y-mantenibilidad/QA-12/comprobaciones-tech-$(date -u +%Y%m%dT%H%M%SZ).txt
```

La [salida del 11/12](../../docs/evidence/despliegue-y-mantenibilidad/QA-12/comprobaciones-tech-20261211.txt) se conserva como registro histórico; para una nueva ejecución usar un nombre de salida distinto. Las mediciones de QA-04 del 04/12 y QA-02 del 05/12 no se atribuyen retroactivamente al dominio nuevo.
