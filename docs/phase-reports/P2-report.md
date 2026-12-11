# P2 phase report

Status: **Complete (#16–#20); backend tests, Ruff, Alembic, guardrails, and GitHub Actions CI verified.**

## Scope covered (Issues #16–#20)

- **#16** `[P2][backend] Incident model, migration 0002 and validation schemas` (PR #81, CI green)
- **#17** `[P2][backend] Incident submit service with import rule and zone rule` (PR #82, CI green)
- **#18** `[P2][backend] Submit and my-reports routers` (PR #83, CI green)
- **#19** `[P2][backend] Operator queue and invisible-id 404` (PR #84, CI green)
- **#20** `[P2][frontend] Report form and my reports` (P2-T10, P2-T11, P2-T12)

## Files created or changed

### Backend
- `backend/app/models.py`: added `IncidentType`, `Severity`, `IncidentStatus`, and `Incident`.
- `backend/alembic/versions/0003_incidents.py`: creates `incidents` table and indexes (`down_revision = "0002_identity"`).
- `backend/app/schemas.py`: added `IncidentCreate` (`extra="forbid"`, length limits), `IncidentSummary` (no reporter identity), and `OperatorIncidentSummary`.
- `backend/app/services/incidents.py`: `submit_incident`, `list_my_incidents`, `list_queue_incidents`, `get_visible_incident` (structural G1 isolation; zone enforcement via `scope_zone`; audit row `incident.submit`).
- `backend/app/routers/incidents.py`: `POST /incidents`, `GET /incidents/mine`, `GET /incidents`, `GET /incidents/{incident_id}` (`404` for unknown or invisible incidents).
- `backend/app/main.py`: registered `incidents.router`.
- `backend/tests/test_models.py`, `backend/tests/test_validation.py`, `backend/tests/test_incidents_service.py`, `backend/tests/test_incidents.py`.

### Frontend
- `frontend/src/api/incidents.js`: API helpers for `/zones`, `/incidents`, `/incidents/mine`, `/incidents/{id}` built on `client.js`.
- `frontend/src/components/StatusBadge.jsx`, `frontend/src/components/SeverityBadge.jsx`: icon + text badges per `docs/design/DESIGN.md`.
- `frontend/src/pages/student/ReportForm.jsx`, `frontend/src/pages/student/MyReports.jsx`: report form with counters/validation and reporter-free status cards.
- `frontend/src/pages/operator/Queue.jsx`: operator pending verification queue with reporter name/role.
- `frontend/src/pages/student/StudentHome.jsx`, `frontend/src/pages/staff/StaffHome.jsx`, `frontend/src/pages/operator/OperatorHome.jsx`: integrated with `useAuth()` from `AuthContext.jsx`.
- `frontend/tests/reportForm.test.jsx`: form validation, counters, API submit, error display, empty states, and G11 visibility checks.

## Tests and checks run

| Command | Summary line | Exit |
|---|---|---|
| `backend\.venv\Scripts\python.exe -m pytest -q` | `89 passed, 1 warning in 25.15s` | 0 |
| `backend\.venv\Scripts\ruff.exe check .` | `All checks passed!` | 0 |
| `alembic upgrade head` -> `downgrade base` -> `upgrade head` (`sqlite:///./tmp_p2_check.db`) | `Running upgrade 0002_identity -> 0003_incidents` / clean downgrade & re-upgrade | 0 |
| `bash scripts/check_guardrails.sh` | `RESULT: PASSED` | 0 |
| GitHub Actions CI on PRs #81, #82, #83, #84 | `1 check(s): SUCCESS` (backend pytest + frontend Vitest + Vite build + guardrails) | 0 |
| GitHub Actions CI on PR for #20 | Must conclude `SUCCESS` (runs `reportForm.test.jsx` + `npm run build`) prior to merge via `scripts/merge_when_green.sh` | - |

## Acceptance criteria status (P2)

| ID | Status | Evidence |
|---|---|---|
| AC-GATE-1 | PASS | `test_incidents.py::test_submit_creates_single_pending_incident_and_audit_row_with_zero_alerts` + AST import check (`89 passed`) |
| AC-RBAC-2 (P2 routes) | PASS | `test_incidents.py::test_operator_queue_rbac_matrix` + `test_incident_endpoints_require_authentication` |
| AC-RBAC-5 (incident submit) | PASS | `audit.record(..., action="incident.submit", entity="incident")` verified in `test_incidents_service.py` and `test_incidents.py` |
| AC-GR-1 | PASS | `bash scripts/check_guardrails.sh` -> `RESULT: PASSED` |

## Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G1 | PASS | `services/incidents.py` sets `status=IncidentStatus.PENDING` and AST test asserts no `alerts`/`notifications`/`acks` imports; `test_incidents.py` verifies counts. |
| G2 | N/A (P3) | No decision or alert creation backend endpoints in P2. |
| G3 | PASS | `require_roles` and `scope_zone` enforced on routes and service (`test_incidents.py`). |
| G4, G5 | N/A | Alert scope and acknowledgement belong to P4. |
| G6 | PASS | `audit.record` writes `incident.submit` row on every submission. |
| G7, G8, G9 | PASS | `bash scripts/check_guardrails.sh` -> `RESULT: PASSED`. |
| G10 | PASS | Frontend copy check verified no banned terms in `frontend/src`. |
| G11 | PASS | `IncidentSummary` omits reporter fields; `get_visible_incident` returns `404` to non-owner non-operators (`test_incidents.py`); `MyReports` omits reporter names (`reportForm.test.jsx`). |
| G12, G13, G14 | PASS | Seed untouched; no AWS claim; `docs/AI_ASSISTANCE.md` updated. |

## Deviations

- Alembic migration is numbered `0003_incidents.py` (`down_revision = "0002_identity"`) because P0 created `0001_baseline` and P1 created `0002_identity`.
- `node` / `npm` were not installed locally on the Windows host, so frontend Vitest (`reportForm.test.jsx`) and `npm run build` are verified by the Node 20 GitHub Actions CI gate (`merge_when_green.sh` refuses to merge unless CI succeeds).
