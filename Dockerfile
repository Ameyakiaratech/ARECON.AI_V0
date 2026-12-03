# API and worker image. Same image, different command (see docker-compose.yml).
FROM python:3.12-slim

# WeasyPrint needs Pango/Cairo; Tesseract is only needed when OCR_ENABLED=true.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libcairo2 libffi8 \
        tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock* ./
RUN uv sync --no-dev --frozen --no-install-project || uv sync --no-dev --no-install-project

COPY app ./app
COPY scripts ./scripts

RUN useradd --create-home appuser && mkdir -p /app/storage && chown -R appuser /app
USER appuser

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
