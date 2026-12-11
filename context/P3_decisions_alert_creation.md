# P3: Verification decisions and alert creation

Goal: the human approval gate. Operators approve or reject; alerts are created only from approved incidents; alerts carry type, zone or campus-wide scope, severity and instructions.
Read 04 (sections 3, 5, 6), 06 (AC-GATE-2, AC-GATE-3 partial, AC-ALERT-1, AC-ALERT-2), 07 (G2, G4, G6), 13 (ADR-004).
Exit gate: gate and alert-creation tests green; no route found that creates an alert from a non-approved incident.

## Tasks

- [x] P3-T01 Models: Decision (id, incident_id unique FK, operator_id FK, decision enum approved|rejected, note max 500, created_at); Alert (id, incident_id unique FK, type copied, severity enum low|medium|high|critical, instructions max 1000, zone_id nullable FK, status enum active|resolved, created_by FK, created_at, updated_at). Migration 0003 (`0004_decisions_alerts.py` after `0003_incidents`). (PR #86, `test_models.py`, CI `92 passed`)
- [x] P3-T02 services/incidents.py: record_decision(operator, incident_id, decision, note). Operator only (checked by caller and by the service). Only from status pending (409 otherwise). Writes Decision, updates status, writes audit row, in one transaction.
  - Test: test_decisions_alerts.py (decide twice returns 409; decide as student 403; approved and rejected statuses set). (PR #87, CI `103 passed`)
- [x] P3-T03 Router POST /incidents/{id}/decision (operator only).
  - Test: AC-RBAC-2 for this route (parametrised). (PR #87)
- [x] P3-T04 services/alerts.py: create_alert(operator, payload). Requires incident status approved (409 otherwise). Copies incident type. Scope: campus_wide true gives zone_id null (operator only); otherwise zone_id from payload (must be a valid zone). Writes audit row. No fan-out yet.
  - Test: test_decisions_alerts.py (pending 409, rejected 409, approved 201, zone scope stored, campus-wide stored as null). (PR #88, CI `112 passed`)
- [x] P3-T05 Router POST /alerts (operator only). Body: incident_id, severity, instructions, zone_id or campus_wide.
  - Test: students and staff get 403; invalid severity 422 (AC-ALERT-2). (PR #88)
- [x] P3-T06 Alert from an incident that already has an alert returns 409 (one alert per incident in MVP).
  - Test: second alert creation refused. (PR #88)
- [x] P3-T07 Gate bypass test: test_gate_bypass.py enumerates every route that writes an Alert or Delivery and asserts each refuses non-approved incidents and non-operators. This list grows in later phases; keep the enumeration in one place. (PR #89)
- [x] P3-T08 Frontend: DecisionPanel (approve, reject, note with counter) and AlertComposer (enabled only for approved incidents; shows reason when disabled).
  - Test: alertComposer.test.jsx (disabled for pending/rejected; enabled for approved). (PR #80, CI `Tests 12 passed`, `✓ built in 1.73s`)
- [x] P3-T09 Phase report P3 and 16_PROJECT_STATE.md update.

## Phase tests to pass
- test_decisions_alerts.py, test_gate_bypass.py (current routes), test_validation.py (alert fields), alertComposer.test.jsx.
