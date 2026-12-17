# Catálogo de capturas de evidencia

Lista de verificación para el cierre del 18/12/2026. Cada casilla es una
captura. Marcar solo cuando el archivo ya está en su carpeta del repositorio,
no cuando se tomó.

**Responsables:** JA = Juan Alegría · SD = Silvana Díaz · YL = Yan Liu Dai ·
SC = Sergio Celi.

---

## Reglas que valen para todas

1. Pantalla completa, nunca un recorte del mensaje.
2. Barra de direcciones legible: debe distinguirse producción de local.
3. Fecha y hora del sistema visibles.
4. Para todo caso de error, la pestaña Red abierta con el código HTTP visible.
5. En terminal, el comando completo arriba y el resumen de conteos abajo.
6. El commit a la vista (`git rev-parse --short HEAD`), igual al de la release.
7. Ninguna clave visible. Solo `LLM_MODEL` se muestra sin ocultar.
8. PNG sin recomprimir, texto legible al 100 %.
9. Nombre `NN-slug.png`, dos dígitos, en orden de ocurrencia.
10. Pie: «Ilustración N: qué muestra · entorno · fecha» + «Fuente: Plataforma Docente».

**Ruta:** `docs/evidence/<area>/<ID>/capturas/NN-slug.png`

**Regla que más observaciones evita:** toda pantalla con datos sale del backend
real, nunca de la API simulada.

---

## Caja negra — 31 capturas (JA)

Van en «Estado final de las variables» de cada escenario del Anexo 9.

### Escenario 1 · Registro de cuenta docente
- [ ] `01-registro-campos-vacios.png` — mensajes de campo obligatorio + 422 en la pestaña Red
- [ ] `02-registro-correo-invalido.png` — mensaje de formato + 422 `INVALID_PARAMETERS` en el cuerpo
- [ ] `03-registro-correo-duplicado.png` — 409 y mensaje que no revela si la cuenta existe
- [ ] `04-registro-correcto.png` — pantalla con sesión iniciada + 201

### Escenario 2 · Inicio de sesión y bloqueo
- [ ] `05-login-password-incorrecta.png` — mensaje genérico + 401
- [ ] `06-login-429-bloqueo.png` — 429 con cabecera `Retry-After` desplegada
- [ ] `07-ruta-protegida-401.png` — `GET /api/v1/downloads` sin sesión
- [ ] `08-login-correcto.png` — «Mis cursos» con cursos reales + 200

### Escenario 3 · Carga de material
- [ ] `09-tipo-no-permitido.png` — rechazo del archivo + 400
- [ ] `10-archivo-25mb-413.png` — 413 y aviso de tamaño
- [ ] `11-sin-confirmar-derechos.png` — **texto de la casilla de consentimiento legible entero**
- [ ] `12-material-procesado.png` — «Listo para generar» + número de fragmentos

### Escenario 4 · Búsqueda de evidencia
- [ ] `13-sin-material-procesado.png` — 400 `NO_PROCESSED_MATERIAL`
- [ ] `14-evidencia-recuperada.png` — fragmentos con documento, página y relevancia
- [ ] `15-wikipedia-licencia.png` — artículo traído con CC BY-SA 4.0 visible

### Escenario 5 · Plan de generación
- [ ] `16-tema-no-cubierto.png` — 422 `INSUFFICIENT_EVIDENCE` con los términos faltantes
- [ ] `17-tipo-fuera-modalidad.png` — 422 `RESOURCE_TYPE_NOT_IN_MODALITY`
- [ ] `18-plan-vista-previa.png` — unidad, etapa, tipo y cantidad
- [ ] `19-plan-borrador-editado.png` — propósito modificado, versión 1
- [ ] `20-plan-aprobado-v2.png` — propósito conservado + botón Generar habilitado

> 18, 19 y 20 reemplazan las figuras 11a–11c del informe (se tomaron con el planificador por reglas).

### Escenario 6 · Generación desde plan aprobado
- [ ] `21-plan-no-aprobado.png` — 422 `PLAN_NOT_APPROVED`
- [ ] `22-version-vieja-409.png` — 409 `PLAN_VERSION_CONFLICT`
- [ ] `23-evidencia-obsoleta.png` — 409 `PLAN_EVIDENCE_STALE` nombrando el documento
- [ ] `24-tercer-pedido-429.png` — 429 `TOO_MANY_ACTIVE_REQUESTS` con `Retry-After`
- [ ] `25-pedido-aceptado-202.png` — 202 + seguimiento con un paso por ítem
- [ ] `26-recursos-con-citas.png` — citas F1/F2 visibles + **qué generador respondió**

> 26 es la que sostiene el determinismo: debe verse si redactó el modelo o las reglas.

### Escenario 7 · Revisión docente
- [ ] `27-recurso-con-evidencia.png` — recurso junto a sus fragmentos resaltados
- [ ] `28-exportar-con-pendientes.png` — rechazo por regla de aprobación + motivo
- [ ] `29-tres-estados.png` — Pendientes, Aprobados y Descartados con conteos **reales**

> 29 reemplaza la figura 12 del informe (datos simulados).

### Escenario 8 · Exportación
- [ ] `30-tres-descargas.png` — Moodle XML, SCORM 1.2 y HTML con sus tamaños
- [ ] `31-historial-descargas.png` — tres entradas con fecha, formato y unidad

