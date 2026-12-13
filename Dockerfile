FROM ghcr.io/astral-sh/uv:0.13.15 AS uv
FROM python:3.12-slim-bookworm
COPY --from=uv /uv /usr/local/bin/uv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/srv/.venv/bin:$PATH"
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --no-cache
COPY brain brain
COPY knowledge/seed.json knowledge/seed.json
COPY database database
COPY alembic.ini .
COPY site site
USER 10001:10001
CMD ["sh","-ec","alembic upgrade head && exec uvicorn brain.main:app --host 0.0.0.0 --no-access-log --no-proxy-headers --limit-concurrency 80"]
