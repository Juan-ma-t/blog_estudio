# Imagen slim de Python 3.12 optimizada para producción (FastAPI + Alembic + Pillow)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

WORKDIR /app

# Dependencias del sistema mínimas para Pillow (JPEG/PNG/WebP) y healthcheck
RUN apt-get update \
    && apt-get install -y --no-install-recommends libjpeg62-turbo libwebp7 zlib1g \
    && rm -rf /var/lib/apt/lists/*

# Instala dependencias de Python primero para aprovechar la caché de capas de Docker
COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# Copia el código del backend y las migraciones de Alembic
COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app

# Usuario sin privilegios de root para mayor seguridad en producción
RUN addgroup --system appgroup \
    && adduser --system --ingroup appgroup appuser \
    && mkdir -p /app/uploads \
    && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/api/health', timeout=3)"

# Aplica migraciones pendientes (incluido RLS 0006) y arranca Uvicorn detrás de proxy HTTPS
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
