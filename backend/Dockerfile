# Imagen de la API para las pruebas locales de escalamiento horizontal (QA-18). No es la del despliegue en Render.
# Uso: backend/docker-compose.scale.yml (docs/evidence/estres-y-disponibilidad/escalamiento-docker/README.md).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Primero el paquete, para reutilizar la capa de dependencias mientras no cambie el código.
COPY pyproject.toml ./
COPY src ./src
RUN pip install .

# La API busca database/migrations desde el directorio de trabajo al arrancar.
COPY database/migrations ./database/migrations

RUN useradd --create-home --uid 10001 api
USER api

EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status == 200 else 1)"]

CMD ["uvicorn", "platform5e.main:app", "--host", "0.0.0.0", "--port", "8000"]
