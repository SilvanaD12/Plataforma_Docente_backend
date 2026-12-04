# Notebooks

## `validacion_computacional.ipynb`

Vuelve a ejecutar la validación computacional del backend, de arriba abajo:

- las pruebas automáticas;
- QA-05 (rechazo sin evidencia);
- la recuperación con BM25;
- T020 (latencia del plan);
- la estadística de GEN-P4;
- de forma opcional, la evaluación con Gemini.

El procedimiento es fijo: código del repositorio, datos guardados, comandos y umbrales. Solo la celda 7 depende de un modelo externo, y su respuesta puede variar aun con temperatura 0.

El notebook se guarda sin salidas. Cada ejecución deja su evidencia en `/content/evidencia/` y ofrece descargarla en un ZIP.

### Cómo abrirlo en Colab

El repositorio es privado, así que Colab no puede abrirlo con un enlace público. Hay dos formas:

- **Subir el archivo.** En [Colab](https://colab.research.google.com), *Archivo → Subir notebook* y elige `notebooks/validacion_computacional.ipynb` de una copia local del repositorio.
- **Desde GitHub.** En Colab, *Archivo → Abrir notebook → GitHub*, marca «Incluir repositorios privados» y autoriza a Colab con tu cuenta de GitHub, que debe tener acceso al repositorio. Busca `SilvanaD12/Plataforma_Docente_backend` y abre `notebooks/validacion_computacional.ipynb`.

Esto solo abre el notebook: el código del repositorio lo descarga la celda 1, con el `GITHUB_TOKEN` o con un ZIP (ver abajo). Después, *Entorno de ejecución → Ejecutar todo*.

### Secretos

Se configuran en el panel de Secrets de Colab (icono de la llave), con acceso activado para este notebook. Ninguno es obligatorio. El notebook nunca los imprime ni los guarda: cualquier salida que los contenga se reemplaza por `***`.

| Secreto | Para qué | Si falta |
| --- | --- | --- |
| `GITHUB_TOKEN` | Clonar el repositorio privado (celda 1). Basta un token *fine-grained* de solo lectura (*Contents: Read-only*) para este repositorio. Viaja en una cabecera HTTP y no queda en `.git/config`. | La celda 1 pide subir un ZIP del repositorio (*Code → Download ZIP* en GitHub, o un ZIP de la copia local). Con ZIP, el resumen dice que el commit es desconocido. |
| `GEMINI_API_KEY` | Celda 7: el backend redacta con Gemini y Ragas lo usa como juez. **Consume créditos.** | La celda 7 se salta con un mensaje y las demás corren igual. |

### Celdas y tiempos aproximados

Tiempos medidos en local (Apple M1). En Colab suelen ser algo mayores.

| Celda | Qué valida | Usa API | Tiempo |
| --- | --- | --- | --- |
| 0. Configuración | Rutas, carpeta de evidencia y funciones comunes | No | < 1 s |
| 1. Preparación | Clona (o recibe el ZIP), instala `backend[dev]` y muestra versiones | No (solo GitHub) | 1–3 min |
| 2. Pruebas automáticas | Unitarias, integración, arquitectura y e2e con SQLite y `LLM_PROVIDER=rules` | No | 3–5 min |
| 3. QA-05 | Cobertura del tema y rechazo de C-06 con `INSUFFICIENT_EVIDENCE` | No | ~10 s |
| 4. Recuperación BM25 | `corpus_t067` con los casos C-01 a C-05: ningún fragmento del distractor | No | ~5 s |
| 5. T020 | `scripts/measure_plan_latency.py` con el planificador por reglas: p50, p95 y máximo | No | ~15 s |
| 6. GEN-P4 | Oraciones casi repetidas por pedido, con y sin plan, y U de Mann–Whitney (`scipy`) | No | < 1 s |
| 7. Gemini (opcional) | `collect_samples.py` y `run_ragas.py` con C-01 a C-06, `LLM_TEMPERATURE=0` | **Sí** | 15–25 min |
| 8. Resultados | `resumen.md` y ZIP de `/content/evidencia/` | No | < 5 s |

**Resultado esperado de las celdas 2 a 6** (verificación local del 03/12/2026, en [`docs/evidence/GEN-P4/colab-validacion-local.txt`](../docs/evidence/GEN-P4/colab-validacion-local.txt)):

- **Celda 2:** todas las pruebas pasan.
- **Celda 3:** pasan las 24 pruebas de QA-05.
- **Celda 4:** 0 fragmentos del distractor.
- **Celda 5:** p95 de creación del plan muy por debajo de 1 s.
- **Celda 6:** U = 42, p unilateral = 0,020 y r = 0,68 (correlación biserial por rangos; con r = z/√N da 0,54).

### Evidencia que genera

En `/content/evidencia/`:

- **Salida de cada celda:** `NN_<nombre>.txt`.
- **Salida completa de cada comando:** pytest, scripts y backend, también en `.txt`.
- **Tablas:** `.csv`.
- **Informes:** los JUnit de pytest (`.xml`) y el JSON de la latencia.
- **`resumen.md`:** la fecha, el commit, las versiones y el resultado de cada validación.

### Fuera de Colab

Las celdas 0 y 2 a 8 también corren en un Jupyter local con el entorno del backend (`backend/.venv`), con `REPO_DIR` apuntando a la copia del repositorio y `EVIDENCIA_DIR` a una carpeta de salida. La celda 1 solo instala dentro de Colab, y la 7 solo lee la clave de los Secrets de Colab. La celda 6 necesita `scipy`, que Colab trae instalado pero el backend no declara como dependencia.
