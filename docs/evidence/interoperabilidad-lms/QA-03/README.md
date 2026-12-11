# QA-03 · Importación en Moodle de los tres tipos de preguntas

## Objetivo

Comprobar que un archivo Moodle XML exportado por la plataforma con los tres tipos de preguntas que soporta desde el
Sprint 2 (opción múltiple, verdadero o falso y emparejamiento) se importa sin errores en Moodle, y que se conservan las
calificaciones (100 % y 0 %) y la retroalimentación. Atributo: Portabilidad / Compatibilidad. Responsable: Juan.

## Entorno

- **Moodle:** 5.3.1 (Build: 20261112), sitio de pruebas `sandbox.moodledemo.net`. La versión exacta está anotada en la
  [matriz TA-006](../../../compatibility/TA-006-matriz.md) y en la
  [spec 001](../../../../specs/001-revision-citas/spec.md); en las capturas de esta carpeta solo se ve «Sandbox 5.3»
  ([`qa03-03`](qa03-03-banco-preguntas-categoria.png)).
- **Fecha:** 15/11/2026, según la matriz TA-006. Las capturas muestran la hora del sitio de pruebas: 16 November 2026,
  1:42 AM.
- **Cuenta:** el administrador del sitio de pruebas, en el banco de preguntas del curso «My first course». El sitio se
  reinicia cada hora, así que las preguntas importadas ya no existen.

## Archivo XML usado

[`qa03-20261115-moodle-all-types.xml`](qa03-20261115-moodle-all-types.xml), exportado por la plataforma. Contiene una
categoría (`$course$/top/RED-402 · Unidad 1/Nivel 2 · Intermedio`) y **7 preguntas**:

| Tipo | `<question type>` | Cantidad | Detalle |
|---|---|---|---|
| Emparejamiento | `matching` | 1 | 6 pares (`<subquestion>` con su `<answer>`) |
| Verdadero o falso | `truefalse` | 5 | Una pregunta por afirmación; `true` y `false` con 100 % y 0 % |
| Opción múltiple | `multichoice` | 1 | 4 opciones: una con 100 % y tres con 0 % |
| **Total** | | **7** | Sin contar el elemento `type="category"` |

## Pasos de importación

1. Entrar al curso › **Banco de preguntas** › **Importar**.
2. En **Formato de archivo**, elegir **Formato Moodle XML**. Se dejó **Detener en caso de error** en «Sí».
3. En **Importar preguntas desde un archivo**, elegir `qa03-20261115-moodle-all-types.xml`
   ([`qa03-01`](qa03-01-formulario-con-xml.png)).
4. Pulsar **Importar**.

La interfaz del sitio de pruebas está en inglés: «Question bank › Import», «Moodle XML format», «Stop on error»,
«Import».

## Resultado

**Cumple.** Moodle importó el archivo sin errores:

- Mensaje «Parsing questions from import file» seguido de **«Importing 7 questions from file»**
  ([`qa03-02`](qa03-02-resultado-importacion.png)).
- Las preguntas aparecen en el banco de preguntas con estado «Ready» y versión v1
  ([`qa03-03`](qa03-03-banco-preguntas-categoria.png) y [`qa03-04`](qa03-04-lista-preguntas-importadas.png)).
- Según la matriz TA-006, cada tipo conserva su formato (`matching` con `<subquestion>` y `<answer>`, `truefalse`
  con `<answer fraction="100|0">` y `multichoice` con el texto en CDATA), y se conservan la retroalimentación
  específica y la general («Para repasar…»).

## Capturas

| Captura | Qué muestra |
|---|---|
| [`qa03-01-formulario-con-xml.png`](qa03-01-formulario-con-xml.png) | Formulario de importación con el XML elegido y «Stop on error» en «Yes» |
| [`qa03-02-resultado-importacion.png`](qa03-02-resultado-importacion.png) | «Importing 7 questions from file» |
| [`qa03-03-banco-preguntas-categoria.png`](qa03-03-banco-preguntas-categoria.png) | Las 5 preguntas de verdadero o falso en el banco («Sandbox 5.3») |
| [`qa03-04-lista-preguntas-importadas.png`](qa03-04-lista-preguntas-importadas.png) | Banco de preguntas con el filtro por categoría |

## Relacionado

- [Matriz TA-006](../../../compatibility/TA-006-matriz.md), fila «Moodle XML (3 tipos)».
- [`specs/005-atributos-calidad/report.md`](../../../../specs/005-atributos-calidad/report.md), fila de QA-03.
- [HU-043](../HU-043/): primera importación en Moodle, con una pregunta de opción múltiple.
- Pruebas del exportador: `backend/tests/unit/test_moodle_xml_exporter.py`.
