#!/usr/bin/env bash
#
# Guardrail checks G7, G8 and G9. Exit 0 only when every rule passes.
#
#   bash scripts/check_guardrails.sh
#
# This is a real check, not a placeholder: it fails the build when a forbidden
# provider or AWS SDK appears in runtime code, when a .env file is tracked, or when
# an AWS access key pattern is committed.

set -uo pipefail
cd "$(dirname "$0")/.."

fail=0

pass() { printf 'PASS  %s\n' "$1"; }
fail_rule() { printf 'FAIL  %s\n' "$1" >&2; fail=1; }

echo "== CAMPUSGUARD guardrail checks =="

# --- G8: no AWS SDK imported or called by the runtime -------------------------
if grep -rnE '^[[:space:]]*(from|import)[[:space:]]+(boto3|botocore|aioboto3)([.[:space:]]|$)' \
    backend/app --include='*.py' >/dev/null 2>&1; then
    fail_rule "G8: AWS SDK import found in backend/app"
    grep -rnE '^[[:space:]]*(from|import)[[:space:]]+(boto3|botocore|aioboto3)' backend/app --include='*.py' >&2 || true
else
    pass "G8: no boto3/botocore/AWS SDK import in backend/app"
fi

if grep -rnE '\b(boto3|botocore|aioboto3)\.[A-Za-z_]' backend/app --include='*.py' >/dev/null 2>&1; then
    fail_rule "G8: AWS SDK call found in backend/app"
else
    pass "G8: no AWS SDK call in backend/app"
fi

if grep -inE '^(boto3|botocore|aioboto3)([=<>!~ ]|$)' backend/requirements.txt backend/requirements-dev.txt >/dev/null 2>&1; then
    fail_rule "G8: AWS SDK pinned in a requirements file"
else
    pass "G8: no AWS SDK pinned in requirements"
fi

# --- G7: only the in-app channel; no provider SDK ----------------------------
PROVIDERS='twilio|sendgrid|firebase_admin|pywebpush|onesignal'
if grep -rnE "^[[:space:]]*(from|import)[[:space:]]+(${PROVIDERS})([.[:space:]]|$)" \
    backend/app --include='*.py' >/dev/null 2>&1; then
    fail_rule "G7: provider SDK import found in backend/app"
    grep -rnE "^[[:space:]]*(from|import)[[:space:]]+(${PROVIDERS})" backend/app --include='*.py' >&2 || true
else
    pass "G7: no twilio/sendgrid/firebase/pywebpush import in backend/app"
fi

if grep -inE "^(${PROVIDERS})([=<>!~ ]|$)" backend/requirements.txt backend/requirements-dev.txt >/dev/null 2>&1; then
    fail_rule "G7: provider SDK pinned in a requirements file"
else
    pass "G7: no provider SDK pinned in requirements"
fi

# --- G9: no committed secrets ------------------------------------------------
if git ls-files | grep -qE '(^|/)\.env$'; then
    fail_rule "G9: a .env file is tracked by git"
else
    pass "G9: no .env file is tracked"
fi

if git grep -nE 'AKIA[0-9A-Z]{16}' -- . >/dev/null 2>&1; then
    fail_rule "G9: AWS access key pattern found in a tracked file"
    git grep -nE 'AKIA[0-9A-Z]{16}' -- . >&2 || true
else
    pass "G9: no AWS access key pattern in tracked files"
fi

# --- G2 / P4b-T05: retry and dead_letters must never import incident or decision code ---
GATE_PATTERN='^[[:space:]]*(from|import)[[:space:]]+(app\.services\.(incidents|alerts)|.*Decision|.*Incident)'
if grep -rnE "${GATE_PATTERN}" backend/app/services/retry.py backend/app/services/dead_letters.py >/dev/null 2>&1; then
    fail_rule "G2/P4b-T05: retry.py or dead_letters.py imports incident/decision creation code"
    grep -rnE "${GATE_PATTERN}" backend/app/services/retry.py backend/app/services/dead_letters.py >&2 || true
else
    pass "G2/P4b-T05: retry.py and dead_letters.py never import incident/decision code"
fi

echo "== guardrail checks complete =="
if [ "${fail}" -ne 0 ]; then
    echo "RESULT: FAILED" >&2
    exit 1
fi
echo "RESULT: PASSED"
exit 0
