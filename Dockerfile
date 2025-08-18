# ---------- Builder: build wheels ----------
# If Docker Hub is blocked, you can switch to:
# FROM mirror.gcr.io/library/python:3.11-slim AS builder
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update -y && apt-get install -y --no-install-recommends \
    build-essential \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /wheels
COPY requirements.txt .
RUN pip install --upgrade pip \
 && pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt \
 && pip wheel --no-cache-dir --wheel-dir /wheels gunicorn

# ---------- Runtime ----------
# If Docker Hub is blocked, you can switch to:
# FROM mirror.gcr.io/library/python:3.11-slim
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_APP=run.py \
    GUNICORN_CMD_ARGS="--bind 0.0.0.0:8000 --workers 4 --threads 2 --timeout 120 --access-logfile - --error-logfile -"

# minimal OS deps
RUN apt-get update -y && apt-get install -y --no-install-recommends \
    ca-certificates curl \
 && rm -rf /var/lib/apt/lists/*

# non-root
RUN adduser --disabled-password --gecos '' appuser
WORKDIR /app

# install wheels (NOTE: only .whl files)
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/*.whl

# app code
COPY . .

# entrypoint
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh && chown -R appuser:appuser /app

USER appuser
EXPOSE 8000

# optional healthcheck (add /health in your Flask app)
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/health || exit 1

CMD ["/entrypoint.sh"]
