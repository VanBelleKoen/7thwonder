#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

if [ -d ".venv" ] && [ -f ".venv/bin/activate" ]; then
    # Activate local virtual environment when present.
    # shellcheck disable=SC1091
    source ".venv/bin/activate"
fi

export PYTHONPATH="$PROJECT_ROOT:${PYTHONPATH:-}"

if [ "${SKIP_MIGRATIONS:-0}" != "1" ]; then
    echo "Running database migrations..."
    alembic upgrade head
else
    echo "Skipping database migrations (SKIP_MIGRATIONS set)."
fi

echo "Starting development server..."
exec uvicorn app.main:app --reload --host 0.0.0.0 --port "${PORT:-8000}"
