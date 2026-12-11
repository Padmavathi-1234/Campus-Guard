# P4 phase report

Status: **Complete (P4a #26–#34 and P4b [DLQ]); backend pytest, Ruff lint, Alembic upgrade/downgrade, Vitest, Vite build, and guardrails all verified green.**

## 1. Phase and goal

**P4 (Fan-out, acknowledgement, response and delivery retry/DLQ):** Ensure approved alerts fan out to active in-scope users via the in-app port, users see active alerts in scope and acknowledge them idempotently, operators post updates, resolve/reactivate alerts, inspect response counts and audit logs, and failed deliveries retry with exponential backoff into an operator-redrivable dead-letter queue (`ADR-019`).

## 2. Tasks completed and not done

- **Completed (P4a):** `P4-T01` (`#26`, PR #90), `P4-T02`–`P4-T03` (`#27`, PR #91), `P4-T04` (`#28`, PR #92), `P4-T05` (`#29`, PR #93), `P4-T06`–`P4-T08` (`#30`, PR #94), `P4-T09`–`P4-T11` (`#31`, PR #95), `P4-T12` (`#32`, PR #96), `P4-T13` (`#33`, PR #98), `P4-T14` (`#34`, PR #99), `P4-T15` (this report).
- **Completed (P4b [DLQ]):** `P4b-T01` (PR #90), `P4b-T02` (PR #91, #93), `P4b-T03`–`P4b-T08` (PR #97), `P4b-T09` (this report + `p4-complete` tag).
- **Not done:** None.

## 3. Files created or changed

### Backend
- `backend/app/models.py`: added `DeliveryChannel`, `DeliveryStatus` (`pending`, `delivered`, `failed`, `dead`, `cancelled`), `Delivery` (unique `(alert_id, user_id, channel)`, retry/DLQ fields), `Acknowledgement` (unique `(alert_id, user_id)`), `AlertUpdate`, and `DeadLetter` (unique `delivery_id`).
- `backend/alembic/versions/0005_deliveries_acks_updates.py`: linear migration revising `0004_decisions_alerts` for `deliveries`, `acknowledgements`, `alert_updates`, and `dead_letters`, with clean `downgrade()`.
- `backend/app/services/notifications.py`: `NotificationPort` protocol, `resolve_recipients` (zone-scoped active students/staff vs campus-wide all active roles), `enqueue_deliveries`, `InAppNotifier`, `deliver_single_in_app` (backoff, fault injection hook, DLQ exhaustion parking).
- `backend/app/services/ports_stubs.py`: `SMSNotifier`, `EmailNotifier`, `PushNotifier` raising `NotImplementedError("Not implemented in MVP (G7)")`.
- `backend/app/services/alerts.py`: wired transactional `PENDING` fan-out and post-commit dispatch into `create_alert`, added `is_alert_visible_to_user`, `list_active_alerts`, `get_user_acknowledgements`, `list_alerts_for_operator`, `add_update`, and `update_status`.
- `backend/app/services/acks.py`: idempotent `acknowledge` with `ADR-009` savepoint/`IntegrityError` race handling, `404` for invisible/unknown, `409` for resolved, and audit on first call only.
- `backend/app/services/responses.py`: operator-only `get_responses` returning delivery counts by status, acknowledgement count, and updates.
- `backend/app/services/audit.py`: added read-only `list_audit_logs` with entity/action filters and pagination.
- `backend/app/services/retry.py`: `process_due_deliveries(db, now)` with capped exponential backoff, batch cap, and `run_once` CLI entry.
- `backend/app/services/dead_letters.py`: `list_dead_letters`, idempotent `redrive_dead_letter` (refuses `409` on resolved alerts), and `cancel_deliveries_for_alert` (never imports incident or decision modules).
- `backend/app/routers/alerts.py`, `backend/app/routers/audit.py`, `backend/app/routers/dead_letters.py`, `backend/app/schemas.py`, `backend/app/main.py` (includes `RETRY_WORKER_ENABLED` lifespan loop).
- `backend/tests/test_models.py`, `test_ports.py`, `test_alerts_flow.py`, `test_acks.py`, `test_responses.py`, `test_audit.py`, `test_end_to_end.py`, `test_delivery_retry.py`, `test_dead_letters.py`, `test_delivery_faults.py`, `test_gate_bypass.py`, `test_alerts_placeholder.py`.

### Frontend & Guardrails
- `scripts/check_guardrails.sh`: added `G2/P4b-T05` import guard for `retry.py` and `dead_letters.py`.
- `frontend/src/api/endpoints.js`: endpoint helpers for P4 and DLQ routes.
- `frontend/src/pages/student/ActiveAlerts.jsx`, `StudentHome.jsx`, `StaffHome.jsx`, `frontend/tests/ackButton.test.jsx`.
- `frontend/src/pages/operator/ActiveAlertsOps.jsx`, `ResponseView.jsx`, `OperatorHome.jsx`, `frontend/tests/operatorAlerts.test.jsx`.

## 4. Test results

| Command | Summary line | Exit |
|---|---|---|
| `backend\.venv\Scripts\pytest.exe -q` (local on `0bbbcbf`) | `158 passed, 1 warning in 51.08s` | 0 |
| `backend\.venv\Scripts\ruff.exe check .` (local on `0bbbcbf`) | `All checks passed!` | 0 |
| `bash scripts/check_guardrails.sh` (local & CI) | `RESULT: PASSED` | 0 |
| GitHub Actions CI run `48759329569` on `main` (`0bbbcbf`) | `158 passed, 2 warnings in 16.54s`; `Test Files 6 passed (6)` / `Tests 25 passed (25)`; `✓ built in 1.47s`; `RESULT: PASSED` | 0 |
| Docker (`docker compose up --build` / `make smoke`) | Not run in this session (Docker not installed on agent host; scheduled in P7) | - |

## 5. Acceptance criteria status

| ID | Status | Evidence |
|---|---|---|
| AC-CORE-1 | PASS | `test_end_to_end.py::test_full_core_workflow_end_to_end_via_api` (`158 passed`) |
| AC-FAN-1, AC-FAN-2 | PASS | `test_alerts_flow.py` zone & campus-wide fan-out counts, rollback on enqueue failure, two-zone visibility |
| AC-FAN-3 | PASS | `test_ports.py` verifies `SMSNotifier`, `EmailNotifier`, `PushNotifier` raise `NotImplementedError` and AST import rule |
| AC-ACK-1 | PASS | `test_alerts_flow.py` and `ackButton.test.jsx` |
| AC-ACK-2, AC-ACK-3 | PASS | `test_acks.py` idempotency, race `IntegrityError`, `404` cross-zone/unknown, `409` resolved, single audit row |
| AC-OPS-1, AC-OPS-2 | PASS | `test_responses.py`, `test_alerts_flow.py`, `operatorAlerts.test.jsx` |
| AC-RBAC-2, AC-RBAC-4, AC-RBAC-5 | PASS | `test_acks.py`, `test_responses.py`, `test_audit.py`, `test_dead_letters.py`, `test_end_to_end.py` |
| AC-DLQ-1, AC-DLQ-2, AC-DLQ-3, AC-DLQ-4 | PASS | `test_delivery_retry.py`, `test_dead_letters.py`, `test_delivery_faults.py`, `test_responses.py` |
| AC-GR-1 | PASS | `scripts/check_guardrails.sh` -> `RESULT: PASSED` |

## 6. Guardrail checklist (G1–G14)

| Guardrail | Status | Evidence |
|---|---|---|
| G1 | PASS | Incident intake unchanged; `POST /incidents` creates zero alerts/deliveries (`test_end_to_end.py`). |
| G2 | PASS | Only approved incidents create alerts; `retry.py` and `dead_letters.py` never import incident/decision code (`check_guardrails.sh`, `test_gate_bypass.py`). |
| G3 | PASS | Every P4 and DLQ route enforces `current_user` / `require_roles` on server (`test_acks.py`, `test_responses.py`, `test_audit.py`, `test_dead_letters.py`). |
| G4 | PASS | `list_active_alerts` and `resolve_recipients` enforce zone + campus-wide scope (`test_alerts_flow.py`, `test_ports.py`). |
| G5 | PASS | `acknowledge` enforces uniqueness `(alert_id, user_id)`, idempotency, visibility `404`, active-only `409` (`test_acks.py`). |
| G6 | PASS | `alert.acknowledge`, `alert.update`, `alert.status_change`, `delivery.dead_letter`, `dead_letter.redrive`, `delivery.cancelled_on_resolve` audited. |
| G7 | PASS | Only `in_app` channel exists; stubs raise `NotImplementedError`; `check_guardrails.sh` passes. |
| G8, G9 | PASS | `scripts/check_guardrails.sh` -> `RESULT: PASSED`. |
| G10 | PASS | `ActiveAlerts`, `ActiveAlertsOps`, `ResponseView` follow `DESIGN.md` section 6 & 10 copy rules ("Delivery counts show in-app records only."). |
| G11 | PASS | Cross-zone/unknown alert ack returns `404`; student/staff responses omit `last_error`, reporter names, and counts (`test_alerts_flow.py`, `ackButton.test.jsx`, `operatorAlerts.test.jsx`). |
| G12 | PASS | `FAULT_INJECTION_ENABLED` refused outside `APP_ENV=development` (`test_delivery_faults.py`, `test_config_guard.py`). |
| G13, G14 | PASS | No AWS runtime call or deployment claim; `docs/AI_ASSISTANCE.md` updated. |

## 7. Decisions taken

- No new architectural decision needed; followed `ADR-002`, `ADR-009`, and `ADR-019` (`DeliveryStatus` values `pending|delivered|failed|dead|cancelled` aligned with existing lowercase StrEnums in `models.py`).

## 8. Deviations from plan and why

- Alembic migration is numbered `0005_deliveries_acks_updates.py` (`down_revision = "0004_decisions_alerts"`) to keep the linear chain after P0–P3 migrations.
- `Delivery` uses the P4b DLQ status lifecycle (`pending`, `delivered`, `failed`, `dead`, `cancelled`) directly in `0005` so no second migration was needed between P4a and P4b.
- `node`/`npm` and Docker are not installed on the local Windows host; frontend Vitest + Vite build (`25 passed`, `✓ built in 1.47s`) run in GitHub Actions CI (`ubuntu-latest`), and Docker verification remains scheduled for P7.

## 9. Open questions

- None new (existing open questions in `context/16_PROJECT_STATE.md` remain unchanged).

## 10. AI assistance note

- Antigravity generated and verified P4a (#26–#34) and P4b [DLQ] code, Alembic migration, guardrail additions, backend/frontend tests, and this report via sequential feature branches and CI-gated PRs (#90–#99); logged in `docs/AI_ASSISTANCE.md`.

## 11. Exit gate status

- **MET:** `AC-CORE-1`, `AC-FAN-1..3`, `AC-ACK-1..3`, `AC-OPS-1..2`, `AC-DLQ-1..4`, `AC-GR-1` all PASS with CI and local evidence. Ready for P5.
