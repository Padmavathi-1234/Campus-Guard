#!/usr/bin/env bash
#
# Smoke checks against the running compose stack (Docker plan section 9 item 3).
#
#   bash scripts/smoke.sh [base-url]
#
# Default base URL is http://localhost:8080 (the nginx proxy).

set -uo pipefail

BASE_URL="${1:-${BASE_URL:-http://localhost:8080}}"
fail=0

status_of() {
    curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$1" || echo "000"
}

body_of() {
    curl -s --max-time 10 "$1" || true
}

expect_status() {
    local path="$1" expected="$2" actual
    actual="$(status_of "${BASE_URL}${path}")"
    if [ "${actual}" = "${expected}" ]; then
        printf 'PASS  GET %-24s %s\n' "${path}" "${actual}"
    else
        printf 'FAIL  GET %-24s expected %s, got %s\n' "${path}" "${expected}" "${actual}" >&2
        fail=1
    fi
}

echo "== smoke checks against ${BASE_URL} =="

expect_status "/" 200
expect_status "/api/health" 200
expect_status "/api/alerts/active" 401

health="$(body_of "${BASE_URL}/api/health")"
case "${health}" in
    *'"status":"ok"'*)
        echo "PASS  /api/health body reports status ok"
        ;;
    *)
        echo "FAIL  /api/health body is ${health:-<empty>}" >&2
        fail=1
        ;;
esac

if [ "${fail}" -ne 0 ]; then
    echo "RESULT: FAILED" >&2
    exit 1
fi
echo "RESULT: PASSED"
exit 0
