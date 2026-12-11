# 16. Project state (live status, updated by the agent every session)

## Current phase
P8 complete (#58–#62 AWS blueprint documentation, labelled `PROPOSED — NOT DEPLOYED`). Ready for P9 (final alignment & submission readiness), while `#55` and `#57` remain open for live Docker host verification.

## Current work
Completed P8 AWS documentation (`#58`–`#62`): `docs/aws/PROPOSED.md` (six layers, DynamoDB keys, EventBridge per-zone rules, SQS retry/DLQ + CloudWatch alarm), 7 least-privilege IAM policy examples (`docs/aws/iam/*.json`), `docs/aws/mapping.md`, `docs/aws/cost-model.md` (sourced `2026-12-12`), and `P8-report.md`.

## Last session summary
2026-12-12: Completed P8 (`#58`–`#62`), verified zero runtime AWS SDK references (`boto3`/`botocore`/`aws-sdk`), confirmed `PROPOSED` labels and zero wildcard IAM actions across all 11 files in `docs/aws/`, and passed `scripts/check_guardrails.sh`. Kept P7 `#55` and `#57` open for Docker host verification.

## Phase status

| Phase | Status | Exit gate | Phase report |
|---|---|---|---|
| P0 Foundation and Docker skeleton | Complete (plus DLQ config backfill) | MET | docs/phase-reports/P0-report.md |
| P1 Identity and RBAC | Complete (#9–#15 closed) | MET | docs/phase-reports/P1-report.md |
| P2 Incident intake and verification queue | Complete (#16–#20) | MET | docs/phase-reports/P2-report.md |
| P3 Decisions and alert creation | Complete (#21–#25) | MET | docs/phase-reports/P3-report.md |
| P4 Fan-out, acknowledgement, response and retry/DLQ | Complete (#26–#34 + P4b [DLQ]) | MET | docs/phase-reports/P4-report.md |
| P5 Frontend MVP | Complete (#35–#47) | MET | docs/phase-reports/P5-report.md |
| P6 Stretch | Complete (#48–#51, plus `ADR-021`) | MET | docs/phase-reports/P6-report.md |
| P7 Hardening, Docker final, demo | Implemented & verified locally (Docker host checks pending) | PARTIAL (Docker host pending) | docs/phase-reports/P7-report.md |
| P8 AWS blueprint (documentation) | Complete (#58–#62, `PROPOSED — NOT DEPLOYED`) | MET | docs/phase-reports/P8-report.md |
| P9 Final alignment and submission readiness | Not started | NOT MET | docs/phase-reports/P9-report.md |

## Acceptance criteria status
- `AC-GR-1`: PASS (`scripts/check_guardrails.sh` -> `RESULT: PASSED` locally and in CI, including P4b-T05 gate-import check).
- `AC-DOCKER-1`: PASS at P0 (#6, #8); container re-verification scheduled in P7.
- `AC-RBAC-1`, `AC-RBAC-3`, `AC-RBAC-5`: PASS (`190 passed` locally).
- `AC-RBAC-2` (all protected P1–P6 & DLQ routes): PASS (`test_p7_hardening.py`, `test_rbac_matrix.py`, `test_incidents.py`, `test_decisions_alerts.py`, `test_acks.py`, `test_responses.py`, `test_audit.py`, `test_dead_letters.py`, `test_users.py`, `test_safety_updates.py`, `test_stretch_assistance.py`).
- `AC-RBAC-4` (full scope_zone & alert scope): PASS (`test_rbac_matrix.py`, `test_incidents.py`, `test_alerts_flow.py`, `test_acks.py`).
- `AC-GATE-1`, `AC-GATE-2`, `AC-GATE-3`: PASS (`test_incidents.py`, `test_decisions_alerts.py`, `test_gate_bypass.py`).
- `AC-ALERT-1`, `AC-ALERT-2`: PASS (`test_decisions_alerts.py`, `test_validation.py`).
- `AC-CORE-1`: PASS (`test_end_to_end.py`).
- `AC-FAN-1`, `AC-FAN-2`, `AC-FAN-3`: PASS (`test_alerts_flow.py`, `test_ports.py`).
- `AC-ACK-1`, `AC-ACK-2`, `AC-ACK-3`: PASS (`test_alerts_flow.py`, `test_acks.py`, `ackButton.test.jsx`).
- `AC-OPS-1`, `AC-OPS-2`: PASS (`test_responses.py`, `test_alerts_flow.py`, `operatorAlerts.test.jsx`).
- `AC-DLQ-1`, `AC-DLQ-2`, `AC-DLQ-3`, `AC-DLQ-4`: PASS (`test_delivery_retry.py`, `test_dead_letters.py`, `test_delivery_faults.py`, `test_responses.py`).
- `AC-CORE-2`, `AC-UI-1`, `AC-UI-2`, `AC-UI-3`, `AC-UI-4`: PASS (CI run `48830867650` + `#47` browser walkthrough + `scripts/demo_api.sh` on reset DB).
- `AC-STR-1`, `AC-STR-2`, `AC-STR-3`, `AC-STR-4`: PASS (`test_stretch_assistance.py`, `test_stretch_duplicates.py`, `test_stretch_zone_filter.py`, `test_safety_updates.py`, `p6Stretch.test.jsx`).
- `AC-DOCKER-4`: PASS locally (`test_seed.py`, `scripts/seed_check.sh --local`); Docker container re-run pending on Docker host.
- `AC-DOCKER-1..3`, `AC-OPS-3`: Scripted and hardened (`docker-compose.yml`, `scripts/reset_db.sh`, `scripts/offline_check.sh`, `scripts/smoke.sh`); container runtime verification PENDING on Docker host.
- `AC-GR-2`: PASS (`frontend/src` G10 scan + `README.md` and `docs/demo-script.md` review).
- `AC-AWS-1`, `AC-AWS-2`, `AC-AWS-3`, `AC-AWS-4`, `AC-DLQ-5`: PASS (`docs/aws/PROPOSED.md`, `docs/aws/iam/*.json`, `docs/aws/mapping.md`, `docs/aws/cost-model.md`, `P8-report.md`).
- All remaining criteria (`AC-PRES-*`, plus container runtime `AC-DOCKER-1..3`/`AC-OPS-3`): PENDING.

## Guardrail status
Last `make guardrails` result: `RESULT: PASSED` (local P7 run + CI).

## Environment record
- Docker available to agent: No in 2026-12-11 session (ran in team Windows Docker Desktop 29.4.3 during P0).
- Python version: Python 3.13.2 locally (`backend/.venv`); CI (`ubuntu-latest`) and container use Python 3.12.
- Node version: Not installed locally in 2026-12-11 session; CI (`ubuntu-latest`) and container use Node 20.

## AI assistance record
Maintained also in docs/AI_ASSISTANCE.md. Entries are added each session: date, tool, what was generated, how it was reviewed, which tests verified it.
- 2026-12-10: OpenCode — repository bootstrap, P0 foundation, and P1 #9–#13 (`52 passed`, `ruff` passed, Vitest `2 passed`, Docker smoke passed at #8).
- 2026-12-11: Antigravity — P1 #14 (`seed.py`, `test_seed.py`), P1 #15 (frontend `LoginPage`, `AuthContext`, `sessionStorage`, `login.test.jsx`), and Revision 2 `[DLQ]` P0 config backfill & doc alignment (`ADR-019`). Verified via `ruff check` (`All checks passed!`) and GitHub Actions CI (`PR #77`: `58 passed`; `PR #78`: `Test Files 2 passed (2)`, `Tests 7 passed (7)`, `✓ built in 1.77s`, `RESULT: PASSED`).
- 2026-12-11: Antigravity — P2 #16–#20 (`Incident` model, `0003_incidents` migration, schemas, `services/incidents.py`, `routers/incidents.py`, `ReportForm`, `MyReports`, `Queue`, tests, `P2-report.md`). Verified locally (`89 passed`, `ruff` `All checks passed!`, `alembic` upgrade/downgrade, `check_guardrails.sh` `RESULT: PASSED`) and via GitHub Actions CI on PRs #81–#84 (`1 check(s): SUCCESS`).
- 2026-12-11: Antigravity — P3 #21–#25 (`Decision` & `Alert` models, `0004_decisions_alerts` migration, `record_decision`, `create_alert`, `POST /incidents/{id}/decision`, `POST /alerts`, `DecisionPanel`, `AlertComposer`, `test_decisions_alerts.py`, `test_gate_bypass.py`, `alertComposer.test.jsx`, `P3-report.md`). Verified via `ruff check` and GitHub Actions CI on PRs #80, #86, #87, #88 (and #24 PR gated on CI).
- 2026-12-11: Antigravity — P4a (#26–#34) and P4b [DLQ] (`Delivery`, `Acknowledgement`, `AlertUpdate`, `DeadLetter`, `0005_deliveries_acks_updates`, `services/notifications.py`, `ports_stubs.py`, `acks.py`, `responses.py`, `retry.py`, `dead_letters.py`, `routers/audit.py`, `routers/dead_letters.py`, `ActiveAlerts`, `ActiveAlertsOps`, `ResponseView`, backend + Vitest suites, `P4-report.md`). Verified locally (`158 passed`, `ruff check` `All checks passed!`, `check_guardrails.sh` `RESULT: PASSED`) and via GitHub Actions CI on PRs #90–#99 (CI run `48759329569`: `158 passed`, Vitest `6 passed` / `25 passed`, `✓ built in 1.47s`, `RESULT: PASSED`).
- 2026-12-11: Antigravity — P5 Frontend MVP on top of `p4-complete` (`RequireRole`, `Layout`, `ErrorBanner`, `EmptyState`, `DeliveryHealthBadge`, `AuditView`, `DeadLetters`, updated `Queue`, `ResponseView`, role homes, `App.jsx`, `guards.test.jsx`, `deadLetters.test.jsx`, `auditView.test.jsx`, `P5-report.md`). Verified via CI run `48830867650` and `#47` browser walkthrough.
- 2026-12-11: Antigravity — P6 Stretch (#48 Assistance requests, #49 Duplicate grouping, #50 Zone filter for operators, #51 Voluntary safety updates) plus login-page student self-registration (`GET /auth/zones`, `POST /auth/register`, `ADR-021`) and operator role management for students/staff (`RegisterAccount.jsx`). Verified locally: `ruff check` (`All checks passed!`), `pytest` (`186 passed`), `vitest` (`11 passed (11)`, `46 passed (46)`), `eslint` (`0 errors, 1 warning`), `vite build`, and live local stack.
- 2026-12-12: Antigravity — P7 Hardening & demo merged with P6 (`LoginRateLimiter`, `errors.py` `405`/`413`/`429`, `sanitize_delivery_error` redaction, `docker-compose.yml` `no-new-privileges`, `scripts/*.sh`, `docs/demo-script.md`, `test_p7_hardening.py`, `P7-report.md`). Verified locally (`190 passed`, `ruff check`, `check_guardrails.sh`, `seed_check.sh --local`, `demo_api.sh` on reset DB).
- 2026-12-12: Antigravity — P8 AWS blueprint documentation (`docs/aws/PROPOSED.md`, `docs/aws/iam/*.json`, `docs/aws/mapping.md`, `docs/aws/cost-model.md`, `P8-report.md`). Verified runtime grep (`0` AWS SDK hits), IAM zero-wildcard JSON validation, `PROPOSED` labels (`11` files), and `check_guardrails.sh` (`RESULT: PASSED`).

## Open questions for the team
1. Confirm the registered team name (currently CAMPUSGUARD in documents).
2. Confirm team member names (not yet provided; do not invent).
3. Confirm the zone list with the campus, or keep the illustrative list.
4. Confirm the stretch order (ADR-006).
5. Confirm how AI assistance must be disclosed for this hackathon.

## Pending items for the team (cannot be done by the agent)
- Run the Docker verification on a Docker host at P7 if not available in the agent session.
- Re-verify AWS prices with the AWS Pricing Calculator before submission.
- Declare AI assistance as the organisers require.
