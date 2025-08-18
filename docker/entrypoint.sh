#!/usr/bin/env bash
set -euo pipefail

echo "[entrypoint] Using DATABASE_URL=${DATABASE_URL:-<unset>}"

/usr/local/bin/python - <<'PY'
import os, time, sys
import psycopg2
from urllib.parse import urlparse

url = os.getenv("DATABASE_URL")
if not url:
    print("[wait-db] DATABASE_URL not set. Skipping wait.", flush=True)
    sys.exit(0)

# quick translate for psycopg2 if sqlalchemy form is used
if url.startswith("postgresql+psycopg2://"):
    url = url.replace("postgresql+psycopg2://", "postgresql://", 1)

attempts = 40
for i in range(1, attempts+1):
    try:
        conn = psycopg2.connect(url)
        conn.close()
        print(f"[wait-db] Connected on attempt {i}.", flush=True)
        sys.exit(0)
    except Exception as e:
        print(f"[wait-db] DB not ready (attempt {i}/{attempts}): {e}", flush=True)
        time.sleep(2)

print("[wait-db] Gave up waiting for DB.", flush=True)
sys.exit(1)
PY

# If the above failed, exit
echo "[entrypoint] DB reachable. Proceeding..."

if command -v flask >/dev/null 2>&1; then
  if [ -d "migrations" ]; then
    echo "[entrypoint] Running migrations (flask db upgrade)..."
    # Retry a few times in case the DB became ready just now
    for i in {1..3}; do
      if flask db upgrade; then
        echo "[entrypoint] Migrations applied."
        break
      fi
      echo "[entrypoint] Migration attempt $i failed; retrying in 3s..."
      sleep 3
    done
  else
    echo "[entrypoint] No 'migrations/' directory found."
    echo "             Create migrations in dev (flask db init && flask db migrate), commit, redeploy."
  fi
else
  echo "[entrypoint] 'flask' CLI not found; skipping migrations."
fi

echo "[entrypoint] Starting Gunicorn..."
exec gunicorn run:app
