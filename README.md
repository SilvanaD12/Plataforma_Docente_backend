## Arquitectura del backend

El backend seguirá una arquitectura hexagonal.

- `backend/src/platform5e/domain/` contiene las reglas del proyecto.
- `backend/src/platform5e/application/` contiene los casos de uso y los puertos.
- `backend/src/platform5e/infrastructure/` contiene los adaptadores de API, base de datos y proveedores.
- `backend/src/platform5e/main.py` conecta los servicios con sus adaptadores.

La [constitución](.specify/memory/constitution.md) reúne los acuerdos del equipo.
Las [especificaciones](specs/) describen el alcance de cada cambio.
La [validación computacional reproducible](notebooks/validacion_computacional.ipynb) se puede volver a ejecutar en Google Colab ([instrucciones](notebooks/README.md)).

## Entorno de producción

- **Frontend:** [`https://plataformadocente.tech`](https://plataformadocente.tech) (y `https://www.plataformadocente.tech`)
- **API Backend:** [`https://api.plataformadocente.tech`](https://api.plataformadocente.tech)
  - Comprobación de salud: `GET https://api.plataformadocente.tech/health`
  - Documentación interactiva: `https://api.plataformadocente.tech/docs`

Desde el 11/12/2026, `.tech` es el dominio de referencia. Los dominios `.dev` permanecen activos durante la transición. Véase [QA-12](docs/evidence/despliegue-y-mantenibilidad/QA-12/README.md).
