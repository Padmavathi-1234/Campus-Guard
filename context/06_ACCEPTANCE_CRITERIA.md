# 06. Acceptance criteria

Each criterion has an ID, a statement that can be checked, a test or evidence, and the phase in which it must pass. The project is finished only when every "must" criterion passes. The IDs in `02_HACKATHON_REQUIREMENTS.md` refer to these.

## 1. Core workflow and RBAC (must)

| ID | Criterion | Evidence (test or check) | Phase |
|---|---|---|---|
| AC-RBAC-1 | Unauthenticated requests to protected endpoints return 401 | test_auth_rbac.py | P1 |
| AC-RBAC-2 | Each protected endpoint returns 403 for every role not in its allow-list | test_rbac_matrix.py (parametrised over the permissions table in 04 section 4) | P1-P4 |
| AC-RBAC-3 | Role and zone come from the database, not from client-supplied claims | test_auth_rbac.py forged-claim test | P1 |
| AC-RBAC-4 | A student requesting another zone's data is refused (403) or sees nothing (404) | test_scope.py | P1, P4 |
| AC-RBAC-5 | Login, decision, alert create, status change, acknowledge and update each write one audit row | test_audit.py | P1-P4 |
| AC-CORE-1 | The full workflow (report, approve, alert, two acknowledgements, response summary, resolve) passes end to end via the API | test_end_to_end.py | P4 |
| AC-CORE-2 | The same workflow passes in the browser for all three roles on a reset database | docs/demo-script.md executed; log saved | P5, P7 |

## 2. Human approval gate (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-GATE-1 | A student or staff report creates exactly one incident with status pending and zero alerts and zero deliveries | test_incidents.py (G1 counts) | P2 |
| AC-GATE-2 | An alert cannot be created from a pending or rejected incident (409), and no alert row is created | test_decisions_alerts.py | P3 |
| AC-GATE-3 | No endpoint, including direct API calls, creates an alert without an approved decision | test_gate_bypass.py (tries every route) | P3, P7 |

## 3. Alert creation, type, location and severity (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-ALERT-1 | An alert stores type (copied from the incident), zone or campus-wide, severity (low, medium, high, critical) and instructions | test_decisions_alerts.py | P3 |
| AC-ALERT-2 | Severity and zone are validated; invalid values return 422 | test_validation.py | P3 |

## 4. Fan-out (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-FAN-1 | Creating an alert creates one delivery per in-scope user and none for others | test_alerts_flow.py counts | P4 |
| AC-FAN-2 | A zone A user never sees or receives a zone B alert; campus-wide alerts reach all active users | test_alerts_flow.py two-zone fixtures | P4 |
| AC-FAN-3 | Only the in_app channel exists; SMS, email and push stubs raise NotImplementedError | test_ports.py | P4 |

## 5. Display and acknowledgement (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-ACK-1 | Users see active alerts in scope with type, location, severity and instructions | test_alerts_flow.py and UI test | P4, P5 |
| AC-ACK-2 | Acknowledgement is idempotent: a second call returns the existing record and creates no new row | test_acks.py | P4 |
| AC-ACK-3 | Acknowledging an alert not visible to the user returns 404; acknowledging a resolved alert returns 409 | test_acks.py | P4 |

## 6. Operator response (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-OPS-1 | Operators see delivery and acknowledgement counts per alert; students cannot | test_responses.py | P4 |
| AC-OPS-2 | Operators can post updates and resolve alerts; both are audited | test_alerts_flow.py | P4 |

## 7. Frontend (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-UI-1 | Route guards redirect each role away from other roles' screens | Vitest route-guard test | P5 |
| AC-UI-2 | The alert composer is disabled for non-approved incidents; the acknowledge button changes state after success | Vitest tests | P5 |
| AC-UI-3 | Errors (401, 403, 404, 409, network) show a visible message; none fail silently | Vitest tests and manual walkthrough log | P5 |
| AC-UI-4 | Severity is shown with text, not colour alone; inputs have labels; controls are keyboard operable | axe or manual check recorded in phase report | P5, P7 |

## 8. Stretch (only chosen items; each must pass its own tests)

