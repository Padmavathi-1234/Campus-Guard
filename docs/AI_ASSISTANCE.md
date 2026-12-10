# AI assistance record

G14 requires that AI assistance is recorded and disclosed as the organisers require.
This file is the running record. It is updated in every phase, and nothing here is
hidden or softened.

## How the work is done

- An AI coding agent (OpenCode) implements issues in the repository under the
  direction of the human team. The human owner chooses the issue order, reviews every
  pull request and is the only person who approves a merge.
- Every change goes through an issue and a pull request with the repository template.
  The agent never merges with a failing check, never edits CI to make a check pass and
  never bypasses a guardrail.
- `scripts/merge_when_green.sh` refuses to merge unless every check conclusion is
  `SUCCESS`, the PR is mergeable and the `needs-human` label is absent.

## Entry 1 - 2026-12-10 - Project setup and P0

- Scope: repository bootstrap, labels, milestones, 62 issues, CI gate, merge script,
  P0 foundation (layout, app factory, health, frontend shell, containers, compose,
  guardrail and smoke scripts).
- Human decisions in this period: GitHub account and repository owner, the issue
  breakdown, the Node 20 toolchain pin (ADR-013), the merge gate (ADR-014), and the
  unprivileged nginx image (ADR-016).
- AI output: code, tests, docker files, scripts, issue text, phase report and decision
  log entries. Every file is visible in the repository history.
- Verification: CI runs on every PR; the agent records the exact command output in the
  phase report and the PR body. Docker checks were run on the team's Windows host with
  Docker Desktop 29.4.3.
- Not done by AI: no AWS account was used, no deployment was performed, no live SMS or
  email was sent, and no secret was created or committed.

## What the team should know

- The agent cannot see the judges' environment. Docker results were produced on the
  team machine and are reproducible with the documented commands.
- Local deviations (for example Python 3.11 on the Windows host while CI and the image
  use 3.12) are listed in each phase report instead of being silently ignored.
- If a check fails, the failure and the fix are recorded rather than removed.
