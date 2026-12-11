#!/usr/bin/env bash
#
# Verify the built stack runs with zero outbound network access (AC-DOCKER-3).
# Builds images first, then attaches Compose services to an `internal: true` network
# and runs scripts/smoke.sh against http://localhost:8080.
#
#   bash scripts/offline_check.sh
#
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE_CMD="${COMPOSE:-docker compose}"
OVERRIDE_FILE="$(mktemp -t campusguard-offline.XXXXXX.yml)"

cleanup() {
    ${COMPOSE_CMD} -f docker-compose.yml -f "${OVERRIDE_FILE}" down >/dev/null 2>&1 || true
    rm -f "${OVERRIDE_FILE}"
}
trap cleanup EXIT INT TERM

cat > "${OVERRIDE_FILE}" <<'EOF'
networks:
  default:
    internal: true
EOF

echo "== Building images while online/cached =="
${COMPOSE_CMD} build

echo "== Starting stack on internal-only network (no outbound internet) =="
${COMPOSE_CMD} down >/dev/null 2>&1 || true
${COMPOSE_CMD} -f docker-compose.yml -f "${OVERRIDE_FILE}" up -d

echo "== Waiting for healthy frontend proxy =="
for _ in $(seq 1 30); do
    if curl -fsS http://localhost:8080/api/health >/dev/null 2>&1; then
        break
    fi
    sleep 2
done

bash scripts/smoke.sh http://localhost:8080
echo "PASS  offline internal-network smoke check succeeded"
