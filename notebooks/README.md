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

El notebook se guarda sin salidas. Cada ejecución deja su evidencia en su propia carpeta y ofrece descargarla en un ZIP (ver [Evidencia que genera](#evidencia-que-genera)).

Si una validación falla, queda registrada en el resumen y el notebook sigue hasta el final. Solo la celda 1 lo detiene: cuando el commit no es el esperado o el árbol de trabajo no está limpio.

### Cómo abrirlo en Colab

El repositorio es privado, así que Colab no puede abrirlo con un enlace público. Hay dos formas:

- **Subir el archivo.** En [Colab](https://colab.research.google.com), *Archivo → Subir notebook* y elige `notebooks/validacion_computacional.ipynb` de una copia local del repositorio.
- **Desde GitHub.** En Colab, *Archivo → Abrir notebook → GitHub*, marca «Incluir repositorios privados» y autoriza a Colab con tu cuenta de GitHub, que debe tener acceso al repositorio. Busca `SilvanaD12/Plataforma_Docente_backend` y abre `notebooks/validacion_computacional.ipynb`.

Esto solo abre el notebook: el código del repositorio lo descarga la celda 1, con el `GITHUB_TOKEN` o con un ZIP (ver abajo). Después:

1. Completa el formulario de la celda 1 (ver [Fijar el commit de la entrega](#fijar-el-commit-de-la-entrega)).
2. *Entorno de ejecución → Ejecutar todo*.

### Fijar el commit de la entrega

La celda 1 tiene dos parámetros de formulario:

| Parámetro | Por defecto | Qué hace |
| --- | --- | --- |
| `REPO_REF` | `main` | La rama o etiqueta que se clona. |
| `COMMIT_ESPERADO` | vacío | El SHA completo, o un prefijo de al menos 7 caracteres, del commit que se entrega. |

Para una entrega, fija `COMMIT_ESPERADO` con el commit que se va a evaluar. Se obtiene con `git rev-parse HEAD` en la rama de la entrega, o en GitHub, en la lista de commits.

Con el commit fijado, la celda 1:

- **Con `GITHUB_TOKEN`:**
  - clona `REPO_REF` y hace checkout de `COMMIT_ESPERADO`;
  - comprueba con `git rev-parse HEAD` que coincide;
  - comprueba que el árbol de trabajo esté limpio (`git status --porcelain` vacío).

  Si el commit no existe, no coincide o el árbol no está limpio, **se detiene** con un mensaje.
- **Con ZIP:** lee el SHA que GitHub guarda como comentario del ZIP de *Code → Download ZIP* y lo compara con `COMMIT_ESPERADO`. Si no coincide, se detiene. Con un ZIP sin comentario (por ejemplo, uno armado a mano) el commit no se puede comprobar:
  - con `COMMIT_ESPERADO` fijado, **se detiene** y pide descargar el ZIP desde GitHub o usar `GITHUB_TOKEN`;
  - sin `COMMIT_ESPERADO`, el commit queda «no verificado» y la validación sigue.

`resumen.md` muestra el commit y su estado:
- **verificado:** coincide con `COMMIT_ESPERADO`;
- **no fijado:** `COMMIT_ESPERADO` vacío; se valida lo que haya en `REPO_REF`;
- **no verificado:** ZIP sin SHA y `COMMIT_ESPERADO` vacío.

### Secretos

Se configuran en el panel de Secrets de Colab (icono de la llave), con acceso activado para este notebook. Ninguno es obligatorio. El notebook nunca los imprime ni los guarda: cualquier salida que los contenga se reemplaza por `***`.

| Secreto | Para qué | Si falta |
| --- | --- | --- |
| `GITHUB_TOKEN` | Clonar el repositorio privado (celda 1). Basta un token *fine-grained* de solo lectura (*Contents: Read-only*) para este repositorio. Viaja en una cabecera HTTP y no queda en `.git/config`. | La celda 1 pide subir un ZIP del repositorio (*Code → Download ZIP* en GitHub, o un ZIP de la copia local). Con un ZIP sin el SHA como comentario, el commit queda «no verificado» si `COMMIT_ESPERADO` está vacío; si está fijado, el notebook se detiene. |
| `GEMINI_API_KEY` | Celda 7: el backend redacta con Gemini y Ragas lo usa como juez. **Consume créditos.** | La celda 7 se salta con un mensaje y las demás corren igual. |

### Celdas y tiempos aproximados

Tiempos medidos en local (Apple M1). En Colab suelen ser algo mayores.

| Celda | Qué valida | Usa API | Tiempo |
| --- | --- | --- | --- |
| 0. Configuración | Rutas, carpeta de evidencia y funciones comunes | No | < 1 s |
| 1. Preparación | Clona `REPO_REF` (o recibe el ZIP), verifica `COMMIT_ESPERADO` y el árbol limpio, instala `backend[dev]` y muestra versiones | No (solo GitHub) | 1–3 min |
| 2. Pruebas automáticas | Unitarias, integración, arquitectura y e2e con SQLite y `LLM_PROVIDER=rules` | No | 3–5 min |
| 3. QA-05 | Cobertura del tema y rechazo de C-06 con `INSUFFICIENT_EVIDENCE` | No | ~10 s |
| 4. Recuperación BM25 | `corpus_t067` con los casos C-01 a C-05: ningún fragmento del distractor | No | ~5 s |
| 5. T020 | `scripts/measure_plan_latency.py` con el planificador por reglas: p50, p95 y máximo | No | ~15 s |
| 6. GEN-P4 | Oraciones casi repetidas por pedido, con y sin plan, y U de Mann–Whitney (`scipy`) | No | < 1 s |
| 7. Gemini (opcional) | `collect_samples.py` y `run_ragas.py` con C-01 a C-06, `LLM_TEMPERATURE=0`. Ver [Estados de la celda 7](#estados-de-la-celda-7) | **Sí** | 15–25 min |
| 8. Resultados | `resumen.md` y el ZIP de la carpeta de esta ejecución | No | < 5 s |

**Resultado esperado de las celdas 2 a 6** (verificación local del 03/12/2026, en [`docs/evidence/calidad-ia/GEN-P4/colab-validacion-local.txt`](../docs/evidence/calidad-ia/GEN-P4/colab-validacion-local.txt)):

- **Celda 2:** todas las pruebas pasan.
- **Celda 3:** pasan las 24 pruebas de QA-05.
- **Celda 4:** 0 fragmentos del distractor.
- **Celda 5:** p95 de creación del plan muy por debajo de 1 s.
- **Celda 6:** U = 42, p unilateral = 0,020 y r = 0,68 (correlación biserial por rangos; con r = z/√N da 0,54).

**Celda 2 y el paquete `tests`.** Colab trae instalada una librería con un paquete regular llamado `tests`. Si `backend/tests/` fuera un paquete de espacio de nombres (sin `__init__.py`), Python resolvería `tests` a esa librería y la recolección fallaría con «No module named 'tests.unit'» o «'tests.support'». Por eso el repositorio define `tests/` y `tests/support/` como paquetes regulares.

**Versiones de Colab.** Colab trae paquetes preinstalados en versiones viejas (por ejemplo, FastAPI), y `pip install -e` no los actualiza si ya cumplen el mínimo de `pyproject.toml`. Por eso la celda 1 instala con `--upgrade --upgrade-strategy eager`, para tener las mismas versiones que el CI en un entorno nuevo; si no, `test_versioned_openapi_is_up_to_date` falla porque el `openapi.json` generado no coincide con el guardado.

**Una prueba omitida es esperada.** Sin la celda 7 no está instalado `langchain_openai`, así que se omite `tests/unit/test_run_ragas.py::test_the_judge_embeddings_send_raw_text_to_the_gemini_endpoint`. Las omitidas no cuentan como fallidas: la celda 2 sigue en «cumple».

### Estados de la celda 7

La celda 7 separa «la evaluación terminó» de «se alcanzó la meta».

**La meta:** `faithfulness` ≥ 0,90 (`META_FAITHFULNESS`) en cada caso de C-01 a C-05, con los dos contextos (recuperado y citado), y C-06 rechazado sin recursos.

| Estado | Cuándo |
| --- | --- |
| «falló» | Un paso no terminó (instalación, `collect_samples.py` o algún `run_ragas.py`, por código de salida o excepción) o no hay ningún puntaje. |
| «parcial (N de 6 casos)» | Los pasos terminaron, pero algún caso no se pudo evaluar: sin muestra, redactado por el respaldo por reglas, sin puntaje en algún contexto, o C-06 sin resultado. |
| «evaluada, no alcanza la meta» | Se evaluaron los 6 casos, pero alguno quedó bajo 0,90 en algún contexto, o C-06 no se rechazó. |
| «cumple» | Se evaluaron los 6 casos y todos alcanzan la meta. |
| «omitida» | No hay `GEMINI_API_KEY` en los Secrets de Colab. |

**El detalle** da siempre:
- el promedio de `faithfulness` por contexto;
- cada caso bajo la meta, con su valor y su contexto;
- los pasos que no terminaron y los casos sin evaluar, si los hay;
- lo que registró el backend: pasos con respaldo y errores del proveedor.

Por ejemplo, con los valores medidos en QA-05: «faithfulness promedio 0.97 (recuperado) / 0.98 (citado) · bajo la meta de 0.90: C-04 0.85 (recuperado)» → «evaluada, no alcanza la meta». Los números usan punto decimal, como el resto del resumen que genera el notebook.

Si la celda 7 corrió, `resumen.md` agrega una línea con esta diferencia entre «evaluada» y «cumple».

### Evidencia que genera

Cada ejecución tiene su propia carpeta, así ninguna pisa a otra:

```
/content/evidencia/
├── 20261204T051022Z_1c69d09/      # <AAAAMMDDTHHMMSSZ>_<commit corto>, en UTC
│   ├── resumen.md
│   ├── 01_preparacion.txt … 08_resultados.txt
│   ├── 02_pruebas.csv, 04_recuperacion.csv, …
│   └── 07_gemini/                 # solo si corrió la celda 7
└── 20261204T051022Z_1c69d09.zip   # el ZIP se llama igual que la carpeta
```

- **Nombre de la carpeta.** Hasta que la celda 1 conoce el commit, la carpeta se llama `<fecha>_en-curso`. Con un ZIP sin SHA, termina en `_sin-commit`.
- **Carpeta base.** `EVIDENCIA_DIR`, si está definida, reemplaza a `/content/evidencia`.

Qué guarda cada carpeta:

- **Salida de cada celda:** `NN_<nombre>.txt`.
- **Salida completa de cada comando:** pytest, scripts y backend, también en `.txt`.
- **Tablas:** `.csv`.
- **Informes:** los JUnit de pytest (`.xml`) y el JSON de la latencia.
- **`resumen.md`:** la fecha, la carpeta, el commit con su estado («verificado», «no fijado» o «no verificado»), las versiones y el resultado de cada validación.

### Fuera de Colab

Todas las celdas también corren en un Jupyter local con el entorno del backend (`backend/.venv`), con `REPO_DIR` apuntando a la copia del repositorio y `EVIDENCIA_DIR` a la carpeta base de salida.

- **Celda 1.** No clona ni instala, pero verifica el commit de la copia local y que su árbol esté limpio. `COMMIT_ESPERADO` también se puede pasar como variable de entorno.
- **Celda 7.** Solo lee la clave de los Secrets de Colab, así que fuera de Colab queda «omitida». La celda 6 necesita `scipy`, que Colab trae instalado pero el backend no declara como dependencia.
