#!/usr/bin/env bash
#
# Verify production-mode guards and development seed behavior (AC-DOCKER-4, G12).
# Uses `docker compose run` by default, or local Python with `--local`.
#
#   bash scripts/seed_check.sh [--local]
#
set -uo pipefail
cd "$(dirname "$0")/.."

MODE="${1:-docker}"
COMPOSE_CMD="${COMPOSE:-docker compose}"
fail=0

run_py() {
    if [ "${MODE}" = "--local" ]; then
        local py="backend/.venv/bin/python"
        [ -x "${py}" ] || py="backend/.venv/Scripts/python.exe"
        [ -x "${py}" ] || py="python"
        (cd backend && "../${py}" "$@")
    else
        ${COMPOSE_CMD} run --rm --no-deps backend python "$@"
    fi
}

echo "== Checking production guards (AC-DOCKER-4, G12) =="

# 1. Production mode must refuse python -m app.seed
if APP_ENV=production JWT_SECRET="prod-check-secret" run_py -m app.seed >/dev/null 2>&1; then
    echo "FAIL  APP_ENV=production allowed python -m app.seed" >&2
    fail=1
else
    echo "PASS  APP_ENV=production refused python -m app.seed"
fi

# 2. Production mode must refuse startup without JWT_SECRET
if APP_ENV=production JWT_SECRET="" run_py -c "from app.config import Settings; Settings(_env_file=None)" >/dev/null 2>&1; then
    echo "FAIL  APP_ENV=production started without JWT_SECRET" >&2
    fail=1
else
    echo "PASS  APP_ENV=production refused startup without JWT_SECRET"
fi

# 3. Non-development mode must refuse FAULT_INJECTION_ENABLED=true
if APP_ENV=production JWT_SECRET="prod-check-secret" FAULT_INJECTION_ENABLED=true \
    run_py -c "from app.config import Settings; Settings(_env_file=None)" >/dev/null 2>&1; then
    echo "FAIL  APP_ENV=production allowed FAULT_INJECTION_ENABLED=true" >&2
    fail=1
else
    echo "PASS  APP_ENV=production refused FAULT_INJECTION_ENABLED=true"
fi

if [ "${fail}" -ne 0 ]; then
    echo "RESULT: FAILED" >&2
    exit 1
fi
echo "RESULT: PASSED"
exit 0