| ID | Criterion | Phase |
|---|---|---|
| AC-STR-1 | Assistance request: one open request per user per alert; operator-only list; visibility rules hold | P6 |
| AC-STR-2 | Duplicate grouping: duplicates cannot become alerts; cross-zone duplicates refused | P6 |
| AC-STR-3 | Zone filter does not widen a user's scope | P6 |
| AC-STR-4 | Safety updates never change incident status and create no alert or delivery | P6 |

## 9. Docker and operations (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-DOCKER-1 | `docker compose up --build` starts both services; the app loads at http://localhost:8080 and /api/health returns ok | manual and scripts/smoke.sh | P0, P7 |
| AC-DOCKER-2 | Containers run as non-root, have healthchecks, and persist data on a named volume across restarts | docker inspect and restart test | P7 |
| AC-DOCKER-3 | The stack makes no outbound network calls at runtime (verified by running with networking disabled for the app containers after build) | scripts/offline_check.sh | P7 |
| AC-DOCKER-4 | Development seed works; production mode refuses it | test_seed.py and smoke test | P1, P7 |
| AC-OPS-3 | `make reset` recreates the database only in development | test_reset.sh | P7 |

## 10. Guardrails (must, see 07)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-GR-1 | scripts/check_guardrails.sh passes (no AWS SDK in runtime, no provider SDK, no secrets, no AWS-looking key IDs) | script output | every phase |
| AC-GR-2 | No unsupported statistic, savings or carbon claim in code, UI copy or docs | content review checklist | P7, P9 |

## 11. AWS architecture documentation (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-AWS-1 | Proposed architecture covers all six layers with the named AWS services | docs/aws/PROPOSED.md | P8 |
| AC-AWS-2 | Proposed IAM policies are least privilege per function, not applied, labelled PROPOSED | docs/aws/iam/ review | P8 |
| AC-AWS-3 | The mapping table links every MVP component to its AWS counterpart | docs/aws/mapping.md | P8 |
| AC-AWS-4 | Cost model lists assumptions, unit prices with source URLs and retrieval date, free-tier notes, SMS caveat; no total presented as final | docs/aws/cost-model.md | P8 |

## 12. Presentation and disclosure (must)

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-PRES-1 | Each deck section maps to a documented part of the build or design, and each claim traces to a test, a doc or a reference | presentation traceability table in docs/presentation-trace.md | P9 |
| AC-PRES-2 | The deck is text-based and editable; no generated images or stock photos | deck inspection | P9 |
| AC-DISC-1 | docs/AI_ASSISTANCE.md records how AI was used in the project and is kept current | file exists and is updated each phase | every phase |

## 13. Final sign-off (P9)

The project is complete when:
- all "must" criteria above are PASS with evidence,
- the top task list in `11_TOP_TASK_LIST.md` is fully ticked,
- `16_PROJECT_STATE.md` shows the final state summary, and
- the demo script has been executed on a reset database with the result logged.

## 14. Delivery retry and dead-letter queue (must, Revision 2 [DLQ])

| ID | Criterion | Evidence | Phase |
|---|---|---|---|
| AC-DLQ-1 | A failed delivery is retried automatically with exponential backoff, up to `DELIVERY_MAX_ATTEMPTS`, and succeeds if a later attempt works. No duplicate Delivery rows are created. | test_delivery_retry.py | P4b, P7 |
| AC-DLQ-2 | A delivery that exhausts its attempts becomes `DEAD`, exactly one DeadLetter is recorded with the final error and attempt count, and an audit row is written. | test_dead_letters.py | P4b, P7 |
| AC-DLQ-3 | An operator can list open dead letters and redrive one; redrive is idempotent, is refused (409) for a resolved alert, is forbidden to student and staff roles (403), and is audited. | test_dead_letters.py | P4b, P7 |
| AC-DLQ-4 | A delivery failure for one recipient does not block other recipients and does not roll back or hide the alert; the response summary shows delivered, retrying, dead and cancelled counts. Student and staff responses expose no delivery error text. | test_delivery_retry.py, test_responses.py | P4b, P5, P7 |
| AC-DLQ-5 | The AWS documents describe the SQS delivery queue, redrive policy, DLQ, alarm and redrive path, labelled PROPOSED, with sources and dates for any price or limit, and map each MVP component to its AWS counterpart. | docs/aws/PROPOSED.md, mapping.md, cost-model.md | P8 |
