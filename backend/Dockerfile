# API image for the optional `app` compose profile. Build context = repo root:
#   docker compose --profile app up -d --build
# Image tags checked on Docker Hub / ghcr.io on 2026-11-06.
FROM ghcr.io/astral-sh/uv:0.13.7 AS uv

FROM python:3.13.18-slim-trixie

COPY --from=uv /uv /uvx /usr/local/bin/
# OCR for attachments (PRD appendix E.2.2): Tesseract 5 + Vietnamese, from the Debian archive
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-vie \
    && rm -rf /var/lib/apt/lists/*
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1

WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --locked --no-dev --no-install-project

COPY backend/app ./app
COPY backend/scripts ./scripts
COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY data /app/data
COPY contract /app/contract

RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
