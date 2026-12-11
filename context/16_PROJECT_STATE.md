# 16. Project state (live status, updated by the agent every session)

## Current phase
P3 complete (issues #21–#25). Ready to start P4 (Fan-out, acknowledgement, response and delivery retry/DLQ, issues #26–#34 + P4b).

## Current work
Completed P3 #25 (`PR #80`, `DecisionPanel` + `AlertComposer` + `alertComposer.test.jsx`), #21 (`PR #86`, `Decision` + `Alert` models & `0004_decisions_alerts`), #22 (`PR #87`, `record_decision` & `POST /incidents/{id}/decision`), #23 (`PR #88`, `create_alert` & `POST /alerts`), and #24 (`test_gate_bypass.py` + `P3-report.md`).

## Last session summary
2026-12-11: Pulled merged P2 (#16–#20) from `main`, implemented and verified P3 backend (#21–#24) sequentially via separate PRs (#86–#88 green in CI with `112 passed`; #24 PR gated on CI), and closed out P3 documentation (`P3-report.md`, `16_PROJECT_STATE.md`, `docs/AI_ASSISTANCE.md`).

## Phase status

| Phase | Status | Exit gate | Phase report |
|---|---|---|---|
| P0 Foundation and Docker skeleton | Complete (plus DLQ config backfill) | MET | docs/phase-reports/P0-report.md |
| P1 Identity and RBAC | Complete (#9–#15 closed) | MET | docs/phase-reports/P1-report.md |
| P2 Incident intake and verification queue | Complete (#16–#20) | MET | docs/phase-reports/P2-report.md |
| P3 Decisions and alert creation | Complete (#21–#25) | MET | docs/phase-reports/P3-report.md |
| P4 Fan-out, acknowledgement, response and retry/DLQ | Not started | NOT MET | docs/phase-reports/P4-report.md |
| P5 Frontend MVP | Not started | NOT MET | docs/phase-reports/P5-report.md |
| P6 Stretch | Blocked on OQ-006 | NOT MET | docs/phase-reports/P6-report.md |
| P7 Hardening, Docker final, demo | Not started | NOT MET | docs/phase-reports/P7-report.md |
| P8 AWS blueprint (documentation) | Not started | NOT MET | docs/phase-reports/P8-report.md |
| P9 Final alignment and submission readiness | Not started | NOT MET | docs/phase-reports/P9-report.md |

## Acceptance criteria status
- `AC-GR-1`: PASS (`scripts/check_guardrails.sh` -> `RESULT: PASSED` locally and in CI).
- `AC-DOCKER-1`: PASS at P0 (#6, #8); container re-verification scheduled in P7.
- `AC-RBAC-1`, `AC-RBAC-3`, `AC-RBAC-5` (login, `incident.submit`, `incident.decision`, `alert.create`): PASS (`112 passed` in CI on PR #88).
- `AC-RBAC-2` (P1/P2/P3 routes): PASS (`test_rbac_matrix.py`, `test_incidents.py`, `test_decisions_alerts.py`).
- `AC-RBAC-4` (partial `scope_zone`): PASS (`test_rbac_matrix.py`, `test_incidents.py`); full alert scope lands in P4.
- `AC-GATE-1`: PASS (`test_incidents.py`, AST import-rule tests).
- `AC-GATE-2`: PASS (`test_decisions_alerts.py` in CI on PR #88).
- `AC-GATE-3` (partial P3 routes): PASS (`test_gate_bypass.py`; extends in P4/P7).
- `AC-ALERT-1`, `AC-ALERT-2`: PASS (`test_decisions_alerts.py`, `test_validation.py` in CI on PR #88).
- `AC-UI-2` (partial `AlertComposer` gate): PASS (`alertComposer.test.jsx` in CI on PR #80).
- `AC-DOCKER-4` (partial `test_seed.py`): PASS (`test_seed.py`); Docker smoke check scheduled in P7.
- All other criteria (`AC-CORE-*`, `AC-FAN-*`, `AC-ACK-*`, `AC-OPS-*`, `AC-UI-1`, `AC-UI-3`, `AC-UI-4`, `AC-STR-*`, `AC-DLQ-*`, `AC-AWS-*`, `AC-PRES-*`): PENDING.

## Guardrail status
Last `make guardrails` result: `RESULT: PASSED` (local + CI on PRs #81–#84).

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