---

## Caja blanca (JA)

- [ ] `grafo-01-login.png` — nodos numerados + complejidad ciclomática al pie
- [ ] `grafo-02-generacion.png` — ídem, flujo de generación desde plan aprobado
- [ ] `grafo-03-exportacion.png` — ídem, flujo de exportación
- [ ] `grafo-cobertura.png` — los grafos con los nodos cubiertos marcados y el nombre de la prueba
- [ ] `arquitectura-346.png` — `pytest backend/tests/architecture` + resumen
- [ ] `bandit.png` — comando, líneas analizadas y hallazgos
- [ ] `semgrep.png` — comando, reglas y hallazgos
- [ ] `cobertura.png` — reporte **por módulo**, no solo el total

> Los tres grafos no existen hoy. Sin ellos el documento no cumple lo pedido.

---

## Carga y estrés (YL)

- [ ] `locust-escenario.png` — `locustfile.py` con rutas y pesos
- [ ] `locust-ejecucion.png` — usuarios, req/s y % de fallos en vivo
- [ ] `locust-tabla.png` — tabla final por ruta con p50 y p95
- [ ] `locust-graficos.png` — las tres curvas
- [ ] `jmeter-plan.png` — árbol con los escalones de hilos
- [ ] `jmeter-resumen.png` — informe agregado con el quiebre en 400 hilos
- [ ] `generador-usado.png` — `LLM_PROVIDER` y `DEMO_CATALOG` **antes** de lanzar

> `generador-usado.png` cierra la observación 10 y hoy falta en toda la evidencia de QA-16.

---

## Humo (JA)

- [ ] `health.png` — `curl .../health` con comando y JSON
- [ ] `health-dependencies.png` — Neon, Gemini y Wikipedia en `up`
- [ ] `cabeceras.png` — `curl -I` con nosniff, CSP y referrer-policy
- [ ] `swagger.png` — `/docs` con las 38 rutas
- [ ] `render-deploy.png` — último deploy en vivo, commit y «Certificate Issued»
- [ ] `neon-migraciones.png` — extensión `vector` y migraciones al día

---

## Integración (SD y JA)

- [ ] `integracion-139.png` — comando y 139 aprobadas
- [ ] `contrato-openapi.png` — comparación en verde + **versión de FastAPI visible**
- [ ] `ci-backend.png` y `ci-frontend.png` — Success sobre `main`, con corrida y commit
- [ ] `playwright-backend-real.png` — las 2 pruebas en verde tras arreglar selectores

> La del contrato debe mostrar la versión de FastAPI: explica el fallo que el profesor atribuyó a una librería.

---

## Agentes y calidad de la generación (YL)

- [ ] `rechazo-c06.png` — caso C-06 terminando en `INSUFFICIENT_EVIDENCE`
- [ ] `ragas-por-caso.png` — fidelidad, relevancia y recall **por caso**, no el promedio
- [ ] `ragas-con-plan.png` — la misma tabla para recursos generados desde plan aprobado
- [ ] `repeticion-con-sin-plan.png` — porcentajes y el valor de p de Mann-Whitney
- [ ] `comparacion-recuperacion.png` — BM25, densa, RRF y convexa sobre las mismas consultas (SC)
- [ ] `juez-dos-modelos.png` — las dos corridas lado a lado con el nombre del juez visible
- [ ] `colab-2066.png` — celda final con 2066 pruebas y commit verificado

---

## Interoperabilidad con LMS (JA)

- [ ] `moodle-import-xml.png` — conteo de preguntas importadas y cero errores
- [ ] `moodle-banco-preguntas.png` — preguntas en su categoría + una en vista previa
- [ ] `moodle-import-scorm.png` — paquete subido y actividad creada
- [ ] `canvas-import-scorm.png` — registro de importación en «Completed»
- [ ] `canvas-contenido.png` — recurso abierto, con la URL de Canvas visible
- [ ] `chamilo-import-scorm.png` — lección creada con sus páginas
- [ ] `chamilo-cuestionario-resuelto.png` — **respondido de principio a fin**, con puntaje, tiempo e insignia
- [ ] `reimport-produccion.png` — XML de producción reimportado + su SHA-256 en terminal al lado

> `chamilo-cuestionario-resuelto.png` cierra la observación 7. No basta importarlo: pidió abrirlo y responderlo.

---

## End-to-end (JA)

- [ ] Video completo de la ejecución programada, sin cortes, con los errores provocados a propósito
- [ ] `playwright-comando.png` — comando y resumen final
- [ ] `carpeta-capturas.png` — las capturas numeradas en el explorador de archivos
- [ ] `playwright-reporte.png` — reporte HTML con pasos y tiempos

> Las capturas numeradas son las mismas 31 de caja negra. Una corrida, dos documentos.

---

## Manuales (SD)

- [ ] Una captura por paso del recorrido, con el elemento a pulsar en recuadro rojo
- [ ] Manual de instalación: terminal de cada comando con su salida
- [ ] Aplicación levantada en el navegador al final

---

## Capstone (los cuatro)

- [ ] Aplicación funcionando (captura de producto, no de prueba)
- [ ] Recurso importado y visible dentro del LMS
- [ ] Gráficos del estudio económico
- [ ] Las de pruebas van referenciadas en anexos, no repetidas en el cuerpo
