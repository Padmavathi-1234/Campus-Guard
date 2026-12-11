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

## Entry 2 - 2026-12-11 - P1 completion (#14, #15) and Revision 2 [DLQ] alignment

- Scope: development-only seed (`backend/app/seed.py`, `backend/tests/test_seed.py`),
  frontend login screen and `sessionStorage` auth context (`LoginPage.jsx`,
  `AuthContext.jsx`, `storage.js`, `tokens.css`, `login.test.jsx`), Revision 2 `[DLQ]`
  P0 config backfill (`.env.example`, `config.py`, `test_config_guard.py`), and
  cross-document alignment (`ADR-019`, `06_ACCEPTANCE_CRITERIA.md`,
  `P4_fanout_ack_response.md`, `P1-report.md`, `16_PROJECT_STATE.md`, `README.md`).
- Human decisions in this period: confirmed `"operator"`-only access for dead-letter
  inspection/redrive (no new `admin` role), confirmed `ADR-019` numbering to avoid
  colliding with `ADR-007` in `context/13_DECISIONS.md`, and directed alignment with the
  Revision 2 DLQ implementation plan.
- Verification: `backend/.venv/Scripts/ruff.exe check backend/app backend/tests` passed
  (`All checks passed!`). GitHub Actions CI passed on PR #77 (`58 passed, 2 warnings in
  7.72s`, `RESULT: PASSED`) and PR #78 (`Test Files 2 passed (2)`, `Tests 7 passed (7)`,
  `✓ built in 1.77s`, `58 passed, 2 warnings in 11.89s`, `RESULT: PASSED`).

## Entry 3 - 2026-12-11 - P2 Incident intake and verification queue (#16–#20)

- Scope: P2 issues #16 through #20 (`Incident` model, `0003_incidents` migration,
  validation schemas, `services/incidents.py`, `routers/incidents.py`, backend tests,
  frontend `ReportForm`, `MyReports`, `Queue`, badges, API helpers, and Vitest suite).
- AI output: models, migration, schemas, service, router, frontend components, and tests.
- Verification: tracked in `docs/phase-reports/P2-report.md` and `context/16_PROJECT_STATE.md`.

## Entry 4 - 2026-12-11 - P3 Verification decisions and alert creation (#21-#25)

- Scope: P3 issues #21 through #25 (`Decision` and `Alert` models, `0004_decisions_alerts`
  migration, `record_decision`, `create_alert`, `POST /incidents/{id}/decision`,
  `POST /alerts`, `DecisionPanel`, `AlertComposer`, `test_decisions_alerts.py`,
  `test_gate_bypass.py`, `alertComposer.test.jsx`, `P3-report.md`).
- AI output: models, migration, schemas, services, routers, frontend components, tests,
  and phase report.
- Verification: `ruff check` passed locally (`All checks passed!`); GitHub Actions CI
  passed on PR #80 (`#25`), PR #86 (`#21`), PR #87 (`#22`), PR #88 (`#23`), and runs
  on PR for `#24` (`test_gate_bypass.py`) before merge.

## Entry 5 - 2026-12-11 - P4 Fan-out, acknowledgement, response and retry/DLQ (#26-#34, P4b)

- Scope: P4a issues #26 through #34 and P4b [DLQ] (`Delivery`, `Acknowledgement`,
  `AlertUpdate`, `DeadLetter`, `0005_deliveries_acks_updates` migration,
  `services/notifications.py`, `ports_stubs.py`, `acks.py`, `responses.py`, `retry.py`,
  `dead_letters.py`, `routers/audit.py`, `routers/dead_letters.py`, `ActiveAlerts`,
  `ActiveAlertsOps`, `ResponseView`, `api/endpoints.js`, backend and Vitest tests,
  `P4-report.md`).
- AI output: models, migration, schemas, services, routers, frontend components,
  guardrail additions, tests, and phase report.
- Verification: `158 passed` and `ruff check` (`All checks passed!`) locally;
  `scripts/check_guardrails.sh` (`RESULT: PASSED`); GitHub Actions CI passed on PRs
  #90–#99 and `main` run `48759329569` (`158 passed`, Vitest `25 passed`, Vite
  `✓ built in 1.47s`, `RESULT: PASSED`).

## Entry 6 - 2026-12-11 - P5 Frontend MVP (on top of p4-complete)

- Scope: P5 frontend shell, role guards, operator audit and dead-letter screens,
  delivery health badge, and Vitest suites (`RequireRole.jsx`, `Layout.jsx`,
  `ErrorBanner.jsx`, `EmptyState.jsx`, `DeliveryHealthBadge.jsx`, `AuditView.jsx`,
  `DeadLetters.jsx`, updated `Queue.jsx`, `ResponseView.jsx`, `StudentHome.jsx`,
  `StaffHome.jsx`, `OperatorHome.jsx`, `App.jsx`, `guards.test.jsx`,
  `deadLetters.test.jsx`, `auditView.test.jsx`, `P5-report.md`).
