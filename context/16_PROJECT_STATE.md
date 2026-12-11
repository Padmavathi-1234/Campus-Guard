# 16. Project state (live status, updated by the agent every session)

## Current phase
P1 complete (issues #9–#15 merged and closed). Ready to begin P2 (Incident intake and verification queue, issues #16–#20).

## Current work
Merged P1 #14 (`PR #77`, CI `58 passed`), merged P1 #15 (`PR #78`, CI `Test Files 2 passed (2)`, `Tests 7 passed (7)`, `✓ built in 1.77s`), and aligned Revision 2 `[DLQ]` P0 config backfill & docs (`.env.example`, `config.py`, `test_config_guard.py`, `ADR-019`, `06_ACCEPTANCE_CRITERIA.md`, `P4_fanout_ack_response.md`). Next: begin P2 (#16).

## Last session summary
2026-12-11: Completed P1 #14 (`seed.py`, `test_seed.py`) and #15 (login screen, `AuthContext`, `sessionStorage`, `login.test.jsx`), merged both into `main` via green GitHub Actions CI (`PR #77`, `PR #78`), closed issues #14 and #15, and backfilled the Revision 2 `[DLQ]` config guard and docs.

## Phase status

| Phase | Status | Exit gate | Phase report |
|---|---|---|---|
| P0 Foundation and Docker skeleton | Complete (plus DLQ config backfill) | MET | docs/phase-reports/P0-report.md |
| P1 Identity and RBAC | Complete (#9–#15 closed) | MET | docs/phase-reports/P1-report.md |
| P2 Incident intake and verification queue | Not started | NOT MET | docs/phase-reports/P2-report.md |
| P3 Decisions and alert creation | Not started | NOT MET | docs/phase-reports/P3-report.md |
| P4 Fan-out, acknowledgement, response and retry/DLQ | Not started | NOT MET | docs/phase-reports/P4-report.md |
| P5 Frontend MVP | Not started | NOT MET | docs/phase-reports/P5-report.md |
| P6 Stretch | Blocked on OQ-006 | NOT MET | docs/phase-reports/P6-report.md |
| P7 Hardening, Docker final, demo | Not started | NOT MET | docs/phase-reports/P7-report.md |
| P8 AWS blueprint (documentation) | Not started | NOT MET | docs/phase-reports/P8-report.md |
| P9 Final alignment and submission readiness | Not started | NOT MET | docs/phase-reports/P9-report.md |

## Acceptance criteria status
- `AC-GR-1`: PASS (`scripts/check_guardrails.sh` -> `RESULT: PASSED` in CI runs `48728979224` and `48731200292`).
- `AC-DOCKER-1`: PASS at P0 (#6, #8); container re-verification scheduled in P7.
- `AC-RBAC-1`, `AC-RBAC-3`, `AC-RBAC-5` (login): PASS (`58 passed` in CI `48728979224` / `48731200292`).
- `AC-RBAC-4` (partial `scope_zone`): PASS (`test_rbac_matrix.py` in #12); full alert scope lands in P4.
- `AC-DOCKER-4` (partial `test_seed.py`): PASS (`test_seed.py` in CI `48728979224`); Docker smoke check scheduled in P7.
- All other criteria (`AC-CORE-*`, `AC-GATE-*`, `AC-ALERT-*`, `AC-FAN-*`, `AC-ACK-*`, `AC-OPS-*`, `AC-UI-*`, `AC-STR-*`, `AC-DLQ-*`, `AC-AWS-*`, `AC-PRES-*`): PENDING.

## Guardrail status
Last `make guardrails` result: `RESULT: PASSED` (CI runs `48728979224` and `48731200292`).

## Environment record
- Docker available to agent: No in 2026-12-11 session (ran in team Windows Docker Desktop 29.4.3 during P0).
- Python version: Python 3.14.7 locally (`ruff==0.8.6` installed in `backend/.venv`); CI (`ubuntu-latest`) and container use Python 3.12 (`3.12.16` in CI).
- Node version: Not installed locally in 2026-12-11 session; CI (`ubuntu-latest`) and container use Node 20.

## AI assistance record
Maintained also in docs/AI_ASSISTANCE.md. Entries are added each session: date, tool, what was generated, how it was reviewed, which tests verified it.
- 2026-12-10: OpenCode — repository bootstrap, P0 foundation, and P1 #9–#13 (`52 passed`, `ruff` passed, Vitest `2 passed`, Docker smoke passed at #8).
- 2026-12-11: Antigravity — P1 #14 (`seed.py`, `test_seed.py`), P1 #15 (frontend `LoginPage`, `AuthContext`, `sessionStorage`, `login.test.jsx`), and Revision 2 `[DLQ]` P0 config backfill & doc alignment (`ADR-019`). Verified via `ruff check` (`All checks passed!`) and GitHub Actions CI (`PR #77`: `58 passed`; `PR #78`: `Test Files 2 passed (2)`, `Tests 7 passed (7)`, `✓ built in 1.77s`, `RESULT: PASSED`).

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
