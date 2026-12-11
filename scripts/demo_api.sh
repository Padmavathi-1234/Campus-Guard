#!/usr/bin/env bash
#
# Execute the 15-step core demo flow via HTTP against the running API (context/14_DEMO_SCRIPT.md).
# Requires `curl`, `python3` (or `python`), and seeded development accounts.
#
#   BASE_URL=http://localhost:8080/api SEED_PASSWORD=... bash scripts/demo_api.sh
#
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:8080/api}"
PASSWORD="${SEED_PASSWORD:-}"
if [ -z "${PASSWORD}" ]; then
    echo "Set SEED_PASSWORD to the seeded development account password before running demo_api.sh" >&2
    exit 1
fi

PY_BIN="${PYTHON_BIN:-}"
if [ -z "${PY_BIN}" ]; then
    for candidate in backend/.venv/bin/python backend/.venv/Scripts/python.exe python3 python; do
        if command -v "${candidate}" >/dev/null 2>&1 && "${candidate}" -c "import sys" >/dev/null 2>&1; then
            PY_BIN="${candidate}"
            break
        fi
    done
fi
if [ -z "${PY_BIN}" ]; then
    echo "No working Python interpreter found for JSON parsing." >&2
    exit 1
fi

json_field() {
    local field="$1"
    "${PY_BIN}" -c "import json,sys; d=json.load(sys.stdin); print(d['${field}'])"
}

login() {
    local email="$1"
    curl -fsS -X POST "${BASE_URL}/auth/login" \
        -H "Content-Type: application/json" \
        -d "{\"email\":\"${email}\",\"password\":\"${PASSWORD}\"}" | json_field access_token
}

echo "== Step 1-2: Login accounts =="
STUDENT_TOKEN="$(login "student@campusguard.local")"
STAFF_TOKEN="$(login "staff@campusguard.local")"
OPERATOR_TOKEN="$(login "operator@campusguard.local")"

ZONE_ID="$(curl -fsS "${BASE_URL}/zones" -H "Authorization: Bearer ${STUDENT_TOKEN}" \
    | "${PY_BIN}" -c "import json,sys; z=json.load(sys.stdin); print(next(i['id'] for i in z if i['name']=='Hostel A'))")"

echo "== Step 1: Student submits two pending incidents (G1) =="
REJECT_INC_ID="$(curl -fsS -X POST "${BASE_URL}/incidents" \
    -H "Authorization: Bearer ${STUDENT_TOKEN}" \
    -H "Content-Type: application/json" \
    -d "{\"type\":\"other\",\"zone_id\":${ZONE_ID},\"location_detail\":\"North lawn\",\"description\":\"Unconfirmed noise report.\",\"suggested_severity\":\"low\"}" \
    | json_field id)"

FIRE_INC_ID="$(curl -fsS -X POST "${BASE_URL}/incidents" \
    -H "Authorization: Bearer ${STUDENT_TOKEN}" \
    -H "Content-Type: application/json" \
    -d "{\"type\":\"fire\",\"zone_id\":${ZONE_ID},\"location_detail\":\"Floor 2 stairwell\",\"description\":\"Smoke detected near panel.\",\"suggested_severity\":\"high\"}" \
    | json_field id)"

echo "== Step 4-6: Operator rejects one and approves the fire incident (G2) =="
curl -fsS -X POST "${BASE_URL}/incidents/${REJECT_INC_ID}/decision" \
    -H "Authorization: Bearer ${OPERATOR_TOKEN}" \
    -H "Content-Type: application/json" \
    -d '{"decision":"rejected","note":"Unverified false alarm."}' >/dev/null

STATUS_BLOCKED="$(curl -s -o /dev/null -w '%{http_code}' -X POST "${BASE_URL}/alerts" \
    -H "Authorization: Bearer ${OPERATOR_TOKEN}" \
    -H "Content-Type: application/json" \
    -d "{\"incident_id\":${REJECT_INC_ID},\"severity\":\"low\",\"instructions\":\"Blocked\",\"zone_id\":${ZONE_ID},\"campus_wide\":false}")"
echo "Rejected incident alert attempt HTTP ${STATUS_BLOCKED} (expected 409)"
[ "${STATUS_BLOCKED}" = "409" ]

curl -fsS -X POST "${BASE_URL}/incidents/${FIRE_INC_ID}/decision" \
    -H "Authorization: Bearer ${OPERATOR_TOKEN}" \
    -H "Content-Type: application/json" \
    -d '{"decision":"approved","note":"Verified by floor warden."}' >/dev/null

echo "== Step 8: Operator creates alert =="
ALERT_ID="$(curl -fsS -X POST "${BASE_URL}/alerts" \
    -H "Authorization: Bearer ${OPERATOR_TOKEN}" \
    -H "Content-Type: application/json" \
    -d "{\"incident_id\":${FIRE_INC_ID},\"severity\":\"high\",\"instructions\":\"Leave the building by the stairs. Do not use lifts.\",\"zone_id\":${ZONE_ID},\"campus_wide\":false}" \
    | json_field id)"

echo "== Step 9-11: Student and Staff acknowledge idempotently =="
curl -fsS -X POST "${BASE_URL}/alerts/${ALERT_ID}/acknowledge" \
    -H "Authorization: Bearer ${STUDENT_TOKEN}" >/dev/null
curl -fsS -X POST "${BASE_URL}/alerts/${ALERT_ID}/acknowledge" \
    -H "Authorization: Bearer ${STUDENT_TOKEN}" >/dev/null
curl -fsS -X POST "${BASE_URL}/alerts/${ALERT_ID}/acknowledge" \
    -H "Authorization: Bearer ${STAFF_TOKEN}" >/dev/null

echo "== Step 12: Operator posts update, checks responses, resolves alert =="
curl -fsS -X POST "${BASE_URL}/alerts/${ALERT_ID}/updates" \
    -H "Authorization: Bearer ${OPERATOR_TOKEN}" \
    -H "Content-Type: application/json" \
    -d '{"message":"Electrical panel isolated; inspection complete."}' >/dev/null
curl -fsS "${BASE_URL}/alerts/${ALERT_ID}/responses" \
    -H "Authorization: Bearer ${OPERATOR_TOKEN}" >/dev/null
curl -fsS -X PATCH "${BASE_URL}/alerts/${ALERT_ID}/status" \
    -H "Authorization: Bearer ${OPERATOR_TOKEN}" \
    -H "Content-Type: application/json" \
    -d '{"status":"resolved"}' >/dev/null

echo "== Step 13: Student acknowledge on resolved alert returns 409 =="
STATUS_RESOLVED="$(curl -s -o /dev/null -w '%{http_code}' -X POST "${BASE_URL}/alerts/${ALERT_ID}/acknowledge" \
    -H "Authorization: Bearer ${STUDENT_TOKEN}")"
echo "Resolved alert ack HTTP ${STATUS_RESOLVED} (expected 409)"
[ "${STATUS_RESOLVED}" = "409" ]

echo "== Step 14-15: Audit check and server-side RBAC 403 check =="
curl -fsS "${BASE_URL}/audit?limit=10" -H "Authorization: Bearer ${OPERATOR_TOKEN}" >/dev/null
STATUS_RBAC="$(curl -s -o /dev/null -w '%{http_code}' "${BASE_URL}/incidents" \
    -H "Authorization: Bearer ${STUDENT_TOKEN}")"
echo "Student hitting operator queue HTTP ${STATUS_RBAC} (expected 403)"
[ "${STATUS_RBAC}" = "403" ]

echo "RESULT: PASSED"
