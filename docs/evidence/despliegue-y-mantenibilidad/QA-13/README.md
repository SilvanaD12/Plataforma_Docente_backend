# QA-13 Limpieza de ramas

## Resultado

Se eliminaron las ramas remotas antiguas integradas. Se revisaron aparte las ramas de HU-038 del frontend, cuyo chat y prueba E2E llegaron a main con los PR #18 y #20, y el revert del backend del PR #39, cerrado sin fusionar.

Al finalizar, el frontend conservó main. El backend conservó main y docs/qa-19-iso25023-scope, asociada al PR #59 abierto al tomar la evidencia. origin/HEAD es una referencia simbólica a main.

Se activó Automatically delete head branches en ambos repositorios.

## Entorno y comprobación

PowerShell en Windows, copias locales D:\Plataforma_Docente_frontend y D:\Plataforma_Docente_backend. Capturas recibidas el 17 de noviembre de 2026, hora de Perú.

En ambos repositorios se ejecutó:

```powershell
git fetch origin --prune
git --no-pager branch -r --merged origin/main
git --no-pager branch -r --no-merged origin/main
```

Tras borrar las ramas verificadas se ejecutó:

```powershell
git fetch origin --prune
git --no-pager branch -r
```

Las tres ramas que requirieron comprobación aparte se eliminaron con:

```powershell
# Desde el frontend
git push origin --delete feat/hu-038-generation-chat test/hu-038-t072

# Desde el backend
git push origin --delete revert-37-feat/hu-038-interpret-generation-request
```

## Evidencias

- frontend-ramas-finales.png
- backend-ramas-finales.png
- frontend-borrado-automatico.png
- backend-borrado-automatico.png

El PR #59 fue integrado en main. En la verificación de cierre del 11/12/2026 se confirmó que la rama `docs/qa-19-iso25023-scope` ya no existe en el repositorio remoto.

## Verificación de cierre — 11/12/2026 (hora de Perú)

Se realizó una nueva comprobación después de fusionar los PR finales, incluido el #108 de QA-12. La evidencia del 17/11 se conserva como registro histórico.

### Backend

La rama `docs/qa12-tech-validation` correspondía al PR #107, cerrado sin fusionar y sustituido por el PR #108, ya integrado en `main`. Antes de eliminarla, se comparó la carpeta de evidencia QA-12 con `origin/main`. La comparación mostró únicamente las diferencias de actualización del README y de la ficha de Neon; las capturas, el script y la salida original se conservaron.

```powershell
git fetch origin --prune
git diff --stat origin/docs/qa12-tech-validation origin/main -- docs/evidence/despliegue-y-mantenibilidad/QA-12/
git push origin --delete docs/qa12-tech-validation
git fetch origin --prune
git branch -r
git branch -r --merged origin/main
```

La eliminación remota se completó correctamente. Ambas listas finales mostraron solo `origin/HEAD -> origin/main` y `origin/main`.

### Frontend

```powershell
git fetch origin --prune
git branch -r
git branch -r --merged origin/main
```

Ambas listas mostraron solo `origin/HEAD -> origin/main` y `origin/main`.

### Resultado y criterio de aceptación

| Repositorio | Ramas remotas distintas de main | Ramas integradas pendientes de eliminar | Automatically delete head branches |
| --- | ---: | ---: | --- |
| Backend | 0 | 0 | Activado |
| Frontend | 0 | 0 | Activado |

Se excluyen la rama principal y la referencia simbólica `origin/HEAD`. La comprobación corresponde al estado registrado el 11/12/2026, antes de crear la rama de documentación de esta evidencia. El criterio de QA-13 se cumple en ambos repositorios.

### Evidencias de cierre

- [Backend: comparación, eliminación y listado final](backend-ramas-20261211.webp).
- [Frontend: listado de ramas remotas e integradas](frontend-ramas-20261211.webp).
- [Backend: borrado automático activado](backend-borrado-automatico-20261211.webp).
- [Frontend: borrado automático activado](frontend-borrado-automatico-20261211.webp).
