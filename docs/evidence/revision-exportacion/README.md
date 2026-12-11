# Pruebas funcionales de Revisión y Exportación (REV-01)

Ejecución del 9 de diciembre de 2026 de las pruebas del módulo de Revisión y Exportación, con su mapeo a casos
funcionales CP-REV. La tabla de casos está en [`casos-CP-REV.md`](casos-CP-REV.md).

- **Backend:** commit `ccc8c53` (`main`). Los cambios sin commit de la rama en ese momento no tocaban Revisión ni
  Exportación.
- **Frontend:** commit `dc30a66` (`main`). Sus salidas están en el repositorio del frontend, en
  `docs/evidence/revision-exportacion/`.
- **Entorno:** equipo local, `LLM_PROVIDER=rules`, sin claves de IA, SQLite temporal. Nada se ejecutó contra producción.

## Resultados

| Suite | Resultado | Salida |
|---|---|---|
| Unitarias del módulo (24 archivos, lista en [`backend-unit-archivos.txt`](backend-unit-archivos.txt)) | 346 aprobadas, 0 fallidas (9,18 s) | [`backend-unit-20261209-ccc8c53.txt`](backend-unit-20261209-ccc8c53.txt), [`.xml`](backend-unit-20261209-ccc8c53.xml) |
| E2E de API del módulo (6 archivos) | 17 aprobadas, 0 fallidas (101,97 s) | [`backend-e2e-20261209-ccc8c53.txt`](backend-e2e-20261209-ccc8c53.txt), [`.xml`](backend-e2e-20261209-ccc8c53.xml) |
| Frontend, Vitest | 432 aprobadas, 0 fallidas | frontend |
| Frontend, Playwright con API simulada | 21 aprobadas, 0 fallidas | frontend |
| Frontend, Playwright con backend real local | 0 de 2 (las 2 fallan; no se corrigieron) | frontend, y diagnóstico en [`casos-CP-REV.md`](casos-CP-REV.md#fallos-de-playwright-con-backend-real-no-se-corrigieron) |

Las e2e de API levantan Uvicorn con una base SQLite temporal y `LLM_PROVIDER=rules` (`tests/e2e/conftest.py`). Los
archivos `.xml` son JUnit y llevan el nombre del equipo en el atributo `hostname`.

## Capturas

Capturas manuales de la interfaz en [`capturas/`](capturas/), tomadas en la pila local (nunca en producción). Se
guardaron de nuevo sin metadatos el 10/12/2026; las dimensiones y los píxeles no cambiaron.

| Captura | Caso | Qué muestra |
|---|---|---|
| [`c-rev-01-secciones.png`](capturas/c-rev-01-secciones.png) | CP-REV-20 (REV-P5) | Resumen por estado y las tres secciones. No muestra «Fuentes citadas» abierto. |
| [`c-rev-02-insuficiente.png`](capturas/c-rev-02-insuficiente.png) | CP-REV-03 (REV-C3) | Respaldo insuficiente con su motivo. |
| [`c-rev-03-conflicto.png`](capturas/c-rev-03-conflicto.png) | CP-REV-14 (REV-C14) | Conflicto de versión: pestaña A y pestaña B en una sola imagen. |
| [`c-rev-04-exportacion-moodle.png`](capturas/c-rev-04-exportacion-moodle.png) | CP-REV-07 (parte positiva), CP-REV-22 (HU-043) | Exportación a Moodle XML de una unidad con recursos aprobados. |
| [`c-rev-05-historial-descargas.png`](capturas/c-rev-05-historial-descargas.png) | CP-REV-09 (REV-C9) | Historial de descargas con fecha, formato, archivo, curso y unidad, antes de eliminar el curso. |
| [`c-rev-06-eliminar-curso.png`](capturas/c-rev-06-eliminar-curso.png) | CP-REV-09 (REV-C9) | Aviso de que al eliminar el curso se conserva el historial. |

Sin captura; cubiertos por pruebas automáticas (ver cada fila en [`casos-CP-REV.md`](casos-CP-REV.md)): el aviso sin
recursos elegibles (REV-C7, parte negativa), la vista previa SCORM (REV-P2), el aviso de duplicados (REV-P3 y REV-P4)
y el historial después de eliminar el curso (REV-C9).

## Cómo repetirlo

Desde `Plataforma_Docente_backend\backend`, en PowerShell:

```powershell
$env:LLM_PROVIDER = "rules"
$out = "..\docs\evidence\revision-exportacion"
$unit = Get-Content "$out\backend-unit-archivos.txt"
.\.venv\Scripts\python.exe -m pytest -v -p no:cacheprovider $unit --junitxml="$out\backend-unit-AAAAMMDD-COMMIT.xml" *> "$out\backend-unit-AAAAMMDD-COMMIT.txt"

$e2e = "tests/e2e/test_accounts_and_review_api.py", "tests/e2e/test_exports_api.py",
       "tests/e2e/test_exports_preview_api.py", "tests/e2e/test_duplication_api.py",
       "tests/e2e/test_kinesthetic_review_api.py", "tests/e2e/test_review_planned_regeneration_stale_api.py"
.\.venv\Scripts\python.exe -m pytest -v -p no:cacheprovider $e2e --junitxml="$out\backend-e2e-AAAAMMDD-COMMIT.xml" *> "$out\backend-e2e-AAAAMMDD-COMMIT.txt"
```

Los comandos del frontend están en su `docs/evidence/revision-exportacion/README.md`.
