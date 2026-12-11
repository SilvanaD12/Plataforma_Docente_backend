# Evidencia por tipo de prueba

La evidencia de ejecución del backend se agrupa por tipo de prueba. Cada carpeta de atributo (`QA-XX`) o de historia (`GEN-…`, `REV-…`, `HU-…`) conserva su contenido tal como se registró: README, resúmenes, logs, informes y capturas.

- **Atributo y responsable de QA-02 a QA-18:** salen de la tabla consolidada del [informe final de atributos de calidad](../../specs/005-atributos-calidad/report.md#2-tabla-consolidada-de-atributos-de-calidad).
- **GEN-P1, GEN-P4, REV-P3 y HU-008, HU-009 y HU-043:** no están en ese informe. Su responsable sale de su ficha: [006](../../specs/006-plan-de-generacion/spec.md) para GEN y [001](../../specs/001-revision-citas/spec.md) para REV y HU. El atributo indicado es el que miden.

| Tipo de prueba | Carpetas | Atributo ISO/IEC 25010 | Responsable |
| --- | --- | --- | --- |
| Carga y concurrencia | [QA-06](carga-y-concurrencia/QA-06/), [QA-17](carga-y-concurrencia/QA-17/) | Eficiencia de desempeño | Yan (QA-06 y QA-17) |
| Estrés y disponibilidad | [QA-16](estres-y-disponibilidad/QA-16/), [QA-18](estres-y-disponibilidad/QA-18/), [escalamiento con Docker](estres-y-disponibilidad/escalamiento-docker/) | Fiabilidad (QA-16); Eficiencia de desempeño / Fiabilidad (QA-18 y escalamiento con Docker) | Sergio (QA-16), Juan (QA-18); Juan con Sergio (escalamiento con Docker) |
| Seguridad | [QA-08](seguridad/QA-08/), [QA-15](seguridad/QA-15/) | Seguridad | Sergio (QA-08 y QA-15) |
| Fiabilidad | [QA-02](fiabilidad/QA-02/) | Confiabilidad (tolerancia a fallos y diagnóstico) | Juan |
| Calidad de la IA | [QA-05](calidad-ia/QA-05/), [QA-07](calidad-ia/QA-07/), [QA-11](calidad-ia/QA-11/), [GEN-P1](calidad-ia/GEN-P1/), [GEN-P4](calidad-ia/GEN-P4/), [REV-P3](calidad-ia/REV-P3/), [validación computacional en Colab](calidad-ia/validacion-computacional/) | Adecuación funcional (QA-05, QA-07, QA-11; también GEN-P4 y REV-P3, según su ficha); Eficiencia de desempeño (GEN-P1, según su ficha) | Yan (QA-05, GEN-P1, GEN-P4), Sergio (QA-07), Juan (QA-11, REV-P3) |
| Pruebas funcionales de Revisión y Exportación | [revision-exportacion](revision-exportacion/) | Adecuación funcional (casos CP-REV de REV-C1 a REV-C20, REV-P1 a REV-P5, HU-008, HU-009 y HU-043) | Juan |
| Interoperabilidad con LMS | [QA-03](interoperabilidad-lms/QA-03/README.md), [HU-008](interoperabilidad-lms/HU-008/), [HU-009](interoperabilidad-lms/HU-009/), [HU-043](interoperabilidad-lms/HU-043/) | Portabilidad / Compatibilidad (QA-03; también HU-008, HU-009 y HU-043, según su ficha) | Juan (QA-03 y, según la ficha 001, HU-008, HU-009 y HU-043) |
| Despliegue y mantenibilidad | [QA-04](despliegue-y-mantenibilidad/QA-04/), [QA-12](despliegue-y-mantenibilidad/QA-12/), [QA-13](despliegue-y-mantenibilidad/QA-13/), [Render](despliegue-y-mantenibilidad/render/) | N/A, cierre (QA-04); Portabilidad / Seguridad (QA-12); Mantenibilidad (QA-13); documentación del despliegue (Render) | Juan (QA-04 y Render); Juan, Silvana y Sergio (QA-12); Silvana (QA-13) |

QA-09, QA-10 y QA-14 (usabilidad, accesibilidad y eficiencia del frontend) están en el repositorio del frontend, en `docs/evidence/usabilidad-y-accesibilidad/`: [Plataforma_Docente_frontend/docs/evidence](https://github.com/SilvanaD12/Plataforma_Docente_frontend/tree/main/docs/evidence).

## Rutas dentro de logs y resultados

Los logs crudos y los JSON o CSV de resultados no se modificaron al reorganizar las carpetas: son registros de lo que se ejecutó. Si alguno menciona una ruta `docs/evidence/<ID>/…`, es la ruta de la ejecución original. La ruta actual es `docs/evidence/<tipo>/<ID>/…`.
