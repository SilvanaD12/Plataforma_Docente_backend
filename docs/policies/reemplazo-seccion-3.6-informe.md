# Reemplazo del "Pendiente de definición" — Informe Técnico, sección 3.6

En la sección 3.6 del informe técnico, el párrafo que hoy dice

> Pendiente de definición: El plazo de conservación de los materiales y el
> tratamiento de los datos de participantes en futuras evaluaciones externas.

se reemplaza por lo siguiente.

---

**Retención y consentimiento.** La política de retención y consentimiento del
proyecto está en `docs/policies/retencion-y-consentimiento.md` del repositorio
del backend. Fija qué sale hacia el proveedor del modelo, cómo se recoge el
consentimiento del docente y durante cuánto tiempo se conserva cada dato.

Hacia la API de Gemini se envían únicamente los fragmentos de evidencia
recuperados para cada solicitud, el ítem del plan con sus conceptos, el
resultado de aprendizaje elegido y las instrucciones de formato. No se envían
la identidad del docente, su correo, el token de sesión, los nombres de archivo
ni el historial de descargas.

Los plazos acordados son: el material y sus fragmentos se conservan mientras
exista el curso, con un máximo de doce meses desde la última actividad del
docente; el historial de descargas, veinticuatro meses; los archivos exportados
no se almacenan y se arman en cada exportación. La eliminación de un curso
borra sus materiales y recursos; el historial de descargas, que registra fecha,
formato y unidad sin contenido, se conserva. Las purgas por plazo todavía se
ejecutan de forma manual y se registran como evidencia: no existe aún una tarea
programada que las aplique.

Para evaluaciones futuras con participantes externos, la política exige
consentimiento informado previo y por escrito, seudonimización en el origen con
la tabla de correspondencia guardada aparte, publicación únicamente agregada,
destrucción de esa tabla al cerrar el estudio y conservación del conjunto
seudonimizado por veinticuatro meses. La plataforma se dirige a docentes
universitarios y no se evalúa con menores de edad.

La solución no implementa cifrado propio en reposo; el de la base de datos
depende del proveedor (Neon). Esta limitación se declara en la sección 6.3.
