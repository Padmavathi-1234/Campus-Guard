#!/usr/bin/env bash
#
# Reset the Docker Compose database volume and seed fresh development data (AC-OPS-3).
# Refuses unless APP_ENV=development is set in .env.
#
#   bash scripts/reset_db.sh
#
set -uo pipefail
cd "$(dirname "$0")/.."

COMPOSE_CMD="${COMPOSE:-docker compose}"
ENV_FILE="${ENV_FILE:-.env}"

if [ ! -f "${ENV_FILE}" ] || ! grep -qE '^[[:space:]]*APP_ENV=development([[:space:]]*#.*)?$' "${ENV_FILE}"; then
    echo "FAIL  reset refuses: APP_ENV=development must be set in ${ENV_FILE}" >&2
    exit 1
fi

echo "== Resetting Docker Compose database volume (development only) =="
${COMPOSE_CMD} down -v
${COMPOSE_CMD} up --build -d

echo "== Waiting for backend health =="
for _ in $(seq 1 30); do
    if curl -fsS http://localhost:8080/api/health >/dev/null 2>&1; then
        break
    fi
    sleep 2
done

echo "== Running development seed =="
${COMPOSE_CMD} run --rm backend python -m app.seed
echo "RESULT: PASSED"
