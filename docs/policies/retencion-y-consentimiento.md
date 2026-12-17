# Política de retención y consentimiento

**Ámbito:** Plataforma Docente (`plataformadocente.tech` y `api.plataformadocente.tech`).
**Versión:** 1.0 — 16/12/2026.
**Responsables:** equipo del proyecto, Taller Integrador I, UPAO.

Esta política cubre dos preguntas que el informe técnico dejaba abiertas en la
sección 3.6: cuánto tiempo se conservan los materiales y qué se hace con los
datos de las personas que participen en evaluaciones.

Cada apartado marca si describe algo **implementado** (verificable hoy en el
código o en el despliegue) o un **compromiso** (regla acordada que todavía no
tiene control técnico que la haga cumplir sola).

---

## 1. Qué sale de la plataforma hacia el proveedor del modelo

**Implementado.** En cada solicitud de generación, la plataforma envía al
proveedor del modelo de lenguaje únicamente:

- los fragmentos de evidencia recuperados para esa solicitud, no el documento
  completo ni la biblioteca del docente;
- el ítem del plan de generación, con sus conceptos propios y los conceptos que
  no debe desarrollar;
- el resultado de aprendizaje elegido y los conceptos de unidades anteriores
  del mismo curso;
- las instrucciones de formato del tipo de recurso.

**Implementado.** No se envían: la identidad del docente, su correo, el token
de sesión, los nombres de archivo originales ni el historial de descargas. El
docente se identifica ante la plataforma, no ante el proveedor.

**Implementado.** Las claves del proveedor viven en las variables de entorno
del servidor y nunca están en el repositorio.

**Compromiso.** El proveedor en producción es Google (API de Gemini). Si el
equipo cambia de proveedor o de familia de modelos, esta sección se actualiza
antes del cambio y el aviso de la pantalla de carga de material se modifica en
el mismo despliegue.

### Qué hace el proveedor con eso

**Compromiso.** El equipo usa la API de pago o el nivel gratuito según la
configuración del despliegue, y asume que el contenido enviado puede ser
retenido por el proveedor durante el plazo que fijen sus propias condiciones.
Por eso rige la regla siguiente, que es la protección real:

> No se sube a la plataforma material que el docente no pueda compartir con un
> servicio externo de terceros.

Esa regla se comunica en el punto de carga, no en un documento aparte.

---

## 2. Consentimiento del docente

**Implementado.** Al subir cada material, el docente confirma que tiene derecho
de uso sobre ese archivo. La confirmación es por archivo, no una aceptación
única al registrarse, y la API rechaza la carga sin ella.

**Compromiso.** El texto de esa confirmación debe decir las tres cosas, en una
sola frase legible: que el material se procesa, que fragmentos suyos se envían
a un proveedor externo de IA, y que el docente declara tener derecho a usarlo.

**Compromiso.** El docente puede retirar su consentimiento eliminando el
material o el curso. No hace falta solicitarlo a nadie ni esperar.

---

## 3. Plazos de conservación

**Compromiso.** Los plazos que fija esta política:

| Dato | Plazo | Qué lo borra |
| --- | --- | --- |
| Material subido (archivo y su texto extraído) | Mientras el curso exista, y como máximo 12 meses desde la última actividad del docente | Eliminar el curso, o la purga anual |
| Fragmentos y sus embeddings | Igual que el material del que salen | Se eliminan con el documento |
| Recursos generados, aprobados o descartados | Igual que la unidad a la que pertenecen | Eliminar el curso |
| Planes y pedidos de generación | Igual que la unidad | Eliminar el curso |
| Archivos exportados (Moodle XML, SCORM, HTML) | No se conservan | Se arman al vuelo en cada exportación |
| Historial de descargas (fecha, formato, unidad) | 24 meses | Purga anual |
| Cuenta del docente y sesiones | Mientras la cuenta exista; las sesiones caducan a las 8 horas | Cerrar sesión revoca el token |

**Implementado.** Al eliminar un curso se eliminan sus materiales y recursos
asociados. El historial de descargas se conserva: guarda fecha, formato y
unidad, no el contenido del recurso.

**Implementado.** Los archivos exportados no se almacenan. Para volver a
obtener uno hay que exportar de nuevo desde la unidad.

**Compromiso.** La purga por inactividad de 12 meses y la de 24 meses del
historial todavía no tienen una tarea programada que las ejecute. Hasta que
exista, la purga es manual y queda registrada en
`docs/evidence/despliegue-y-mantenibilidad/`.

---

## 4. Datos de participantes en evaluaciones

El piloto con docentes y estudiantes externos no se realizó en este ciclo. Las
reglas siguientes aplican a cualquier evaluación futura, y son compromisos.

- **Consentimiento informado previo y por escrito.** Antes de cualquier
  medición, cada participante recibe qué se mide, cuánto dura, qué se guarda y
  cómo se retira del estudio. Retirarse no exige explicar el motivo.
- **Seudonimización en el origen.** Los datos de la evaluación se registran con
  un código (`P01`, `P02`…). La tabla que une el código con la persona se
  guarda aparte del conjunto de datos y solo la tiene quien coordina el
  estudio.
- **Publicación agregada.** Los resultados se informan por grupo. Ningún
  resultado individual, ninguna cita textual que identifique a alguien, ninguna
  captura con el nombre de un participante.
- **Plazo.** La tabla de correspondencia se destruye al cerrar el estudio. El
  conjunto seudonimizado se conserva 24 meses para permitir verificación, y
  después se elimina.
- **Material ajeno.** Si un participante aporta material de su curso, aplica la
  sección 2: confirma derechos de uso y puede retirarlo.
- **Menores de edad.** La plataforma está dirigida a docentes universitarios.
  No se evalúa con menores de edad.

---

## 5. Lo que esta política no cubre

- **Cifrado en reposo.** La plataforma no implementa cifrado propio en reposo.
  Depende del que ofrezca el proveedor de base de datos (Neon).
- **Multi-institución.** El despliegue productivo multiinstitucional está fuera
  del alcance del proyecto, y con él los acuerdos de tratamiento de datos entre
  instituciones.
- **Registros del proveedor de infraestructura.** Vercel, Render y Neon
  mantienen sus propios registros de acceso, sujetos a sus condiciones.

---

## 6. Revisión

**Compromiso.** Esta política se revisa al cambiar de proveedor de modelo, al
abrir la plataforma a una institución distinta y antes de iniciar cualquier
evaluación con participantes. El historial de cambios queda en el repositorio.
