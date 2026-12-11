# P6 phase report

## Goal
Implement the four stretch items from `ADR-006` (#48 Assistance requests, #49 Duplicate grouping, #50 Zone filter for operators, #51 Voluntary safety updates) while keeping guardrails G1–G12 and the P4/P5 core workflow intact.

## Tasks completed

| Issue | Item | Acceptance | Status | Tests added |
|---|---|---|---|---|
| #48 | Assistance requests | `AC-STR-1` | PASS | `backend/tests/test_stretch_assistance.py`, `frontend/tests/p6Stretch.test.jsx` |
| #49 | Duplicate grouping | `AC-STR-2` | PASS | `backend/tests/test_stretch_duplicates.py`, `frontend/tests/p6Stretch.test.jsx` |
| #50 | Zone filter for operators | `AC-STR-3` | PASS | `backend/tests/test_stretch_zone_filter.py`, `frontend/tests/p6Stretch.test.jsx` |
| #51 | Voluntary safety updates | `AC-STR-4` | PASS | `backend/tests/test_safety_updates.py`, `frontend/tests/p6Stretch.test.jsx` |

*(Also included per user request on `feat/p6-stretch`: public student self-registration on the login page (`GET /auth/zones`, `POST /auth/register`, `ADR-021`) and operator role changes for both students and staff in `RegisterAccount.jsx`, verified by `test_users.py`, `login.test.jsx`, and `registerAccount.test.jsx`.)*

## Files created or changed

- `backend/app/models.py`: added `AssistanceRequestStatus`, `AssistanceRequest` (with partial unique index `uq_assistance_open_alert_user`), and `SafetyUpdate`.
- `backend/alembic/versions/0006_p6_stretch.py`: migration creating `assistance_requests` and `safety_updates` on top of `0005_deliveries_acks_updates`.
- `backend/app/schemas.py`: added `AssistanceRequestCreate`, `AssistanceRequestSummary`, `DuplicateMarkCreate`, `SafetyUpdateCreate`, `SafetyUpdateSummary`, `RegisterRequest`, and extended `AlertResponseSummary` with `open_assistance_count` and `assistance_requests`.
- `backend/app/services/acks.py`: added `request_assistance`, `list_assistance_requests`, `handle_assistance_request`.
- `backend/app/services/responses.py`: populated `open_assistance_count` and `assistance_requests`.
- `backend/app/services/incidents.py`: added `zone_id` filter to `list_queue_incidents` and added `mark_duplicate`.
- `backend/app/services/alerts.py`: added `scope_zone`-enforced `zone_id` filter to `list_active_alerts` and `zone_id` filter to `list_alerts_for_operator`.
- `backend/app/services/safety_updates.py`: added standalone `publish_safety_update` and `list_safety_updates` (no incident/alert/notification imports).
- `backend/app/services/users.py` & `backend/app/routers/auth.py`: added `register_student`, `GET /auth/zones`, and `POST /auth/register` (`student` default role).
- `backend/app/routers/alerts.py`: added `POST /alerts/{alert_id}/assist`, `GET /alerts/{alert_id}/assist`, `PATCH /alerts/assist/{request_id}`, and `zone_id` query parameters.
- `backend/app/routers/incidents.py`: added `POST /incidents/{incident_id}/duplicate` and `zone_id` query parameter.
- `backend/app/routers/safety_updates.py` & `backend/app/main.py`: added and registered `/safety-updates`.
- `backend/tests/test_gate_bypass.py`, `test_stretch_assistance.py`, `test_stretch_duplicates.py`, `test_stretch_zone_filter.py`, `test_safety_updates.py`, `test_users.py`.
- `frontend/src/api/client.js`, `endpoints.js`, `incidents.js`, `auth/AuthContext.jsx`, `pages/login/LoginPage.jsx`, `components/RegisterAccount.jsx`, `ZoneFilter.jsx`, `SafetyUpdatesPanel.jsx`, `pages/student/ActiveAlerts.jsx`, `StudentHome.jsx`, `pages/staff/StaffHome.jsx`, `pages/operator/ResponseView.jsx`, `DecisionPanel.jsx`, `Queue.jsx`, `ActiveAlertsOps.jsx`, `OperatorHome.jsx`.
- `frontend/tests/p6Stretch.test.jsx`, `login.test.jsx`, `registerAccount.test.jsx`.
- `docs/decisions.md` (`ADR-020`, `ADR-021`), `docs/architecture.md`, `docs/project/OPEN_QUESTIONS.md`, `docs/project/STATE.md`, `context/16_PROJECT_STATE.md`, `docs/AI_ASSISTANCE.md`.

## Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `cd backend && .\.venv\Scripts\python.exe -m ruff check .` | `All checks passed!` | 0 |
| `cd backend && .\.venv\Scripts\python.exe -m pytest -q` | `186 passed, 1 warning in 36.48s` | 0 |
| `cd frontend && npm test -- --run` (Node v26.15.0 with `--localstorage-file`) | `Test Files 11 passed (11)`, `Tests 46 passed (46)` | 0 |
| `cd frontend && npm run lint` | `0 errors, 1 warning` (pre-existing `AuthContext.jsx`) | 0 |
| `cd frontend && npm run build` | `✓ built in 2.00s` | 0 |
| Python G7/G8/G9/G10 static guardrail scan | `ALL_STATIC_CHECKS_PASSED` (Git Bash `scripts/check_guardrails.sh` blocked by sandbox MSYS2 `0xC0000022`; also runs in GitHub Actions CI) | 0 |

## Guardrail checklist (G1–G12)

- `G1`: PASS — `safety_updates.py` imports no incident/alert/notification modules (AST-verified); assistance/duplicate/register routes never create alerts (`test_gate_bypass.py`).
- `G2`: PASS — only operators can mark duplicates (`403` otherwise); `DUPLICATE` incidents return `409` on `POST /alerts` and `POST /incidents/{id}/decision`.
- `G3`: PASS — `require_roles`, `scope_zone`, and `RegisterRequest` (`extra="forbid"`, role pinned to `student`) enforced on the server.
- `G4`: PASS — assistance requests return `404` for alerts outside user's zone; `GET /alerts/active?zone_id=...` refuses cross-zone requests with `403`.
- `G5`: PASS — existing acknowledgement uniqueness unchanged; open assistance requests limited to 1 per `(alert_id, user_id)` via partial unique index.
- `G6`: PASS — `alert.assist_request`, `alert.assist_handle`, `incident.duplicate`, `safety_update.publish`, and `user.self_register` each write one `AuditLog` row.
- `G7` / `G8` / `G9`: PASS — no AWS/provider SDKs or secrets in `backend/app` or tracked files.
- `G10`: PASS — `tests/guards.test.jsx` (`G10 UI copy check`) passed across `frontend/src`.
- `G11`: PASS — student/staff views never see other users' assistance requests or reporter identity.
- `G12`: N/A — seed untouched.

## Decisions and open questions

- `ADR-020` recorded for P6 stretch endpoints/schema; `ADR-021` recorded for login-page student self-registration.
- `OQ-006` closed on 2026-12-11 after team/user approval of all 4 P6 items and merge to `main`.

## Exit gate status
MET (all backend and frontend tests, lint, build, and guardrail checks green; live local stack verified at `http://localhost:5173` and `http://127.0.0.1:8000`).
