#!/usr/bin/env bash
#
# Merge a pull request only when every CI check has actually concluded SUCCESS.
#
#   bash scripts/merge_when_green.sh <pr-number>
#
# Why this exists: `gh pr checks --watch` can fail with a transient API error, and a
# chained `gh pr merge` then merges whatever state the PR happens to be in. This script
# waits on *conclusions*, not on job status: GitHub can leave a status at IN_PROGRESS
# after the conclusion is already SUCCESS, and an unfinished job reports its conclusion
# as null or as an empty string depending on the job type. Both count as "not decided".
#
# It also refuses to merge when:
#   - the PR carries the `needs-human` label (the agent stopped on purpose);
#   - the PR is not mergeable (conflicts);
#   - there are no checks at all (a PR that never ran CI must not merge).
#
# On success it squashes, deletes the branch, and updates local main.

set -euo pipefail

PR="${1:?usage: merge_when_green.sh <pr-number>}"
MAX_ATTEMPTS="${MAX_ATTEMPTS:-60}"
SLEEP_SECONDS="${SLEEP_SECONDS:-10}"

field() {
  gh pr view "${PR}" --json "$1" --jq "$2"
}

UNDECIDED='[.statusCheckRollup[] | select(.conclusion == null or .conclusion == "")] | length'
BAD='[.statusCheckRollup[] | select(.conclusion == "FAILURE" or .conclusion == "CANCELLED" or .conclusion == "TIMED_OUT" or .conclusion == "ACTION_REQUIRED" or .conclusion == "STARTUP_FAILURE" or .conclusion == "STALE")] | length'

echo "== PR #${PR}: pre-flight =="

labels="$(field labels '[.labels[].name] | join(",")')"
case ",${labels}," in
  *",needs-human,"*)
    echo "FAILED: PR #${PR} is labelled needs-human. Refusing to merge." >&2
    exit 1
    ;;
esac

state="$(field state '.state')"
if [ "${state}" != "OPEN" ]; then
  echo "FAILED: PR #${PR} is ${state}, not OPEN. Nothing to do." >&2
  exit 1
fi

# GitHub computes mergeability asynchronously; poll until it is known.
mergeable="UNKNOWN"
for attempt in $(seq 1 "${MAX_ATTEMPTS}"); do
  mergeable="$(field mergeable '.mergeable')"
  if [ "${mergeable}" != "UNKNOWN" ]; then
    break
  fi
  if [ "${attempt}" -eq "${MAX_ATTEMPTS}" ]; then
    echo "FAILED: mergeability stayed UNKNOWN. Refusing to merge #${PR}." >&2
    exit 1
  fi
  sleep "${SLEEP_SECONDS}"
done

if [ "${mergeable}" != "MERGEABLE" ]; then
  echo "FAILED: PR #${PR} is ${mergeable} (conflicts). Refusing to merge." >&2
  exit 1
fi

echo "== waiting for every check on PR #${PR} to conclude =="
concluded=0
for attempt in $(seq 1 "${MAX_ATTEMPTS}"); do
  total="$(field statusCheckRollup '.statusCheckRollup | length')"

  if [ "${total}" -gt 0 ]; then
    failed="$(field statusCheckRollup "${BAD}")"
    if [ "${failed}" -gt 0 ]; then
      echo "FAILED: ${failed} check(s) did not pass. Refusing to merge #${PR}." >&2
      gh pr checks "${PR}" || true
      exit 1
    fi

    pending="$(field statusCheckRollup "${UNDECIDED}")"
    if [ "${pending}" -eq 0 ]; then
      concluded=1
      break
    fi
    echo "   ${pending} of ${total} still undecided..."
  else
    echo "   no checks reported yet..."
  fi

  if [ "${attempt}" -eq "${MAX_ATTEMPTS}" ]; then
    echo "FAILED: checks did not conclude in time. Refusing to merge #${PR}." >&2
    exit 1
  fi

  sleep "${SLEEP_SECONDS}"
done

if [ "${concluded}" -ne 1 ]; then
  echo "FAILED: no concluded checks. Refusing to merge #${PR}." >&2
  exit 1
fi

echo "== confirming every conclusion is SUCCESS =="
total_checks="$(field statusCheckRollup '.statusCheckRollup | length')"
conclusions="$(field statusCheckRollup '[.statusCheckRollup[].conclusion | select(. != null and . != "")] | unique | join(",")')"
echo "   ${total_checks} check(s): ${conclusions:-<none>}"

if [ "${total_checks}" -eq 0 ] || [ "${conclusions}" != "SUCCESS" ]; then
  echo "FAILED: not every check concluded SUCCESS (got '${conclusions}'). Refusing to merge." >&2
  exit 1
fi

echo "== merging =="
gh pr merge "${PR}" --squash --delete-branch
echo "MERGED_OK #${PR}"

git checkout main
git pull --ff-only
echo "MAIN_UPDATED"
