# P2: Incident intake and verification queue

Goal: students and staff submit incidents; every incident starts pending; operator sees the queue; non-operators see only their own reports; reports can never reach the alert or notification code.
Read 04 (sections 3, 5, 6), 06 (AC-GATE-1, AC-RBAC-2, AC-RBAC-5), 07 (G1, G3, G6, G11).
Exit gate: G1 test and G11 tests green.

## Tasks

- [x] P2-T01 Models: Incident (id, reporter_id FK, type enum fire|medical|security|flood|power|other, zone_id FK, location_detail max 200, description max 1000, suggested_severity enum low|medium|high|critical, status enum pending|approved|rejected|duplicate, duplicate_of_id nullable, created_at, updated_at). Migration 0002 (applied as `0003_incidents` after P0 `0001_baseline` and P1 `0002_identity`).
- [x] P2-T02 schemas.py: IncidentCreate (type, zone_id, location_detail, description, suggested_severity), extra fields forbidden (422), length limits enforced.
  - Test: `test_validation.py` (unknown field 422; over-length 422; invalid enum 422).
- [x] P2-T03 services/incidents.py: submit_incident(user, payload) sets status pending always and writes audit row. This module must not import services/alerts.py, services/notifications.py or services/acks.py.
  - Test: `test_incidents_service.py` and `test_incidents.py` AST import-rule tests pass.
- [x] P2-T04 Zone rule on submit: non-operators may submit only to their own zone (403 otherwise); operators may submit to any zone.
  - Test: `test_incidents_service.py` & `test_incidents.py` zone rule pass.
- [x] P2-T05 routers/incidents.py: POST /incidents (student, staff, operator).
  - Test (G1, AC-GATE-1): submit creates exactly one Incident with status pending, zero Alert rows, zero Delivery rows (`test_incidents.py`).
- [x] P2-T06 GET /incidents/mine (student, staff, operator): returns only the caller's incidents (G11).
  - Test: `test_incidents.py::test_mine_returns_only_callers_incidents_without_reporter_identity` passes.
- [x] P2-T07 GET /incidents?status=pending (operator only): returns queue including reporter name and role; 403 for others.
  - Test: `test_incidents.py` RBAC matrix and queue tests pass (AC-RBAC-2).
- [x] P2-T08 GET /incidents/{id}: owner or operator only; unknown or invisible id returns 404 (not 403) (G11).
  - Test: `test_incidents.py::test_get_incident_by_id_enforces_owner_or_operator_and_returns_404_otherwise` passes.
- [x] P2-T09 Audit row on every submission (AC-RBAC-5).
  - Test: `incident.submit` audit row asserted in `test_incidents_service.py` & `test_incidents.py`.
- [x] P2-T10 Frontend: ReportForm (type select/locked zone from /zones, location detail, description, suggested severity; counters; validation messages) and MyReports (status badges with text).
  - Test: `reportForm.test.jsx` passes in CI.
- [x] P2-T11 Frontend: Operator Queue page reading ?status=pending.
  - Test: `Queue.jsx` tested in `reportForm.test.jsx` in CI.
- [x] P2-T12 Phase report P2 and 16_PROJECT_STATE.md update.

## Phase tests to pass
- test_incidents.py (G1 counts, G11 ownership, 404 for invisible), test_validation.py, import-rule test, reportForm.test.jsx.
