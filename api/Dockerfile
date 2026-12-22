FROM python:3.13-slim AS builder

RUN apt-get update \
  && apt-get install -y --no-install-recommends git gcc libc6-dev \
  && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /uvx /bin/

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
COPY examples/pass-culture-package ./examples/pass-culture-package
RUN uv sync --locked --no-dev --no-install-project

FROM python:3.13-slim

RUN useradd --system --create-home app

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app adapters ./adapters
COPY --chown=app:app api ./api
COPY --chown=app:app auth ./auth
COPY --chown=app:app catalog ./catalog
COPY --chown=app:app config ./config
COPY --chown=app:app examples ./examples
COPY --chown=app:app user ./user

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"

CMD ["uvicorn", "api.server:app", "--host", "0.0.0.0", "--port", "8000"]
