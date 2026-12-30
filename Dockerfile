# syntax=docker/dockerfile:1
FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev

FROM python:3.12-slim
RUN useradd --create-home --uid 10001 tapaal
WORKDIR /app
COPY --from=builder --chown=tapaal:tapaal /app /app
COPY --chown=tapaal:tapaal alembic.ini ./
COPY --chown=tapaal:tapaal migrations ./migrations
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER tapaal
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn tapaal.main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
