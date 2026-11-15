# ==============================================================================
# Stage 1: Build static Tailwind CSS with Node
# ==============================================================================
FROM node:20-slim AS css-builder
WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY tailwind.config.js ./
COPY static/ ./static/
COPY templates/ ./templates/
COPY apps/ ./apps/

RUN npm run build:css

# ==============================================================================
# Stage 2: Python environment & static collection with uv
# ==============================================================================
FROM python:3.12-slim AS python-builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

ENV UV_PYTHON_PREFERENCE=system \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"

COPY . .
COPY --from=css-builder /app/static/css/output.css ./static/css/output.css

RUN DJANGO_SECRET_KEY=collectstatic-build-key python manage.py collectstatic --noinput

# ==============================================================================
# Stage 3: Non-root production runtime
# ==============================================================================
FROM python:3.12-slim AS runner

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

RUN groupadd -g 10001 appuser && \
    useradd -u 10001 -g appuser -s /bin/sh -m appuser

COPY --from=python-builder --chown=appuser:appuser /app /app

RUN mkdir -p /app/data && chown -R appuser:appuser /app/data && chmod 755 /app/data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://127.0.0.1:8000/healthz/ || exit 1

USER appuser

ENTRYPOINT ["./docker-entrypoint.sh"]
