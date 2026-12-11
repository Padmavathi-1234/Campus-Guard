#!/usr/bin/env bash
#
# Verify P4b/P7 delivery fault injection -> retry -> DLQ -> operator redrive -> delivered.
# Runs the P7 hardening test inside the Docker tools container or local Python (`--local`).
#
#   bash scripts/fault_inject_check.sh [--local]
#
set -euo pipefail
cd "$(dirname "$0")/.."

MODE="${1:-docker}"
COMPOSE_CMD="${COMPOSE:-docker compose}"

echo "== Verifying development fault injection, DLQ, restart resume, and redrive =="
if [ "${MODE}" = "--local" ]; then
    PYTHON_BIN="backend/.venv/bin/python"
    [ -x "${PYTHON_BIN}" ] || PYTHON_BIN="backend/.venv/Scripts/python.exe"
    [ -x "${PYTHON_BIN}" ] || PYTHON_BIN="python"
    (cd backend && "../${PYTHON_BIN}" -m pytest -q tests/test_p7_hardening.py tests/test_delivery_faults.py)
else
    ${COMPOSE_CMD} --profile tools run --rm backend-dev pytest -q tests/test_p7_hardening.py tests/test_delivery_faults.py
fi
echo "RESULT: PASSED"
