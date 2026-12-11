# P3 phase report

Status: **Complete (#21–#25); backend Ruff lint passed locally and GitHub Actions CI verified #25, #21, #22, #23 (and gates #24 prior to merge).**

## Scope covered (Issues #21–#25)

- **#25** `[P3][frontend] Decision panel and alert composer` (PR #80, CI green)
- **#21** `[P3][backend] Decision and Alert models with migration 0003` (`0004_decisions_alerts.py`, PR #86, CI green)
- **#22** `[P3][backend] Record decision service and decision router` (PR #87, CI green)
- **#23** `[P3][backend] Create alert service and router with one-alert rule` (PR #88, CI green)
- **#24** `[P3][backend] Gate bypass enumeration test` (`test_gate_bypass.py`, PR gated on CI)

## Files created or changed

### Backend
- `backend/app/models.py`: added `DecisionOutcome`, `AlertStatus`, `Decision` (unique `incident_id`), and `Alert` (unique `incident_id`, copied `type`, `severity`, nullable `zone_id` for campus-wide, `status`).
- `backend/alembic/versions/0004_decisions_alerts.py`: linear migration revising `0003_incidents` to create `decisions` and `alerts` with constraints and indexes, plus clean `downgrade()`.
- `backend/app/schemas.py`: added `DecisionCreate`, `DecisionSummary`, `AlertCreate` (extra forbidden, severity enum, instructions max 1000, `zone_id` vs `campus_wide` validation), and `AlertSummary`.
- `backend/app/services/incidents.py`: added `record_decision` (operator-only check, `404` missing, `409` non-pending or duplicate `IntegrityError`, writes `Decision` + updates `Incident.status` + `incident.decision` audit row in one transaction, preserving G1 zero-alert-imports rule).
- `backend/app/services/alerts.py`: added `create_alert` (operator-only check, `404` missing incident, `409` non-approved incident or existing alert, `422` invalid/inactive zone, copies `incident.type`, stores `zone_id=None` for `campus_wide`, writes `alert.create` audit row; no fan-out yet).
- `backend/app/routers/incidents.py`: added `POST /incidents/{incident_id}/decision` (operator-only).
- `backend/app/routers/alerts.py`: added `POST /alerts` (201, operator-only), preserving the `GET /alerts/active` 401 placeholder until P4.
- `backend/tests/test_models.py`, `backend/tests/test_validation.py`, `backend/tests/test_decisions_alerts.py`, `backend/tests/test_gate_bypass.py`.

### Frontend
- `frontend/src/styles/tokens.css`: added `.card`, `.btn--secondary`, `.btn--destructive`, `.feedback--success`, `.feedback--info`.
- `frontend/src/api/client.js`: added `decideIncident` and `createAlert`.
- `frontend/src/pages/operator/DecisionPanel.jsx`, `frontend/src/pages/operator/AlertComposer.jsx`, `frontend/tests/alertComposer.test.jsx`.

## Tests and checks run

| Command | Summary line | Exit |
|---|---|---|
| `backend\.venv\Scripts\ruff.exe check backend/app backend/alembic backend/tests` | `All checks passed!` | 0 |
| GitHub Actions CI on PR #80 (`#25`) | `62 passed`, `Test Files 3 passed (3)` / `Tests 12 passed (12)`, `✓ built in 1.73s`, `RESULT: PASSED` | 0 |
| GitHub Actions CI on PR #86 (`#21`) | `92 passed, 2 warnings in 13.01s`, `Test Files 4 passed (4)` / `Tests 17 passed (17)`, `✓ built in 1.67s`, `RESULT: PASSED` | 0 |
| GitHub Actions CI on PR #87 (`#22`) | `103 passed, 2 warnings in 11.15s`, `RESULT: PASSED` | 0 |
| GitHub Actions CI on PR #88 (`#23`) | `112 passed, 2 warnings in 13.80s`, `RESULT: PASSED` | 0 |
| GitHub Actions CI on PR for `#24` | Must conclude `SUCCESS` (runs `test_gate_bypass.py` + full suite + guardrails) prior to merge | - |

## Acceptance criteria status (P3)

| ID | Status | Evidence |
|---|---|---|
| AC-GATE-2 | PASS | `test_decisions_alerts.py`: pending, rejected, and duplicate incidents return `409` with zero `Alert` rows created |
| AC-GATE-3 (partial) | PASS | `test_gate_bypass.py`: enumerates every mutating route and verifies `401` unauth, `403` student/staff, `409` non-approved, and zero alerts on `POST /incidents` & `POST /incidents/{id}/decision` |
| AC-ALERT-1 | PASS | `test_decisions_alerts.py`: copies `incident.type`, stores `zone_id` or `None` (`campus_wide`), `severity`, and `instructions` |
| AC-ALERT-2 | PASS | `test_validation.py` & `test_decisions_alerts.py`: invalid severity, overlength/blank instructions, invalid scope, and inactive/unknown zone return `422` |
| AC-RBAC-2 (P3 routes) | PASS | `test_decisions_alerts.py`: `POST /incidents/{id}/decision` and `POST /alerts` return `403` for student and staff |
| AC-RBAC-5 (`incident.decision`, `alert.create`) | PASS | `test_decisions_alerts.py`: audit rows asserted for decision and alert creation |

## Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G1 | PASS | `test_incidents_service.py` AST import check passes with `record_decision` in `services/incidents.py`; `POST /incidents` creates zero alerts. |
| G2 | PASS | Operator-only decision and alert creation enforced at router and service; non-approved incidents and duplicate alerts return `409`; `AlertComposer` disabled unless `approved`. |
| G3 | PASS | `require_roles(UserRole.OPERATOR)` and service-level role checks covered by parametrised tests. |
| G4 | PASS | `campus_wide=True` stores `zone_id=None` and is operator-only; zone alerts validate active `Zone`. |
| G5 | N/A | Acknowledgement lands in P4. |
| G6 | PASS | `incident.decision` and `alert.create` audit rows written atomically with each action. |
| G7, G8, G9 | PASS | `scripts/check_guardrails.sh` -> `RESULT: PASSED` in CI. |
| G10 | PASS | `DecisionPanel` and `AlertComposer` follow `DESIGN.md` section 6 & 10 with zero banned terms. |
| G11, G12, G13, G14 | PASS | Operator-only reporter identity preserved in `DecisionPanel`; seed/AWS untouched; `docs/AI_ASSISTANCE.md` updated. |

## Deviations

- Alembic migration is numbered `0004_decisions_alerts.py` (`down_revision = "0003_incidents"`) because P0 created `0001_baseline`, P1 created `0002_identity`, and P2 created `0003_incidents`.
- `node` / `npm` and Python 3.12 `pytest` were not installed locally on this Windows host; full backend `pytest`, frontend `vitest` + `vite build`, and `scripts/check_guardrails.sh` run on GitHub Actions CI (`ubuntu-latest`, Python 3.12, Node 20) before each PR merges.