- AI output: React components, route guards, Vitest tests, and phase report.
- Verification: Python G10 banned-terms scan across `frontend/src` passed (`PASS`);
  Vitest, Vite build, and ESLint remain to be verified in GitHub Actions CI (Node.js
  is not installed locally).

## Entry 7 - 2026-12-11 - P6 Stretch (#48–#51) and login-page student self-registration

- Scope: P6 issues #48 through #51 (`AssistanceRequest`, `SafetyUpdate`, `0006_p6_stretch`
  migration, assistance request/handle endpoints, duplicate incident grouping, operator
  zone filtering, standalone voluntary safety updates, `ZoneFilter`, `SafetyUpdatesPanel`,
  and UI integrations), plus login-page student self-registration (`GET /auth/zones`,
  `POST /auth/register`, `ADR-021`) and operator role management for students and staff.
- Human decisions in this period: approved implementing all four P6 stretch items
  (`OQ-006` closed), requested front-page student self-registration with operator role
  reassignment, tested live locally, and approved merging to `main`.
- Verification: `ruff check .` (`All checks passed!`), `pytest -q` (`186 passed, 1 warning
  in 36.48s`), `vitest run --run` (`Test Files 11 passed (11)`, `Tests 46 passed (46)`),
  `eslint .` (`0 errors, 1 warning`), and `vite build` (`✓ built in 2.00s`).

## Entry 8 - 2026-12-12 - P7 Hardening, developer scripts, and demo verification (#52-#57)

- Scope: Login rate limiter (`backend/app/services/rate_limit.py`, `routers/auth.py`),
  error-code and header hardening (`errors.py`), secret/traceback redaction in
  `sanitize_delivery_error` (`services/notifications.py`), Docker Compose
  `no-new-privileges:true` hardening, developer/verification scripts (`scripts/dev.sh`,
  `reset_db.sh`, `seed_check.sh`, `offline_check.sh`, `fault_inject_check.sh`,
  `demo_api.sh`), `Makefile` targets, `docs/demo-script.md`, `README.md` status
  alignment, `backend/tests/test_p7_hardening.py` (including P6 route RBAC sweep), and
  `P7-report.md`.
- AI output: Backend hardening, tests, scripts, demo script, and phase report.
- Verification: `190 passed` (`pytest`), `ruff check` (`All checks passed!`),
  `scripts/check_guardrails.sh` (`RESULT: PASSED`), `scripts/seed_check.sh --local`
  (`RESULT: PASSED`), `scripts/demo_api.sh` against a freshly migrated/seeded local
  `uvicorn` DB (`RESULT: PASSED`), and G10 `frontend/src` scan (`PASSED`). Docker
  Compose runtime checks (`AC-DOCKER-1..3`, `AC-OPS-3`) remain pending on a Docker
  host.

## Entry 9 - 2026-12-12 - P8 AWS blueprint documentation (#58-#62)

- Scope: Proposed six-layer AWS architecture (`docs/aws/PROPOSED.md`) with DynamoDB
  access-pattern keys, EventBridge per-zone rules, human approval gate, and SQS
  delivery queue + redrive policy + DLQ + CloudWatch alarm; 7 least-privilege IAM policy
  JSON examples with placeholder ARNs and zero wildcard actions (`docs/aws/iam/*.json`);
  MVP-to-AWS mapping (`docs/aws/mapping.md`); sourced cost model (`docs/aws/cost-model.md`
  retrieved `2026-12-12`, India SMS DLT/ILDO caveat, Pricing Calculator step); and
  `P8-report.md`.
- AI output: AWS blueprint docs, IAM policy JSONs, cost model, and phase report.
- Verification: Runtime AWS SDK grep across `backend/app` (`0` matches), `docs/aws`
  `PROPOSED` label & IAM zero-wildcard validation (`11` files checked, `PASSED`), and
  `scripts/check_guardrails.sh` (`RESULT: PASSED`). No AWS account was used and nothing
  was deployed (`G8`, `G13`).

## Entry 10 - 2026-12-12 - P7 closeout confirmation (#55, #57)

- Scope: Recorded human user confirmation for Docker persistence/offline verification
  (`#55`) and reset-database browser demo execution (`#57`) in
  `docs/phase-reports/P7-report.md`, `context/16_PROJECT_STATE.md`, and
  `docs/project/STATE.md`.
- Human decisions in this period: confirmed running the Docker checks (`#55`) and
  browser demo walkthrough (`#57`) and directed closing the remaining open issues.

## What the team should know

- The agent cannot see the judges' environment. Docker results were produced on the
  team machine and are reproducible with the documented commands.
- Local deviations (for example Python 3.11 on the Windows host while CI and the image
  use 3.12) are listed in each phase report instead of being silently ignored.
- If a check fails, the failure and the fix are recorded rather than removed.
