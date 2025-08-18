#!/usr/bin/env bash
set -e

# Run migrations if flask CLI is available (Flask-Migrate)
if command -v flask >/dev/null 2>&1; then
  echo "[entrypoint] Running migrations (flask db upgrade)..."
  flask db upgrade || echo "[entrypoint] Skipping migrations (not configured)"
fi

echo "[entrypoint] Starting Gunicorn..."
# Your app object must be exposed as `app` in run.py  ->  run:app
exec gunicorn run:app
