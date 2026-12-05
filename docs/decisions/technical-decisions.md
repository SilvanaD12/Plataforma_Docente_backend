# Decisiones técnicas

Este registro viene del repositorio inicial del módulo, donde llegó hasta el ADR-022. Desde el Sprint 2 se mantiene
aquí, en `Plataforma_Docente_backend`. El texto de cada decisión se conserva como se escribió; solo se actualizaron
las rutas, clases y endpoints que cambiaron de nombre o de lugar, y se marcó lo que ya no existe en el código actual.
Las notas que no son decisiones de arquitectura están en el [apéndice](#notas-del-repo-inicial).

## Índice

| ID | Título | Fecha | Estado |
|---|---|---|---|
| — | [Tecnología, base de datos, arquitectura del frontend y reglas de negocio](#1-tecnología) (T, B, A, R) | 05/10/2026 (B) | Estado por fila |
| ADR-005 | [Plantillas fijas para exportación](#adr-005-plantillas-fijas-para-exportación--vigente-actualizada-por-adr-007-y-adr-010) | — | Vigente (actualizada por ADR-007 y ADR-010) |
| — | [Limpieza hexagonal del Sprint 1](#limpieza-hexagonal-del-sprint-1--reemplazada-por-adr-009) | — | Reemplazada por ADR-009 |
| ADR-006 | [Monorepo de dos aplicaciones independientes](#adr-006-monorepo-de-dos-aplicaciones-independientes-15102026--reemplazada) | 15/10/2026 | Reemplazada (dos repositorios) |
| ADR-007 | [SCORM 1.2 para Chamilo](#adr-007-scorm-12-para-chamilo-15102026) | 15/10/2026 | Vigente |
| ADR-008 | [Sprint 1 solo genera texto](#adr-008-sprint-1-solo-genera-texto-15102026--reemplazada-por-adr-011) | 15/10/2026 | Reemplazada por ADR-011 |
| ADR-009 | [Hexagonal en tres capas y contrato en inglés](#adr-009-hexagonal-en-tres-capas-y-contrato-en-inglés-16102026) | 16/10/2026 | Vigente |
| ADR-010 | [Las exportaciones para LMS se arman en el backend](#adr-010-las-exportaciones-para-lms-se-arman-en-el-backend-16102026) | 16/10/2026 | Vigente |
| ADR-011 | [Recursos multimodales e interactivos, editor enriquecido y SCORM multirrecurso](#adr-011-recursos-multimodales-e-interactivos-editor-enriquecido-y-scorm-multirrecurso-17102026) | 17/10/2026 | Vigente |
| ADR-012 | [Evaluación gamificada por niveles](#adr-012-evaluación-gamificada-por-niveles-26102026) | 26/10/2026 | Vigente |
| ADR-013 | [Orquestador de la secuencia con un agente por etapa](#adr-013-orquestador-de-la-secuencia-con-un-agente-por-etapa-26102026--reemplazada-por-adr-023) | 26/10/2026 | Reemplazada por ADR-023 |
| ADR-014 | [Verificación de anclaje de las afirmaciones](#adr-014-verificación-de-anclaje-de-las-afirmaciones-30102026) | 30/10/2026 | Vigente |
| ADR-015 | [Distractores con su error conceptual y descarte de los que también son correctos](#adr-015-distractores-con-su-error-conceptual-y-descarte-de-los-que-también-son-correctos-30102026) | 30/10/2026 | Vigente |
| ADR-016 | [El agente de Explicar contrasta su contenido párrafo por párrafo](#adr-016-el-agente-de-explicar-contrasta-su-contenido-párrafo-por-párrafo-30102026) | 30/10/2026 | Vigente |
| ADR-017 | [Unificación del esquema de base de datos y migraciones](#adr-017-unificación-del-esquema-de-base-de-datos-y-migraciones-30102026) | 30/10/2026 | Vigente |
| ADR-018 | [Embeddings de Gemini guardados en pgvector al procesar el material](#adr-018-embeddings-de-gemini-guardados-en-pgvector-al-procesar-el-material-31102026) | 31/10/2026 | Vigente |
| ADR-019 | [Exploración guiada: actividad interactiva del agente de Explorar](#adr-019-exploración-guiada-actividad-interactiva-del-agente-de-explorar-02112026) | 02/11/2026 | Vigente |
| ADR-020 | [Reto de predicción: recurso gamificado del agente de Enganchar](#adr-020-reto-de-predicción-recurso-gamificado-del-agente-de-enganchar-04112026) | 04/11/2026 | Vigente |
| ADR-021 | [Caso aplicado: recurso estructurado del agente de Elaborar](#adr-021-caso-aplicado-recurso-estructurado-del-agente-de-elaborar-04112026) | 04/11/2026 | Vigente |
| ADR-022 | [Recuperación Híbrida de Evidencias con Fusión RRF, Normalización y Fallback](#adr-022-recuperación-híbrida-de-evidencias-con-fusión-rrf-normalización-y-fallback-04112026) | 04/11/2026 | Vigente |
| ADR-023 | [Plan de generación antes de generar](#adr-023-plan-de-generación-antes-de-generar-22112026) | 22/11/2026 | Vigente |

Estados posibles de cada decisión:

- **Tomada (implementada)**: aplicada en el código por necesidad técnica; puede revisarse.
- **Propuesta**: aplicada provisionalmente o sugerida; **requiere aprobación del equipo** (y, si afecta al sistema de
  diseño, registro en ese documento según su sección 7).
- Ninguna decisión de este archivo ha sido aprobada por el docente asesor ni validada con docentes.

## 1. Tecnología

| # | Decisión | Motivo | Estado |
|---|---|---|---|
| T1 | React 18 + TypeScript (modo estricto) + Vite 5 | Pedido explícito; tipado para modelos compartidos con el backend | Tomada |
| T2 | React Router 6 (`BrowserRouter`) | Enrutamiento estándar y simple. Si se publica en un hosting estático sin redirección a `index.html`, cambiar a `HashRouter` | Tomada |
| T3 | Sin librerías de estado, UI ni gráficos | «Sin dependencias innecesarias»; el estado cabe en un almacén propio de ~70 líneas y las barras son CSS | Tomada |
| T4 | Vitest solo como dependencia de desarrollo | Verificar reglas críticas (aprobación explícita, exportación de aprobados, persistencia) | Tomada |
| T5 | CSS global con variables en `tokens.css` (hoy en `Plataforma_Docente_frontend/src/tokens.css`) + clases en `base.css` (ya no existe en el código actual) | El sistema de diseño exige «un único archivo de estilos compartido» y componentes implementados una sola vez | Tomada |
| T6 | Fuentes desde Google Fonts con respaldo Georgia / Segoe UI | Indicado en el sistema de diseño (sección 7) | Tomada |

### 1.1 Base de datos (EN-011, 05/10/2026)

| # | Decisión | Motivo | Estado |
|---|---|---|---|
| B1 | PostgreSQL 17 + pgvector 0.8.1 (imagen `pgvector/pgvector:0.8.1-pg17`) | Previsto en el Project Charter; una sola base para datos relacionales y vectores. 0.8 aporta *iterative scan* para top-k con filtros | Propuesta |
| B2 | Migraciones con dbmate (contenedor Docker), SQL puro con `migrate:up` / `migrate:down` | El backend usa Python/FastAPI; dbmate mantiene las migraciones en SQL independientes del ORM | Propuesta (confirmada por el usuario) |
| B3 | `embedding vector(768)` nullable + `modelo_embedding` (ambos nulos o ambos presentes) | Dimensión de SP-001; la ingesta guarda el texto antes de vectorizar (EN-013); el modelo permite reindexar | Propuesta |
| B4 | Índice HNSW con `vector_cosine_ops`, `m = 16`, `ef_construction = 64` | Coseno para embeddings normalizados; HNSW no necesita datos previos como IVFFlat; valores por defecto de pgvector hasta medir con datos reales | Propuesta |
| B5 | `unidad_id` y `curso_id` repetidos en `fragmento`, con índice en `unidad_id` | Filtrar por unidad (HU-013) sin JOIN | Propuesta |
| B6 | `texto_tsv` generado con `to_tsvector('spanish', texto)` + índice GIN | Base para la búsqueda híbrida (HU-012). Sin `unaccent` por ahora (exige función IMMUTABLE propia) | Propuesta |
| B7 | Esquema base mínimo (`curso`, `unidad`, `documento`) en la migración 0001 | EN-002 no existe en el repositorio; se ajustará con migraciones nuevas | Provisional |
| B8 | La verificación se ejecuta en una base temporal (`backend/database/verification/verify.sh`) | Repetirla sobre la misma base infla el índice HNSW con entradas muertas | Tomada |

## 2. Arquitectura del frontend

| # | Decisión | Motivo | Estado |
|---|---|---|---|
| A1 | Capas: `pages` → `services` → `store` / `data` (ya no existe en el código actual) | Las pantallas no conocen el origen de los datos; al llegar el backend solo cambian los servicios | Tomada |
| A2 | Las pantallas leen con `useAppState` (ya no existe en el código actual) y escriben solo mediante servicios | Un único punto de sustitución y reglas de negocio centralizadas | Tomada |
| A3 | Servicios asíncronos con latencia simulada (`simulation.ts`) (ya no existe en el código actual) | Que la interfaz ya maneje estados de carga como con una API real | Tomada |
| A4 | Persistencia en `localStorage` de metadatos, decisiones y preferencias; nunca contenido de archivos | Requisito del usuario; el objeto `File` solo aporta nombre y tamaño | Tomada |
| A5 | Versión del estado (`STATE_VERSION`) (ya no existe en el código actual); si no coincide, se cargan los datos iniciales | Evitar errores al cambiar la forma de los datos | Tomada |
| A6 | Un procesamiento interrumpido por recarga pasa a «Error» | No puede continuar un temporizador tras recargar; se explica y se ofrece reintento | Tomada |

## 3. Reglas de negocio aplicadas (supuestos)

| # | Regla | Fuente o motivo | Estado |
|---|---|---|---|
| R1 | Solo `approveResource` (ya no existe en el código actual) cambia un recurso a «aprobado»; editar lo mantiene en revisión | HU-010: «Nada se publica sin aprobación explícita» | Tomada |
| R2 | Un ítem no se aprueba mientras haya distractores sin decidir | HU-010: tres acciones por distractor | Propuesta |
| R3 | Un ítem necesita al menos 2 distractores aceptados (≥ 3 alternativas) | Supuesto pedagógico; los documentos no lo fijan | Propuesta |
| R4 | Editar un distractor equivale a aceptarlo con cambios | Simplifica el flujo: la edición es una decisión explícita | Propuesta |
| R5 | Descartar exige motivo: sin sentido, también correcto, duplicado, fuera de la unidad, otro | Alimenta I3 (NDR) e I5 (fiabilidad) | Propuesta |
| R6 | Se puede devolver a revisión un recurso aprobado o descartado; deja de ser exportable | Control docente; queda registrado | Propuesta |
| R7 | La generación no duplica un ejemplo que ya está en la cola | Evitar ruido en la demo | Tomada (solo demo) |
| R8 | Moodle XML para Moodle y QTI 2.1 en ZIP para Chamilo; solo ítems de opción múltiple | Catálogo actual y SP-003; QTI 3.0 y SCORM descartados | Tomada en el prototipo; importación LMS pendiente |
| R9 | I2 = aprobados sin edición / propuestos (incluye pendientes en el denominador) | Definición literal de S2 | Tomada |
| R10 | El filtro de periodo del tablero usa la fecha de propuesta del recurso y solo afecta a indicadores locales | Los valores de ejemplo no tienen fechas | Propuesta |
| R11 | Tamaño máximo de archivo: 25 MB | Los documentos no lo definen | Propuesta |
| R12 | Tipos de documento: separata, diapositivas, guía de práctica, sílabo, transcripción | Derivado de HU-002 y del Anexo B (PDF, PPTX, transcripciones) | Propuesta |
| R13 | Destinos Moodle y Chamilo | SP-003 y catálogo de HU-054 | Tomada en el prototipo |

## ADR-005 Plantillas fijas para exportación · vigente (actualizada por ADR-007 y ADR-010)

Moodle usa Moodle XML y Chamilo usa QTI 2.1 en ZIP con `imsmanifest.xml`, según
SP-003 (no está en este repo). QTI 3.0 y SCORM quedan descartados.
El código arma el XML y el paquete mediante plantillas fijas a partir de recursos aprobados.
El frontend mantiene sus exportadores; el backend de demo delega Moodle XML en un adaptador
de salida mediante `ExportadorPort` (ya no existe en el código actual; hoy `UnitExporterPort`, ver ADR-010). El título se escapa y los campos HTML se conservan.
La validación estructural no acredita importación real en un LMS; TA-006 permanece pendiente.

## Limpieza hexagonal del Sprint 1 · reemplazada por ADR-009

Las rutas HTTP y sus contratos se agrupan en adapters/inbound (ya no existe en el código actual); los casos de uso de revisión,
aprobación y exportación viven en application/use_cases. Bootstrap (ya no existe en el código actual; hoy `main.py`) solo conecta piezas.
Los errores SQLAlchemy se traducen en persistencia. El correo y la clave demo se inyectan desde
bootstrap. Dominio y aplicación no dependen de FastAPI ni SQLAlchemy; los adaptadores de entrada
no dependen de SQLAlchemy. Las pruebas AST verifican estas reglas para todos sus módulos.

## ADR-006 Monorepo de dos aplicaciones independientes (15/10/2026) · reemplazada

> **Reemplazada.** El código ya no vive en un monorepo: está en dos repositorios, `Plataforma_Docente_backend` (este) y `Plataforma_Docente_frontend`.

La raíz es un monorepo de dos aplicaciones independientes: el frontend se despliega en Vercel y el backend en Render.
Solo comparten el contrato OpenAPI (`docs/api/openapi.json`); ninguna importa código de la otra. Cada una tiene su
propio CI (Frontend CI y Backend CI) y un tercer flujo (End-to-end) prueba las dos juntas.

## ADR-007 SCORM 1.2 para Chamilo (15/10/2026)

Chamilo recibe un paquete SCORM 1.2 generado en el backend, con una página HTML por recurso aprobado. Reemplaza al
ZIP QTI 2.1 de ADR-005 y SP-003: Chamilo lo importaba como lección, pero sin ninguna página que mostrar.

## ADR-008 Sprint 1 solo genera texto (15/10/2026) · reemplazada por ADR-011

En el Sprint 1 los recursos se generan solo como texto. El material de entrada también es solo texto: el extractor lee
el texto de PDF, PPTX y TXT e ignora las imágenes. Imágenes, video y otras modalidades se evalúan en el Sprint 2. La
interfaz ya no ofrece modalidades, la API responde 422 a cualquier modalidad distinta de «Textual» y el prompt pide no
incluir material multimedia.

## ADR-009 Hexagonal en tres capas y contrato en inglés (16/10/2026)

El backend vive en `backend/src/platform5e/` con tres capas: `domain`, `application` (puertos en `ports/outbound`,
servicios y casos de uso) e `infrastructure` (adaptadores HTTP, persistencia, LLM, exportadores, extracción y fuentes).
`main.py` es el único punto de composición. Reemplaza a «Limpieza hexagonal del Sprint 1» (`adapters/inbound`,
`bootstrap`). La API HU-043 (`/recursos/generar`, `/exportaciones`) se eliminó: la interfaz nunca la usó y duplicaba
la revisión real.

Todo el código, las rutas, las claves del JSON, los códigos de error y las variables de entorno están en inglés; los
textos que lee el docente siguen en español. Se vigila con `tests/architecture/test_english_names.py` y
`tests/integration/test_openapi_documentation.py`.

Queda en español, como deuda declarada para el Sprint 2 porque exige migrar los datos de Neon:

- Los nombres de tablas y columnas (`ep002_cursos`, `docente`…). Los atributos del ORM ya están en inglés.
- Los valores guardados: estados (`pendiente`, `aprobado`, `descartado`), tipos de recurso (`item_opcion_multiple`…),
  dificultades (`basica`, `intermedia`, `avanzada`) y el formato `documento` del historial de descargas, que también
  se acepta en `POST /units/{unit_id}/exports`.
- Los nombres anteriores de las variables de entorno (`CORS_ORIGENES`, `IA_API_KEY`…) se siguen leyendo si falta el
  nombre nuevo, para que Render no se caiga mientras se renombran en el panel.
- Los cursos, documentos y generaciones guardados antes del contrato se adaptan al leerlos (claves `sumilla`, `logro`,
  `fuente`, `licencia`, `tema`, `descripcion`, `usaIA`).

## ADR-010 Las exportaciones para LMS se arman en el backend (16/10/2026)

Moodle XML y SCORM 1.2 se arman en el backend con plantillas fijas, como dos adaptadores del mismo puerto
`UnitExporterPort`, y se piden con `POST /api/v1/units/{unit_id}/exports`. El caso de uso `ExportUnitResourcesUseCase`
filtra lo aprobado, deja que cada formato elija lo que admite (Moodle solo ítems de opción múltiple) y registra la
descarga. El navegador solo arma el documento de la unidad (HTML). Actualiza ADR-005: el ZIP QTI 2.1 ya no se usa
(ver ADR-007). El Moodle XML se valida contra la muestra que Moodle importó en SP-003.

## ADR-011 Recursos multimodales e interactivos, editor enriquecido y SCORM multirrecurso (17/10/2026)

El docente pidió más variedad por etapa, recursos visuales, sonoros e interactivos, selección múltiple, edición con
formato y un paquete SCORM con todos los recursos y sus medios (documento «Plan de cambios y ajustes solicitados por el
docente», 17/10/2026, en `docs/project-management/actas/` (no está en este repo)). Reemplaza a ADR-008.

- **Catálogo.** 18 tipos de recurso: cada etapa 5E combina texto con al menos otro formato (gráfico, imagen, audio o
  actividad interactiva). El dominio (`domain/generation/resource_formats.py`) fija la etapa y el formato de cada tipo
  y valida su estructura (nodos, pasos, pares, afirmaciones, oraciones, guion, descripción de la imagen).
- **Gráficos.** El mapa conceptual, la infografía y el diagrama de proceso los dibuja la plataforma en SVG a partir de
  la estructura que redacta la IA (o el generador por reglas): el texto viene del material y la forma es una
  plantilla fija, así que siempre se pueden mostrar, editar y exportar.
- **Imagen y audio.** Puerto `MediaGeneratorPort` con el adaptador `GeminiMediaGenerator` (Interactions API:
  `gemini-3.1-flash-lite-image` y `gemini-3.8-flash-tts`, configurables con `IMAGE_MODEL` y `SPEECH_MODEL`). La capa
  gratuita de Gemini no incluye imágenes: sin facturación, la imagen queda como tarjeta con su descripción y el audio
  se escucha con la voz del navegador (`speechSynthesis`), en la plataforma y dentro del SCORM. Los archivos se
  guardan en la tabla nueva `media_assets` (puerto `MediaRepositoryPort`) y el audio se convierte a MP3 con `lameenc`.
- **Medios después de editar** (revisión del PR #35). Si el docente cambia el guion o la descripción de un recurso con
  audio o imagen generados, ese archivo deja de usarse: la revisión y el SCORM pasan al respaldo con el texto nuevo, y
  «Generar el audio (o la imagen) de nuevo» (`POST /units/{id}/resources/{id}/media`) crea uno con el texto actual.
  Un archivo marcado como desactualizado bloquea la aprobación y nunca se exporta.
- **Prueba con la clave real.** `backend/scripts/check_media_generation.py` genera un audio y una imagen con la clave
  configurada y explica cada error (pedido inválido, sin facturación, modelo inexistente o sin cuota).
- **Actividades interactivas.** Relacionar conceptos, ordenar pasos, verdadero o falso y completar espacios. En el
  SCORM se califican en la página (`shared/activity.js`) y envían el puntaje y `passed`/`failed` (60 %) al LMS.
- **Selección múltiple.** Casillas por etapa; el frontend pide los tipos marcados uno tras otro (la API sigue
  recibiendo un tipo por pedido) y, si uno falla, los demás se generan igual.
- **Revisión unificada.** Los recursos se agrupan por etapa en el orden de la clase; los elementos de cada recurso se
  editan en la revisión y el texto se edita con un editor enriquecido (Tiptap) que guarda `bodyHtml`.
- **Seguridad del HTML.** El HTML del editor se limpia al recibirlo (`nh3`, solo formato de texto y enlaces web) y otra
  vez al exportarlo; el navegador lo limpia también antes de mostrarlo (DOMPurify).
- **SCORM multirrecurso.** Un SCO por recurso en orden 5E con sus archivos en `media/`; el manifiesto declara todos los
  archivos del paquete (lo comprueba una prueba). Es SCORM 1.2, el formato que importan Canvas y Chamilo.
- **Moodle XML** sigue exportando solo preguntas de opción múltiple: es el único tipo verificado en una importación
  real (SP-003). Las actividades nuevas van en el SCORM y en el documento de la unidad (con su clave de respuestas).
- Los tipos nuevos se guardan, como los anteriores, con valores en español (`mapa_conceptual`, `verdadero_falso`…);
  entran en la deuda declarada de ADR-009.

## ADR-012 Evaluación gamificada por niveles (26/10/2026)

HU-051 pide que los ítems de evaluación se presenten con puntaje, niveles o tiempo (C01) y que la actividad se exporte
como cuestionario de Moodle (C02). Las actividades interactivas del ADR-011 ya enviaban un puntaje al LMS, pero no
había niveles, tiempo ni recompensa, así que no bastaban para cerrar la historia.

- **Niveles y puntos.** El nivel sale de la dificultad con que el docente pidió el ítem (`params.difficulty`):
  básica = Nivel 1 (10 puntos), intermedia = Nivel 2 (20), avanzada = Nivel 3 (30). Un ítem sin dificultad guardada
  (recursos anteriores) cuenta como intermedio. Las reglas viven en `domain/generation/gamification.py`.
- **SCORM.** Los ítems de opción múltiple aprobados ya no van en páginas sueltas: forman un solo SCO «Evaluación por
  niveles», en el lugar del primero de ellos. El nivel siguiente se desbloquea al responder el anterior, cada respuesta
  correcta suma los puntos de su nivel, un cronómetro mide el tiempo y al final se muestra la insignia (oro ≥ 90 %,
  plata ≥ 75 %, bronce ≥ 60 %). El LMS recibe el porcentaje de puntos, `passed`/`failed` (60 %) y
  `cmi.core.session_time`. Las actividades interactivas de Evaluar siguen como SCO propios.
- **Moodle XML.** Cada nivel es una subcategoría del banco («RED-301 · Unidad 1/Nivel 1 · Básico») y cada ítem vale los
  puntos de su nivel en `<defaultgrade>`. Con eso el docente arma el cuestionario por niveles (o con preguntas
  aleatorias de cada nivel) y Moodle muestra el puntaje de cada pregunta. El tiempo límite es una opción del
  cuestionario en Moodle, no de la pregunta, así que no viaja en el XML.
- **Pendiente de verificar.** Subcategorías y `<defaultgrade>` son parte del formato Moodle XML y el archivo pasa el
  validador construido con la muestra de SP-003, pero la importación con categorías por nivel todavía no se probó en
  una instancia real de Moodle (TA-006).

## ADR-013 Orquestador de la secuencia con un agente por etapa (26/10/2026) · reemplazada por ADR-023

> **Reemplazada por ADR-023.** La secuencia ya no decide sola qué redacta cada agente: parte de un plan aprobado por el docente.

El docente pidió un sistema multiagente para que los recursos de una clase no repitan contenido entre etapas (HU-003).
Hasta ahora el frontend pedía cada tipo marcado por separado y ningún recurso sabía qué habían redactado los demás.

- **Contrato.** `POST /api/v1/generations` (ya no existe en el código actual; los pedidos usan `POST /api/v1/generation-requests`) acepta `resourceTypes` (de 1 a 8 tipos) además del pedido de un solo tipo,
  que sigue igual. Con `resourceTypes`, `stage` y `resourceType` se ignoran; sin ninguno de los dos, la API responde 422.
- **Agentes.** Cada etapa 5E tiene su agente (`domain/generation/sequence.py`): Enganchar, Explorar, Explicar, Elaborar
  y Evaluar. Los tipos se ordenan según la clase y cada uno lo redacta el agente de su etapa. En esta versión los agentes
  comparten los puertos de recuperación y de modelo de lenguaje; los agentes especializados (HU-047 a HU-050) cambiarán
  cómo redacta cada uno sin tocar el orquestador.
- **Contexto compartido.** Todos los agentes usan la misma evidencia recuperada y reciben, en el prompt, el título y un
  resumen de lo que redactaron los anteriores, con la instrucción de no repetirlo.
- **Rechazo de repetidos.** Un recurso cuya proporción de palabras compartidas (Jaccard sobre los términos de BM25) con
  otro de la secuencia llega a 0,6 se pide de nuevo una vez; si sigue repetido, se rechaza y el motivo queda en
  `sequence[].rejected`. Es una regla por palabras: la búsqueda por significado (EN-013) podrá reforzarla.
- **Trazabilidad.** Cada recurso guarda su `agent`, y la respuesta trae `sequence` con lo que generó o rechazó cada
  agente. Los recursos comparten el id del pedido y conservan sus propios parámetros, así que «Regenerar» funciona igual.
- El frontend todavía pide los tipos uno por uno; pasar a un solo pedido con `resourceTypes` queda como tarea aparte.

## ADR-014 Verificación de anclaje de las afirmaciones (30/10/2026)

HU-016 pide que cada afirmación se contraste con la evidencia recuperada (C01) y que lo que no tiene respaldo se rechace
con su motivo (C02), para medir el indicador I21 (tasa de alucinación, meta ≤ 3 %). Hasta ahora solo se comprobaba que
la etiqueta citada (F1, F2…) existiera; un recurso podía citar F2 para algo que F2 no dice.

- **Respaldo de una afirmación.** Proporción de sus palabras útiles (sin palabras vacías, reducidas a su raíz con
  `extract_terms`, la misma función de BM25) que aparecen en los fragmentos que cita. Dos palabras coinciden si tienen
  la misma raíz o comparten sus seis primeras letras («confirma» y «confirmación», pero no «confirma» y «confiable»).
  Vive en `domain/generation/grounding.py` y no depende del modelo de lenguaje.
- **Umbral.** Es el `evidenceThreshold` del pedido (0,6 por defecto; el frontend envía 0,6), que la API ya recibía pero
  no usaba. Una afirmación con menos de dos palabras útiles no se puede contrastar y se rechaza.
- **Cita equivocada.** Si los fragmentos citados no respaldan la afirmación pero otro fragmento recuperado sí, la cita
  se corrige a ese fragmento y se cuenta en `correctedClaims`. No se descarta contenido verdadero por una etiqueta mal
  puesta.
- **Rechazo.** Las afirmaciones sin respaldo se quitan de las citas y quedan en `grounding.removedClaims` del recurso,
  con su motivo. Si menos de la mitad de las afirmaciones de un recurso tiene respaldo, el recurso entero se rechaza:
  no se guarda para revisión y aparece en `grounding.rejectedResources` de la respuesta (y, en una secuencia, en
  `sequence[].rejected` del agente). Si se rechaza todo, la API responde 422 `INSUFFICIENT_EVIDENCE` con el motivo.
- **I21.** La respuesta trae `grounding.hallucinationRate` = afirmaciones sin respaldo / afirmaciones verificadas,
  contando las de los recursos conservados y las de los rechazados. Es la verificación automática que pide la ficha del
  indicador; la auditoría manual por muestra sigue siendo del cierre de sprint.
- **Límites.** Es una regla por palabras: no reconoce sinónimos ni paráfrasis lejanas, y una afirmación que reordena
  palabras del fragmento para decir lo contrario puede pasar. La búsqueda por significado (EN-013, HU-011) podrá
  reforzarla. Con el generador por reglas el respaldo es siempre completo, porque cita frases del material; con Gemini
  hay que revisar en la plataforma publicada cuántos recursos se rechazan y ajustar el umbral si hace falta.

## ADR-015 Distractores con su error conceptual y descarte de los que también son correctos (30/10/2026)

HU-019 pide que cada distractor traiga su justificación y el error conceptual que representa (C01) y que se descarten
los que la evidencia muestra como correctos (C02), para medir el indicador I5 (error de fiabilidad, meta ≤ 5 %). Hasta
ahora el campo `reliabilityWarning` existía, pero la generación real siempre lo dejaba vacío.

- **Justificación y error conceptual.** El prompt pide, por distractor, «retroalimentacion» (por qué es incorrecto
  según el material) y «error_conceptual» (qué confunde quien lo elige). Un distractor sin alguno de los dos no se usa;
  si el ítem se queda sin distractores suficientes, se descarta como antes. El generador por reglas explica el error
  como la confusión entre el término elegido y el correcto. Se guardan en `options[].feedback` y
  `options[].misconception`.
- **Distractor también correcto.** Vive en `domain/generation/distractor_reliability.py`. Un distractor es correcto
  según el material si una oración de los fragmentos recuperados contiene todas sus palabras y al menos el 60 % de las
  palabras del enunciado, sin negación («no», «nunca», «sin»…); o si dice prácticamente lo mismo que la respuesta
  correcta (similitud ≥ 0,8). Del enunciado solo cuentan las palabras que existen en el material, para que la consigna
  («según el material, ¿qué término completa…?») no baje la cobertura. Usa las mismas reglas de palabras que el ADR-014.
- **Descarte.** El distractor detectado llega a la revisión ya descartado, con el motivo `tambien_correcto` y la
  oración del material en `reliabilityWarning`. El docente lo ve y puede volver a aceptarlo. Si quedan menos de dos
  distractores fiables (regla R3), el ítem se rechaza con su motivo, igual que los recursos sin respaldo del ADR-014.
- **I5.** La respuesta trae `distractorReliability`: distractores evaluados, descartados por ser correctos y su
  proporción. Es la detección automática antes de la revisión; el I5 del sprint sigue saliendo de la rúbrica sobre lo
  que el docente aprobó.
- **Límites.** Las palabras no captan sinónimos, y una pregunta formulada en negativo («¿cuál no…?») puede confundir la
  regla. La coincidencia de palabras pasó de cinco a seis letras al probar esta historia: con cinco, «confirma» y
  «confiable» contaban como la misma palabra.


## ADR-016 El agente de Explicar contrasta su contenido párrafo por párrafo (30/10/2026)

HU-049 pide que el agente de Explicar redacte la explicación (C01) y que sus afirmaciones citen su fragmento (C02). La
explicación textual y el glosario ya existían, y desde el ADR-014 cada cita se contrasta con su fragmento. Faltaba el
contenido: la verificación revisaba las citas que el modelo declara, pero un párrafo de la explicación podía no
corresponder a ninguna. El recurso multimedia del C01 pasa al Sprint 2, con lo multimodal.

- **Qué se contrasta.** En la explicación, cada párrafo (separado por una línea en blanco; si no hay, cada línea). En el
  glosario, cada entrada «Término: definición». Los demás tipos no cambian. Vive en `domain/generation/grounding.py`
  (`verify_statements`) y usa la misma regla de palabras del ADR-014.
- **Cita de cada párrafo.** El párrafo se enlaza con el fragmento recuperado que más lo respalda y, si resume dos, con
  el segundo que aporta palabras que el primero no tenía. Queda en `grounding.paragraphSources`, en el orden del
  contenido.
- **Umbral.** Un párrafo usa palabras de enlace propias de la explicación («por eso», «es decir»), así que se le exige
  10 puntos menos que a una cita: 0,5 con el `evidenceThreshold` por defecto. Un párrafo con menos de cuatro palabras
  útiles es un subtítulo o una transición: no se contrasta y se conserva.
- **Rechazo.** Los párrafos sin respaldo se quitan del contenido y quedan en `grounding.removedParagraphs` con su motivo.
  Si menos de la mitad tiene respaldo, el recurso se rechaza como en el ADR-014 y aparece en
  `grounding.rejectedResources`. La respuesta suma los párrafos quitados en `grounding.unsupportedParagraphs` y el
  aviso al docente los menciona.
- **Prompt.** La explicación se pide en párrafos separados por una línea en blanco y con información solo del material;
  el glosario, una entrada por línea con el formato «Término: definición».
- **Límites.** Los del ADR-014: no reconoce sinónimos ni paráfrasis lejanas. Con Gemini hay que revisar en la plataforma
  publicada cuántos párrafos se quitan; con el generador por reglas no se quita ninguno, porque cada párrafo es una
  oración del material.
  
## ADR-017 Unificación del esquema de base de datos y migraciones (30/10/2026)

EN-024 pide unificar el esquema de base de datos y garantizar que el backend arranque tanto en desarrollo local como en Render, Neon y los runners de CI sin depender de pasos manuales. Hasta ahora las tablas se creaban parcialmente con `table.create()` en los repositorios, las migraciones con dbmate solo se ejecutaban de forma manual en local y, al desplegar en Render o correr la suite E2E en CI, el servidor terminaba fallando porque faltaban tablas o porque el contenedor de PostgreSQL no contaba con los binarios de `pgvector`.

- **Migraciones en el arranque.** Vive en `src/platform5e/infrastructure/persistence/migration_runner.py` y se llama desde `database.py` al inicializar el `engine` de PostgreSQL. Aplica los `.sql` pendientes registrando la versión en `schema_migrations`. Busca la carpeta tanto relativa al archivo como en `Path.cwd() / "database/migrations"` porque Render instala con `pip install .` (dejando el código en `site-packages`) y arranca desde `backend/`. Si el motor es PostgreSQL y la carpeta no existe, lanza un error en vez de salir en silencio.
- **dbmate solo en desarrollo local.** La herramienta `dbmate` ya no es un requisito de despliegue en producción ni en los tests de CI. Queda restringida al flujo manual de desarrollo y a la verificación previa mediante `backend/database/verification/verify.sh` sobre una base temporal.
- **Esquema unificado.** Se consolidó en `database/migrations/20261029000001_unified_schema.sql` con prefijo `ep002_*` para usuarios, sesiones, cursos, documentos, fragmentos, recursos y descargas, además de `generaciones_demo`, `ep002_generaciones_docente` y `media_assets`. Se eliminaron las llamadas a `table.create()` en los repositorios.
- **Compatibilidad con Neon.** La base compartida de Neon ya tenía tablas creadas sin las columnas nuevas. La migración incluye `ALTER TABLE ep002_fragmentos ADD COLUMN IF NOT EXISTS` para `modelo_embedding` y `texto_tsv tsvector GENERATED ALWAYS AS (to_tsvector('spanish', texto)) STORED` antes de definir el índice GIN, evitando que la consulta de indexación falle al arrancar sobre esquemas previos.
- **Tolerancia a entornos sin pgvector.** En la CI el contenedor de PostgreSQL no trae compilado el archivo de control de `vector`. La migración consulta `pg_available_extensions` antes de ejecutar `CREATE EXTENSION`, y solo agrega la columna `embedding vector(768)`, el CHECK y el índice HNSW si el tipo `vector` existe en el catálogo. Así la suite E2E pasa sin exigir pgvector en runners genéricos.
- **Docker Compose.** El archivo `docker-compose.yml` se mantiene dentro de `backend/` para no pisar tareas transversales de infraestructura (EN-023). Monta `./database/migrations:/db/migrations` y `./database/verification` para las pruebas locales.

## ADR-018 Embeddings de Gemini guardados en pgvector al procesar el material (31/10/2026)

EN-013 pide generar los embeddings por lote (C01), de forma incremental (C02) y con Gemini a 768 dimensiones por API,
también en producción (C03). La columna `ep002_fragmentos.embedding vector(768)` existe desde la migración de EN-024,
pero nadie la llenaba: la recuperación seguía solo por palabras (BM25).

- **Modelo.** `gemini-embedding-001` con `outputDimensionality = 768`, por la API REST (`batchEmbedContents`, hasta
  100 textos por llamada). No hay modelo local porque Render gratuito tiene 512 MB (SP-001 proponía e5-base). Los
  fragmentos se piden con `RETRIEVAL_DOCUMENT` y las consultas con `RETRIEVAL_QUERY`. Gemini no normaliza los
  vectores de menos de 3072 dimensiones, así que el adaptador los deja de largo 1. Se cambia con `EMBEDDING_MODEL` y se
  apaga con `EMBEDDINGS_ENABLED=false`.
- **Capas.** El puerto `EmbeddingGeneratorPort` convierte textos en vectores y `ChunkEmbeddingRepositoryPort` los
  guarda; los dos están en `application/ports/outbound/embedding_port.py`. `ChunkEmbeddingService` (aplicación) pide
  los pendientes por lotes de 50 y guarda los vectores. Los adaptadores son `GeminiEmbeddingModel` y
  `SQLAlchemyChunkRepository`.
- **Cuándo se generan.** Al procesar el material, después de guardar los fragmentos. El documento guarda
  `embeddedFragmentCount` y `embeddingModel`. Si Gemini falla, el documento queda procesado igual, con el motivo en
  `embeddingError`, y la búsqueda por palabras sigue funcionando.
- **Incremental.** Solo se piden los fragmentos sin vector o con el vector de otro modelo. Al reprocesar un documento,
  los fragmentos con el mismo texto conservan su vector. Los fragmentos subidos antes de EN-013 se vectorizan con
  `python scripts/embed_chunks.py`, que también prueba una búsqueda por significado con `--search`.
- **Sin pgvector.** En SQLite o en un PostgreSQL sin la extensión (la CI), el repositorio responde que no hay almacén
  vectorial y no se llama a Gemini.
- **Búsqueda.** `search_similar_chunks` ordena por distancia coseno (`<=>`) con el índice HNSW y filtra por unidad.
  Queda lista para la recuperación híbrida de HU-011.

## ADR-019 Exploración guiada: actividad interactiva del agente de Explorar (02/11/2026)

HU-048 pide que el agente de Explorar genere una actividad interactiva con pasos y preguntas guía (C01) y que cada paso
cite su fragmento de origen (C02). La «Guía de exploración» existente es texto corrido: no tiene pasos separados ni
cita por paso.

- **Tipo nuevo, no un cambio de formato.** Se agrega `exploracion_guiada` («Exploración guiada», etapa Explorar,
  formato `interactive`) en vez de convertir `guia_exploracion`, para no dejar sin estructura los recursos que ya están
  guardados. El catálogo pasa de 18 a 19 tipos y el frontend lo recibe del backend (HU-006).
- **Estructura.** `guidedSteps`: de 3 a 10 pasos con `title`, `instruction` (qué lee, observa o compara el
  estudiante), `question` (la pregunta guía para registrar lo que encuentra) y `fragmentIds`. Al modelo se le pide
  `pasos_guiados` con `titulo`, `consigna`, `pregunta` y `fragmentos` (etiquetas F1, F2…), también en el esquema de
  respuesta de Gemini.
- **Cita de cada paso.** `link_step_sources` (en `domain/generation/grounding.py`) contrasta cada paso con el fragmento
  que cita, con la regla de palabras del ADR-014. Un paso mezcla el contenido con verbos de consigna y la forma de una
  pregunta, así que el mínimo es 30 % de sus palabras útiles. Si la cita no lo respalda, el paso se enlaza al fragmento
  recuperado que más lo respalda (`correctedSteps`). Si ninguno llega al mínimo, el paso se quita con su motivo
  (`removedSteps`). Si quedan menos de 3 pasos, el recurso se rechaza con su motivo, como en el ADR-014.
- **Sin calificación.** Las preguntas guía son abiertas: en el SCORM cada paso tiene un campo para escribir y el paso
  cuenta cuando el estudiante registra al menos una idea. El puntaje que recibe el LMS es el porcentaje de pasos
  registrados. Cada paso muestra su fuente (documento y página). El documento imprimible deja un espacio para anotar.
- **Respaldo por reglas.** El generador por reglas arma de 3 a 4 pasos con oraciones del material, cada uno con su
  etiqueta, así que siempre pasa la verificación.

## ADR-020 Reto de predicción: recurso gamificado del agente de Enganchar (04/11/2026)

HU-047 pide que el agente de Enganchar genere al menos un recurso gamificado y uno textual anclados a la unidad (C01) y
que cada recurso cite su fragmento de origen (C02). Los textuales ya existían (pregunta detonante y sondeo de ideas
previas, verificados desde el ADR-014); faltaba el gamificado. La única gamificación (ADR-012) es la evaluación por
niveles, que es de la etapa Evaluar. La especificación está en `docs/specs/hu-047/` (no está en este repo).

- **Qué juego.** Un reto de predicción: el estudiante predice antes de la clase («¿qué crees que…?») eligiendo entre 2
  o 3 opciones, y al responder ve al instante lo que dice el material. Predecir antes de explicar es propio de
  Enganchar (activa ideas previas y despierta curiosidad) y lo distingue del «Verdadero o falso», que es de Evaluar.
- **Tipo nuevo.** `reto_prediccion` («Reto de predicción», etapa Enganchar, formato `interactive`). El catálogo pasa
  de 19 a 20 tipos y el frontend lo recibe del backend (HU-006).
- **Estructura.** `predictions`: de 3 a 10, cada una con `question`, `correctOption`, `otherOption`, `extraOption`
  (opcional), `reveal` (lo que dice el material) y `fragmentIds`. Las opciones son campos sueltos, no una lista, para
  que el docente las edite con el mismo editor de las demás actividades. Dos opciones iguales no valen. Al modelo se
  le pide `predicciones` con `pregunta`, `correcta`, `otra`, `extra`, `revelacion` y `fragmentos`.
- **Cita de cada predicción.** `link_prediction_sources` usa la misma regla que los pasos de la exploración guiada
  (ADR-019), pero contrasta solo la opción correcta y lo que se revela: la pregunta y las opciones equivocadas, a
  propósito, no están en el material. Como lo que se revela es una afirmación redactada por el modelo, se le pide lo
  mismo que a un párrafo (ADR-016): 50 %. La cita equivocada se corrige, la predicción sin respaldo se quita con su
  motivo y con menos de 3 el recurso se rechaza. La función común de HU-048 y HU-047 es `_link_sources`.
- **Juego en el SCORM.** Al elegir, la opción se bloquea, se marca la correcta y aparece lo que dice el material con
  su fuente. Cada acierto suma 100 puntos y, desde el segundo acierto seguido, 50 más por la racha. Al terminar se
  muestran los aciertos, los puntos y la insignia con los mismos umbrales del ADR-012 (Oro, Plata, Bronce).
- **Sin aprobar ni desaprobar.** Es para iniciar la clase: el LMS recibe el porcentaje de aciertos, pero
  `lesson_status` queda en `completed` (nueva función `scorm5e.complete`). El documento imprimible muestra las
  opciones en orden alfabético y una clave con la respuesta, lo que dice el material y la fuente.
- **Respaldo por reglas.** El generador por reglas oculta un término de una oración del material y da a elegir entre
  ese término y otros de la unidad que no están en la oración; lo que se revela es la oración, así que siempre pasa la
  verificación.

## ADR-021 Caso aplicado: recurso estructurado del agente de Elaborar (04/11/2026)

HU-050 pide que el agente de Elaborar genere un caso aplicado con consigna y criterios de logro (C01) y que no repita
contenido de las etapas anteriores (C02). El «Ejercicio de aplicación» ya pedía una consigna y criterios, pero como
texto corrido: el docente no puede revisar cada criterio ni saber de qué parte del material sale, y el estudiante no
tiene dónde escribir su solución en el SCORM. La especificación está en `docs/specs/hu-050/` (no está en este repo).

- **Tipo nuevo, no un cambio de formato.** Se agrega `caso_aplicado` («Caso aplicado», etapa Elaborar, formato
  `interactive`) en vez de convertir `ejercicio_aplicacion`, para no dejar sin estructura los recursos que ya están
  guardados, como en los ADR-019 y ADR-020. El catálogo pasa de 20 a 21 tipos y el frontend lo recibe del backend
  (HU-006). El contrato `caso_transferencia` de `schemas/elaborate.py` (hoy `infrastructure/http/schemas/elaborate.py`) (16/10) no se usa: nunca entró al catálogo.
- **Estructura.** `scenario` (la situación nueva), `task` (la consigna) y `criteria`: de 3 a 10 criterios de logro,
  cada uno con `criterion` y `fragmentIds`. Dos criterios iguales cuentan como uno. Al modelo se le pide `situacion`,
  `consigna` y `criterios` con `criterio` y `fragmentos` (etiquetas F1, F2…), también en el esquema de Gemini.
- **Qué se contrasta.** `link_criterion_sources` usa `_link_sources` (ADR-020) con un mínimo de 30 %, como los pasos de
  la exploración guiada: un criterio mezcla el concepto que aplica con verbos de desempeño («justifica», «propone»).
  La situación y la consigna no se contrastan, porque a propósito plantean un contexto que no está en el material. La
  cita equivocada se corrige, el criterio sin respaldo se quita con su motivo y con menos de 3 el caso se rechaza.
- **No repetir (C02).** Lo hace el orquestador del ADR-013, pero se ajustó qué se compara del caso. Con todo su texto,
  un caso que copiaba la explicación anterior llegaba solo al 47 % de parecido y no se rechazaba: los criterios repiten
  conceptos del material a propósito y las instrucciones para el estudiante son las mismas en todos los casos. Ahora
  `resource_text` toma del caso solo el título, la situación y la consigna, que es lo que debe ser nuevo. Los demás
  tipos se comparan igual que antes.
- **Sin calificación automática.** El estudiante escribe su solución y marca los criterios que cumple. El LMS recibe el
  porcentaje de criterios marcados, pero la actividad queda `completed` con `scorm5e.complete` (ADR-020), porque la
  solución la valora el docente. Por eso el prompt de este tipo no dice que la plataforma la califica sola
  (`TYPE_FORMAT_RULES`). El documento imprimible deja un espacio para resolver y lista los criterios con su fuente.
- **Respaldo por reglas.** El generador por reglas elige una de tres situaciones nuevas (una institución educativa,
  una pequeña empresa o una organización de la comunidad) y arma de 3 a 4 criterios con oraciones del material, cada
  uno con su etiqueta, así que siempre pasa la verificación.

## ADR-022: Recuperación Híbrida de Evidencias con Fusión RRF, Normalización y Fallback (04/11/2026)

Para la generación pedagógica 5E (HU-011), la búsqueda léxica (BM25) es insuficiente ante variaciones semánticas, mientras que la búsqueda semántica vectorial pura omite términos técnicos exactos. Además, la latencia variable de modelos externos de embedding puede bloquear el pipeline de generación.

### Decisión
1. **Fusión Híbrida:** Implementar `HybridEvidenceRetriever` combinando BM25 léxico y pgvector HNSW semántico mediante *Reciprocal Rank Fusion* (RRF) con factor de suavizado $k = 60$.
2. **Normalización de Relevancia:** Escalar el puntaje acumulado a $[0.0, 1.0]$ dividiéndolo entre el puntaje RRF máximo teórico ($\frac{2}{k + 1} \approx 0.0328$).
3. **Resiliencia y Timeouts:** Aplicar un timeout estricto de 10 segundos para la generación del vector de consulta (`embed_query`). Si ocurre timeout o falla el proveedor LLM, degradar automáticamente a BM25 sin interrumpir el servicio.
4. **Aislamiento Curricular:** Filtrar de forma determinista por `unit_id` tanto en la búsqueda léxica como en la consulta semántica.

### Consecuencias
* Se garantiza el cumplimiento del indicador de relevancia I20 (Recall@10 $\ge 0.80$).
* Tiempos de respuesta acotados ante intermitencias de la API de Gemini.
* Contrato desacoplado en `EvidenceRetrieverPort` consumido limpiamente por `GenerationService` (ya no existe en el código actual; hoy lo consumen `MaterialService` y `MaterialEvidenceAdapter`).


## ADR-023 Plan de generación antes de generar (22/11/2026)

En la revisión con el profesor del 21/11/2026 se vio que los recursos de una misma generación repetían contenido. Con la
regla de Jaccard del ADR-013, cada agente decidía solo qué redactar, y la repetición se detectaba recién al final, al
comparar el recurso terminado con los anteriores. La especificación está en
[`specs/006-plan-de-generacion/`](../../specs/006-plan-de-generacion/spec.md) (GEN-P1, GEN-P2 y GEN-P3) y las
decisiones de diseño, en su [research.md](../../specs/006-plan-de-generacion/research.md). Reemplaza al ADR-013.

- **Decisión.** Antes de generar, el docente revisa y aprueba un plan. El plan asigna a cada recurso su etapa, su tipo,
  sus conceptos propios, los conceptos que no debe desarrollar porque son de otro ítem y su evidencia congelada (los
  fragmentos que lo respaldan). La generación corre en segundo plano desde la versión aprobada del plan.
- **El plan como recurso propio (R1).** `POST /api/v1/generation-plans` crea el plan en borrador de forma síncrona,
  con `Idempotency-Key`; `PUT` guarda la edición con `expectedVersion` y `POST …/approve` lo aprueba. Crearlo es una
  sola llamada al modelo con el límite de 60 s del adaptador de Gemini; si vence o el plan es inválido, se arma con
  reglas.
- **El plan es obligatorio (R2).** `POST /api/v1/generation-requests` recibe `{planId, planVersion}`: el plan debe
  estar aprobado, en esa versión y sin usar, y al aceptar el pedido pasa a `used`. La regeneración desde Revisión lee el
  ítem del recurso en el plan y no crea un plan nuevo.
- **Alternativas evaluadas** (research.md, R1 y R2):
  - *Creación asíncrona* (`202` y consultas de estado): duplica la maquinaria de pedidos para una sola llamada
    acotada. Se reconsidera solo si el p95 de creación con Gemini supera 30 s.
  - *El plan como paso del pedido de generación*: obligaría a pausar el pedido a la espera de la aprobación del
    docente, y un pedido no se puede editar.
  - *Plan solo en el frontend*: no habría plan para el generador por reglas, para la regeneración ni para medir P4.
  - *Exigir el plan desde el primer día*: rompía el frontend y los scripts de evaluación antes de que existiera
    GEN-P3. Por eso hubo una transición con un plan implícito.
  - *Dejar el camino sin plan para siempre*: contradice el pedido del profesor, y la duplicación de esos pedidos no
    mejoraría.
- **Consecuencias.**
  - El docente da un paso más: revisar y aprobar el plan antes de generar.
  - Los planes tienen estados (`draft`, `approved`, `used`) y versiones; aprobar o editar con una versión vieja
    responde `409 PLAN_VERSION_CONFLICT`.
  - Si un fragmento del plan ya no existe en la unidad (el docente borró o volvió a procesar un documento), el pedido
    responde `409 PLAN_EVIDENCE_STALE` con los documentos afectados y el docente crea un plan nuevo; no se vuelve a
    buscar en silencio.
  - Con `GENERATION_REQUIRE_PLAN=true` (por defecto desde T021), un pedido sin plan responde `422 PLAN_REQUIRED`. La
    regeneración desde Revisión está exenta.
  - Las oraciones casi repetidas entre recursos de distinto tipo bajaron un 35 % (32,4 % → 21,2 % y 21,1 % en las dos
    corridas con plan; GEN-P4, research R7). Datos en [`docs/evidence/calidad-ia/GEN-P4/`](../evidence/calidad-ia/GEN-P4/).
  - Crear un plan con el planificador por reglas toma p95 de 40,8 ms (20 planes, T020). Datos en
    [`docs/evidence/calidad-ia/GEN-P1/`](../evidence/calidad-ia/GEN-P1/README.md).


## Notas del repo inicial

Estas secciones no son decisiones de arquitectura: son la revisión del sistema de diseño, las contradicciones de los documentos iniciales y una nota de la demo. Se conservan como estaban.

### 4. Sistema de diseño: aplicación y ajustes

Se implementaron todos los valores del documento: paleta, tipografías y escala, espaciado (4–40 px), radios (8/10/12/999),
bordes de 1 px, sin sombras salvo diálogos, barra lateral de 244 px con ítem activo `#22493E` e inactivo `#C9D6CF`,
botones de 44 px, campos con etiqueta visible, etiquetas de estado, barra de progreso de 8 px, tablas con cabecera en
versalitas e iconos de trazo 1,5 px sobre 20 px. Padding de contenido: 32 px (el documento indica 30–34 px).

#### 4.1 Contraste verificado (fórmula WCAG 2.1, calculado el 26/09/2026)

| Combinación | Declarado en el documento | Calculado | Resultado |
|---|---|---|---|
| Texto `#1A211E` sobre fondo `#F6F4EF` | 15,2:1 | 14,92:1 | AAA |
| Texto `#1A211E` sobre blanco | — | 16,40:1 | AAA |
| Secundario `#4A544F` sobre fondo | 7,4:1 | 7,15:1 | AAA |
| Secundario `#4A544F` sobre blanco | — | 7,86:1 | AAA |
| Secundario `#4A544F` sobre `#EDE9E0` | — | 6,49:1 | AA |
| Acento `#1F5C4A` sobre blanco | 6,8:1 (AA) | 7,81:1 | AAA |
| Acento sobre fondo | — | 7,11:1 | AAA |
| Acento sobre `#DCEBE3` (etiqueta aprobado) | — | 6,34:1 | AA |
| Blanco sobre acento (botón primario) | — | 7,81:1 | AAA |
| Blanco sobre `#123B30` (hover) | 10,6:1 | 12,40:1 | AAA |
| Blanco sobre `#16352C` (barra lateral) | 13,1:1 | 13,29:1 | AAA |
| `#C9D6CF` sobre `#16352C` (ítem inactivo) | — | 8,86:1 | AAA |
| Blanco sobre `#22493E` (ítem activo) | — | 10,04:1 | AAA |
| Terracota `#A84A26` sobre blanco | 5,3:1 (AA) | 5,72:1 | AA |
| Terracota sobre fondo | — | 5,20:1 | AA |
| Terracota sobre `#F6E8D8` (etiqueta en revisión) | — | 4,75:1 | AA (margen estrecho) |
| **Borde `#DCD7CC` sobre blanco** | — | **1,43:1** | **No cumple 3:1 (WCAG 1.4.11) para contorno de campos** |
| Borde `#DCD7CC` sobre fondo | — | 1,31:1 | No cumple 3:1 |

Conclusiones:

- Todo el texto cumple AA. Las cifras declaradas no coinciden exactamente con las calculadas (no se sabe sobre qué
  fondo se midieron); conviene corregirlas en el documento.
- **Incompatibilidad detectada:** el documento pide borde `#DCD7CC` en los campos de texto, pero ese borde no alcanza el
  contraste 3:1 que WCAG 2.1 (1.4.11) exige para identificar el contorno de un control. Esto contradice el criterio
  «Accesibilidad verificable» del propio documento.

#### 4.2 Propuestas de ajuste (no aprobadas)

| # | Propuesta | Detalle | Estado |
|---|---|---|---|
| D1 | Token `--color-line-strong: #8A8578` para bordes de campos, casillas, selector y zona de carga | 3,68:1 sobre blanco, 3,35:1 sobre fondo, 3,04:1 sobre `#EDE9E0`. Tarjetas y separadores siguen con `#DCD7CC` (decorativos) | Propuesta, aplicada |
| D2 | Color «marrón» de la etiqueta «En revisión» = `#A84A26` (terracota) | El documento dice «marrón» sin definir un token | Propuesta, aplicada |
| D3 | Etiqueta «Descartado»: terracota sobre blanco con borde `#DCD7CC` e icono ✕ | El documento no define esta variante; se distingue de «En revisión» por texto e icono | Propuesta, aplicada |
| D4 | Foco: contorno 2 px `#1F5C4A` con separación 2 px; blanco dentro de la barra lateral | El acento sobre `#16352C` da 1,7:1 y no se vería | Propuesta, aplicada |
| D5 | Botones deshabilitados: fondo `#EDE9E0`, texto `#4A544F` (6,49:1) | No definido en el documento | Propuesta, aplicada |
| D6 | Marca de meta en barras de indicadores: línea de 2 px en `#1A211E` | No definido | Propuesta, aplicada |
| D7 | `.h2` (Fraunces 19 px) para el enunciado de ítems; títulos de tarjeta en Public Sans 16 px | Sigue la escala del documento | Tomada |
| D8 | Registrar D1–D6 en el documento del sistema de diseño e incrementar su versión | Sección 7 del documento (gobernanza) | Pendiente del equipo |

#### 4.3 Adaptación a pantallas pequeñas (propuesta; el documento solo define 1280 px)

- **≤ 1100 px**: rejillas de 3–4 columnas pasan a 2; paneles laterales (evidencia, ayudas) bajan debajo del contenido.
- **≤ 960 px**: la barra lateral se oculta y se abre con el botón «Menú» de una barra superior `#16352C`; se cierra con
  Esc, con el botón ✕ o tocando el fondo.
- **≤ 640 px**: una columna; padding de 16 px; tablas se muestran como tarjetas apiladas con la etiqueta de cada dato;
  botones de cabecera a ancho completo; título de pantalla a 24 px.
- Estado: **Propuesta**, aplicada y verificada sin desbordamiento a 820 y 375 px.

### 5. Contradicciones y vacíos detectados en los documentos

| # | Tema | Detalle | Impacto en el frontend |
|---|---|---|---|
| C1 | Prototipo existente | `Sistema_de_Diseno_UI` (sección 8) y la Presentación afirman que el prototipo de la semana 4 «ya implementa» el sistema en seis pantallas y registra decisiones. Según el usuario, solo existe una maqueta hecha a mano y no hay código. El backlog marca HU-001 como «Pendiente» | Se construyó desde cero; no se afirma validación previa |
| C2 | Calendario | El Project Charter ubica Sprint 0 en semanas 5–6, Sprint 1 en 7–10 y el piloto en la 14. La Presentación y el Sprint Planning ubican Sprint 1 en 4–7, Sprint 2 en 8–11 y el piloto en la 11. La Presentación llama a la semana 6 «iteración 2» y la hoja Dedicación, «iteración 1» | Ninguno directo; el periodo del tablero no usa sprints |
| C3 | Épicas | La Presentación lista 13 épicas (E1–E13) y «40 historias»; el backlog v3.0 tiene 10 épicas (EP-001 a EP-010) y 41 ítems no épicos. Hay diferencias de MoSCoW (p. ej. Explore «Should» en la Presentación; EP-005 «Could Have») | Se citan los identificadores del backlog v3.0 |
| C4 | Etapas por sprint | El Charter asigna Evaluate y Explore al Sprint 1; el backlog pone Explore (HU-013) en el Sprint 2 | Ninguno |
| C5 | Fuentes del estado del arte | S1 y el Charter piden ≥ 20 fuentes; S2 contiene 16 y declara una línea de búsqueda pendiente. Plazo de OE1: semana 5 (S1) o semana 6 (Charter) | Ninguno |
| C6 | Color «marrón» | La etiqueta «En revisión» usa un «marrón» que no existe como token | Ver D2 |
| C7 | Contraste | Cifras declaradas distintas a las calculadas y borde de campos insuficiente | Ver 4.1 y D1 |
| C8 | Contratos | Existen contratos 5E en adapters/inbound/contratos y OpenAPI; futuras ampliaciones deben acordarse | Ver `docs/architecture/overview.md` (no está en este repo) |
| C9 | LMS objetivo | Moodle y Chamilo según SP-003 | Importación real pendiente en TA-006 |
| C10 | Límites de carga | No hay tamaño máximo ni lista cerrada de tipos de documento | Ver R11 y R12 |
| C11 | Roles | TA-001 exige roles docente/estudiante/administrador; el alcance actual no incluye autenticación | Usuario único de demostración |
| C12 | Capacidad | Sprint 1 planifica 65 SP con capacidad de 64 SP | Ninguno |
| C13 | I16 e I17 en el tablero | HU-021 exige mostrarlos, pero no pueden calcularse sin exportador, validador ni LMS | Se muestran como «Pendiente» sin valor inventado |

### HU-045 sesión y catálogo de demostración 09/10/2026

Implementado: sessionStorage conserva solo el identificador público de la sesión, nunca contraseñas. No autentica contra backend. courseService (ya no existe en el código actual) valida y guarda curso/unidad en el store; la versión 2 migra el estado 1 conservando decisiones. La edición mantiene identificadores, números y resultados de aprendizaje de unidades existentes; no permite eliminarlas para proteger referencias. El catálogo expone todas las unidades; el contexto global por curso queda pendiente.

El token de foco cambia a `2px solid var(--color-brand-dark)` (#16352C) por la instrucción expresa de HU-023; actualiza D4 para superficies claras. El foco de la barra lateral conserva blanco por contraste. Esta implementación no implica aprobación del asesor.
