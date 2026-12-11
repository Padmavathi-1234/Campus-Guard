# P6 phase report

## Goal
Implement the four stretch items from `ADR-006` (#48 Assistance requests, #49 Duplicate grouping, #50 Zone filter for operators, #51 Voluntary safety updates) while keeping guardrails G1–G12 and the P4/P5 core workflow intact.

## Tasks completed (pending CI verification)

| Issue | Item | Acceptance | Status | Tests added |
|---|---|---|---|---|
| #48 | Assistance requests | `AC-STR-1` | Implemented (tests PENDING CI) | `backend/tests/test_stretch_assistance.py`, `frontend/tests/p6Stretch.test.jsx` |
| #49 | Duplicate grouping | `AC-STR-2` | Implemented (tests PENDING CI) | `backend/tests/test_stretch_duplicates.py`, `frontend/tests/p6Stretch.test.jsx` |
| #50 | Zone filter for operators | `AC-STR-3` | Implemented (tests PENDING CI) | `backend/tests/test_stretch_zone_filter.py`, `frontend/tests/p6Stretch.test.jsx` |
| #51 | Voluntary safety updates | `AC-STR-4` | Implemented (tests PENDING CI) | `backend/tests/test_safety_updates.py`, `frontend/tests/p6Stretch.test.jsx` |

## Files created or changed

- `backend/app/models.py`: added `AssistanceRequestStatus`, `AssistanceRequest` (with partial unique index `uq_assistance_open_alert_user`), and `SafetyUpdate`.
- `backend/alembic/versions/0006_p6_stretch.py`: migration creating `assistance_requests` and `safety_updates` on top of `0005_deliveries_acks_updates`.
- `backend/app/schemas.py`: added `AssistanceRequestCreate`, `AssistanceRequestSummary`, `DuplicateMarkCreate`, `SafetyUpdateCreate`, `SafetyUpdateSummary`, and extended `AlertResponseSummary` with `open_assistance_count` and `assistance_requests`.
- `backend/app/services/acks.py`: added `request_assistance`, `list_assistance_requests`, `handle_assistance_request`.
- `backend/app/services/responses.py`: populated `open_assistance_count` and `assistance_requests`.
- `backend/app/services/incidents.py`: added `zone_id` filter to `list_queue_incidents` and added `mark_duplicate`.
- `backend/app/services/alerts.py`: added `scope_zone`-enforced `zone_id` filter to `list_active_alerts` and `zone_id` filter to `list_alerts_for_operator`.
- `backend/app/services/safety_updates.py`: added standalone `publish_safety_update` and `list_safety_updates` (no incident/alert/notification imports).
- `backend/app/routers/alerts.py`: added `POST /alerts/{alert_id}/assist`, `GET /alerts/{alert_id}/assist`, `PATCH /alerts/assist/{request_id}`, and `zone_id` query parameters.
- `backend/app/routers/incidents.py`: added `POST /incidents/{incident_id}/duplicate` and `zone_id` query parameter.
- `backend/app/routers/safety_updates.py` & `backend/app/main.py`: added and registered `/safety-updates`.
- `backend/tests/test_gate_bypass.py`: registered new P6 mutating routes in `KNOWN_NON_ALERT_WRITE_ROUTES`.
- `backend/tests/test_stretch_assistance.py`, `test_stretch_duplicates.py`, `test_stretch_zone_filter.py`, `test_safety_updates.py`.
- `frontend/src/api/endpoints.js` & `frontend/src/api/incidents.js`: P6 API helpers and `zone_id` filter parameters.
- `frontend/src/components/ZoneFilter.jsx` & `frontend/src/components/SafetyUpdatesPanel.jsx`.
- `frontend/src/pages/student/ActiveAlerts.jsx`, `StudentHome.jsx`, `pages/staff/StaffHome.jsx`, `pages/operator/ResponseView.jsx`, `DecisionPanel.jsx`, `Queue.jsx`, `ActiveAlertsOps.jsx`, `OperatorHome.jsx`.
- `frontend/tests/p6Stretch.test.jsx`.
- `docs/decisions.md` (`ADR-020`), `docs/architecture.md`, `context/16_PROJECT_STATE.md`.

## Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `python -m py_compile` + AST + line-length + G7/G8/G9/G10 Python checks | Checked after final edits (see session output) | 0 |
| `cd backend && pytest -q` | PENDING: `pytest` / FastAPI dependencies are not installed on this host | - |
| `cd backend && python -m ruff check .` | PENDING: `ruff` is not installed on this host | - |
| `cd frontend && npm test -- --run` / `npm run build` | PENDING: `node` / `npm` are not installed on this host | - |
| `bash scripts/check_guardrails.sh` | PENDING: Git Bash failed in sandbox (`0xC0000022`); verified equivalent regex checks in Python | - |

## Guardrail checklist (G1–G12)

- `G1`: PASS (by structure) — `safety_updates.py` imports no incident/alert/notification modules; assistance/duplicate routes never create alerts.
- `G2`: PASS (by structure) — only operators can mark duplicates (`403` otherwise); `DUPLICATE` incidents return `409` on `POST /alerts` and `POST /incidents/{id}/decision`.
- `G3`: PASS (by structure) — `require_roles` and `scope_zone` enforced on every P6 endpoint.
- `G4`: PASS (by structure) — assistance requests return `404` for alerts outside user's zone; `GET /alerts/active?zone_id=...` refuses cross-zone requests with `403`.
- `G5`: PASS (by structure) — existing acknowledgement uniqueness unchanged; open assistance requests limited to 1 per `(alert_id, user_id)` via partial unique index.
- `G6`: PASS (by structure) — `alert.assist_request`, `alert.assist_handle`, `incident.duplicate`, and `safety_update.publish` each write one `AuditLog` row.
- `G7` / `G8` / `G9`: PASS (Python regex scan across `backend/app`) — no AWS/provider SDKs or secrets.
- `G10`: PASS (Python banned-terms scan across `frontend/src`) — no banned terms in UI copy.
- `G11`: PASS (by structure) — student/staff views never see other users' assistance requests or reporter identity.
- `G12`: N/A — seed untouched.

## Decisions and open questions

- `ADR-020` recorded for P6 API/schema additions.
- `OQ-006` (`ADR-006` team confirmation) noted for final merge sign-off.
- Auto-merge was NOT executed locally because `pytest`, `ruff`, `node`/`npm`, and `gh` CLI are not installed on this host; requires CI / team test verification before merging `feat/p6-stretch` into `main`.

## Exit gate status
NOT MET (implementation complete; runtime `pytest`, `ruff`, `vitest`, `vite build`, and GitHub Actions CI await execution).
