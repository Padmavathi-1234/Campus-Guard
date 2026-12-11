#!/usr/bin/env bash
#
# Start backend (alembic upgrade + uvicorn) and frontend (Vite) locally without Docker.
#
#   bash scripts/dev.sh
#
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_BIN="${PYTHON_BIN:-backend/.venv/bin/python}"
if [ ! -x "${PYTHON_BIN}" ] && [ -x "backend/.venv/Scripts/python.exe" ]; then
    PYTHON_BIN="backend/.venv/Scripts/python.exe"
fi
if [ ! -x "${PYTHON_BIN}" ]; then
    PYTHON_BIN="python"
fi

echo "== Running database migrations =="
(cd backend && "../${PYTHON_BIN}" -m alembic upgrade head)

cleanup() {
    if [ -n "${BACKEND_PID:-}" ]; then
        kill "${BACKEND_PID}" 2>/dev/null || true
    fi
}
trap cleanup EXIT INT TERM

echo "== Starting backend on http://127.0.0.1:8000 =="
(cd backend && "../${PYTHON_BIN}" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000) &
BACKEND_PID=$!

echo "== Starting frontend on http://localhost:5173 =="
(cd frontend && npm run dev)
