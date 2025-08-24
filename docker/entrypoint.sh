#!/usr/bin/env bash
set -euo pipefail

echo "[entrypoint] ROLE=${ROLE:-web}"
echo "[entrypoint] DATABASE_URL=${DATABASE_URL:-<unset>}"
echo "[entrypoint] CELERY_BROKER_URL=${CELERY_BROKER_URL:-<unset>}"
echo "[entrypoint] CELERY_RESULT_BACKEND=${CELERY_RESULT_BACKEND:-<unset>}"

# ---------- Wait for Postgres ----------
/usr/local/bin/python - <<'PY'
import os, time, sys, socket
import urllib.parse as up

url = os.getenv("DATABASE_URL")
if not url:
    print("[wait-db] DATABASE_URL not set. Skipping wait.", flush=True)
    sys.exit(0)

if url.startswith("postgresql+psycopg2://"):
    url = url.replace("postgresql+psycopg2://", "postgresql://", 1)

try:
    parsed = up.urlparse(url)
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
except Exception:
    print(f"[wait-db] Could not parse DATABASE_URL={url!r}. Skipping.", flush=True)
    sys.exit(0)

attempts = 40
for i in range(1, attempts+1):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"[wait-db] Postgres reachable at {host}:{port} (attempt {i}).", flush=True)
            sys.exit(0)
    except Exception as e:
        print(f"[wait-db] DB not ready (attempt {i}/{attempts}): {e}", flush=True)
        time.sleep(2)

print("[wait-db] Gave up waiting for DB.", flush=True)
sys.exit(1)
PY

# ---------- Wait for Redis / Broker ----------
/usr/local/bin/python - <<'PY'
import os, time, sys, socket
import urllib.parse as up

broker = os.getenv("CELERY_BROKER_URL")
if not broker:
    print("[wait-broker] CELERY_BROKER_URL not set. Skipping wait.", flush=True)
    sys.exit(0)

try:
    p = up.urlparse(broker)
    host = p.hostname or "localhost"
    port = p.port or (6379 if p.scheme.startswith("redis") else 5672)
except Exception:
    print(f"[wait-broker] Could not parse CELERY_BROKER_URL={broker!r}. Skipping.", flush=True)
    sys.exit(0)

attempts = 40
for i in range(1, attempts+1):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"[wait-broker] Broker reachable at {host}:{port} (attempt {i}).", flush=True)
            sys.exit(0)
    except Exception as e:
        print(f"[wait-broker] Broker not ready (attempt {i}/{attempts}): {e}", flush=True)
        time.sleep(2)

print("[wait-broker] Gave up waiting for broker.", flush=True)
sys.exit(1)
PY

echo "[entrypoint] Dependencies reachable. Proceeding..."

# ---------- Apply existing DB migrations only (web) ----------
if [ "${ROLE}" = "web" ]; then
  if command -v flask >/dev/null 2>&1; then
    if [ -d "migrations" ]; then
      echo "[entrypoint] Applying existing migrations (flask db upgrade)..."
      for i in 1 2 3; do
        if flask db upgrade; then
          echo "[entrypoint] Migrations applied."
          break
        fi
        echo "[entrypoint] Upgrade attempt $i failed; retrying in 3s..."
        sleep 3
      done
    else
      echo "[entrypoint] No 'migrations/' directory found. Skipping."
    fi
  else
    echo "[entrypoint] 'flask' CLI not found; skipping migrations."
  fi
fi

# ---------- Compute sensible concurrency ----------
calc_workers() {
  if command -v getconf >/dev/null 2>&1; then
    CORES=$(getconf _NPROCESSORS_ONLN)
  elif command -v nproc >/dev/null 2>&1; then
    CORES=$(nproc)
  else
    CORES=2
  fi
  echo $(( 2 * CORES + 1 ))
}

: "${GUNICORN_BIND:=0.0.0.0:8000}"
: "${GUNICORN_WORKERS:=$(calc_workers)}"
: "${GUNICORN_THREADS:=8}"
: "${GUNICORN_TIMEOUT:=120}"

if [ -z "${CELERY_CONCURRENCY:-}" ]; then
  if command -v getconf >/dev/null 2>&1; then
    CELERY_CONCURRENCY="$(getconf _NPROCESSORS_ONLN)"
  elif command -v nproc >/dev/null 2>&1; then
    CELERY_CONCURRENCY="$(nproc)"
  else
    CELERY_CONCURRENCY="8"
  fi
fi
: "${CELERY_PREFETCH:=2}"
: "${CELERY_LOGLEVEL:=INFO}"

# ---------- Start role ----------
case "${ROLE}" in
  web)
    echo "[entrypoint] Starting Gunicorn (workers=${GUNICORN_WORKERS}, threads=${GUNICORN_THREADS}, timeout=${GUNICORN_TIMEOUT})..."
    exec gunicorn run:app \
      --bind "${GUNICORN_BIND}" \
      --workers "${GUNICORN_WORKERS}" \
      --threads "${GUNICORN_THREADS}" \
      --timeout "${GUNICORN_TIMEOUT}" \
      --keep-alive 75 \
      --access-logfile - \
      --error-logfile -
    ;;

  worker)
    echo "[entrypoint] Starting Celery worker (concurrency=${CELERY_CONCURRENCY}, prefetch=${CELERY_PREFETCH})..."
    exec celery -A run.celery worker \
      -l "${CELERY_LOGLEVEL}" \
      --concurrency="${CELERY_CONCURRENCY}" \
      --prefetch-multiplier="${CELERY_PREFETCH}" \
      --max-tasks-per-child=200 \
      -O fair
    ;;

  beat)
    echo "[entrypoint] Starting Celery beat..."
    exec celery -A run.celery beat -l "${CELERY_LOGLEVEL}"
    ;;

  *)
    echo "[entrypoint] Unknown ROLE=${ROLE}. Use one of: web | worker | beat"
    exit 2
    ;;
esac
