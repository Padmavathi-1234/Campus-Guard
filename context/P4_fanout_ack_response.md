# P4: Fan-out, acknowledgement and operator response

Goal: approved alerts reach the right users in the app; users see active alerts in scope and acknowledge them; operators see responses, post updates and resolve. This is the core of Problem Statement 4.
Read 04 (sections 3, 5, 6, 8), 06 (AC-CORE-1, AC-FAN-1 to 3, AC-ACK-1 to 3, AC-OPS-1, AC-OPS-2), 07 (G4, G5, G6, G7), 13 (ADR-002, ADR-009).
Exit gate: AC-CORE-1 (end-to-end API test) green; all P4 tests green.

## Tasks

- [ ] P4-T01 Models: Delivery (id, alert_id FK, user_id FK, channel enum in_app, status enum queued|delivered_local|failed, created_at; unique (alert_id, user_id, channel)); Acknowledgement (id, alert_id FK, user_id FK, created_at; unique (alert_id, user_id)); AlertUpdate (id, alert_id FK, message max 500, created_by FK, created_at). Migration 0004.
- [ ] P4-T02 services/notifications.py: NotificationPort (Protocol) with send(alert, recipients); InAppNotifier writes Delivery rows with status delivered_local, idempotent (unique constraint plus IntegrityError handled as no-op).
- [ ] P4-T03 Recipient resolution: campus-wide alert -> all active students, staff and operators; zone alert -> active students and staff whose zone equals the alert zone (operators see all alerts, but deliveries are created only for students and staff, and state this in the code comment).
  - Test: test_alerts_flow.py fan-out counts for zone and campus-wide.
- [ ] P4-T04 services/ports_stubs.py: SMSNotifier, EmailNotifier, PushNotifier each with send() raising NotImplementedError("Not implemented in MVP (G7)").
  - Test: test_ports.py (each raises; no provider import; no delivery row with other channel).
- [ ] P4-T05 Wire fan-out into create_alert in the same transaction as the alert insert; if fan-out fails, the alert is not committed.
  - Test: simulated failure rolls back alert and deliveries.
- [ ] P4-T06 services/alerts.py: list_active_alerts(user): students and staff get alerts with zone_id equal to their zone or null, status active; operators get all active alerts. Response includes type, zone, severity, instructions, created_at.
  - Test: AC-FAN-2 two-zone fixture: zone A student never sees zone B; campus-wide visible to both.
- [ ] P4-T07 services/acks.py: acknowledge(user, alert_id): alert must be visible to the user and active (404 if not visible, 409 if resolved). Idempotent: second call returns existing record with 200. Unique constraint for races (ADR-009). Audit row on first call only.
  - Test: test_acks.py (idempotent; cross-zone 404; resolved 409; audit only once).
- [ ] P4-T08 Routers: GET /alerts/active; POST /alerts/{id}/acknowledge (student, staff; operator gets 403).
  - Test: AC-RBAC-2 parametrised.
- [ ] P4-T09 services/alerts.py: add_update(operator, alert_id, message); update_status(operator, alert_id, status active|resolved). Audit both. Routers POST /alerts/{id}/updates and PATCH /alerts/{id}/status (operator only).
  - Test: test_alerts_flow.py (audit rows; resolve blocks further acks).
- [ ] P4-T10 services/responses.py: get_responses(operator, alert_id) returns delivery counts by status and acknowledgement count. Router GET /alerts/{id}/responses (operator only).
  - Test: test_responses.py (students get 403; counts correct).
- [ ] P4-T11 Router GET /audit (operator only), filters entity, action, paginated (limit max 200).
  - Test: test_audit.py (students 403; filter works).
- [ ] P4-T12 End-to-end API test test_end_to_end.py: report (pending), reject one report, approve another, create alert for zone A, two zone A acknowledgements (one repeated), zone B student cannot see, response summary shows expected counts, resolve, further ack returns 409.
  - Test: the whole test passes (AC-CORE-1).
- [ ] P4-T13 Frontend: api/endpoints.js for the new routes; ActiveAlerts (student and staff) with severity text and colour, instructions, Acknowledge button that changes to Acknowledged on success and handles 409/404 with messages (ackButton.test.jsx).
- [ ] P4-T14 Frontend: operator ActiveAlertsOps (with update and resolve) and ResponseView (counts, updates list).
- [ ] P4-T15 Phase report P4, AC status update, and tick AC-CORE-1 in 06 evidence.

## Phase tests to pass
- P4a: test_alerts_flow.py, test_acks.py, test_responses.py, test_ports.py, test_end_to_end.py, test_audit.py, ackButton.test.jsx.
- P4b [DLQ]: test_delivery_retry.py, test_dead_letters.py, test_delivery_faults.py.

## P4b [DLQ]: Delivery retry path and dead-letter queue

Goal: failed deliveries are retried with exponential backoff, exhausted deliveries move to a dead-letter queue, and operators can inspect and redrive them without bypassing the human gate (ADR-019, AC-DLQ-1 to AC-DLQ-4). Complete P4a before starting P4b.

- [ ] P4b-T01 Extend `Delivery` (status `PENDING|DELIVERED|FAILED|DEAD|CANCELLED`, `attempt_count`, `last_error`, `next_attempt_at`, `delivered_at`, unique `(alert_id, user_id, channel)`) and add `DeadLetter` model + Alembic migration.
- [ ] P4b-T02 Update `NotificationPort.send` / `InAppNotifier` and dispatch inside alert creation: commit `PENDING` deliveries with the alert, mark success `DELIVERED` or failure `FAILED` with scheduled `next_attempt_at`; one recipient failure never blocks others or rolls back the alert.
- [ ] P4b-T03 `services/retry.py`: `process_due_deliveries(now)` with exponential backoff (`DELIVERY_BACKOFF_BASE_SECONDS * 2**(attempt - 1)`, capped at `DELIVERY_BACKOFF_MAX_SECONDS`), batch cap, and background loop gated by `RETRY_WORKER_ENABLED`.
- [ ] P4b-T04 `services/dead_letters.py`: exhaust after `DELIVERY_MAX_ATTEMPTS` -> `DEAD` + single `DeadLetter` row + system audit row; `redrive_dead_letter(operator, id)` (idempotent, 409 if alert resolved, audited); cancel `PENDING`/`FAILED` deliveries when an alert resolves (audited).
- [ ] P4b-T05 Gate rule: `retry.py` and `dead_letters.py` never import incident or decision creation code; verify in `scripts/check_guardrails.sh` and `test_gate_bypass.py`.
- [ ] P4b-T06 Routers (`routers/dead_letters.py`): `GET /dead-letters` (operator only, filter by alert/open/redriven) and `POST /dead-letters/{id}/redrive` (operator only). Update `services/responses.py` with `DELIVERED`, `FAILED`, `DEAD`, `CANCELLED` counts; never expose `last_error` to student/staff.
- [ ] P4b-T07 Development-only `FAULT_INJECTION_ENABLED` hook (refused outside `APP_ENV=development`) and `FlakyNotifier` test double.
- [ ] P4b-T08 Tests: `test_delivery_retry.py`, `test_dead_letters.py`, `test_delivery_faults.py`, `AC-RBAC-2` matrix update.
- [ ] P4b-T09 Phase report P4 update, AC-DLQ-1 to AC-DLQ-4 status update, tag `p4-complete`.
