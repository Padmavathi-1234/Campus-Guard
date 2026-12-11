# 09. Detailed implementation plan

This is the plan of record for building CAMPUSGUARD. It states the order of work, why that order, what each phase delivers, how it is verified, and what could go wrong. The task-level detail is in `10_phase_tasks/`, and the checklist is in `11_TOP_TASK_LIST.md`.

> **Revision 2 (mentor change):** added a **retry path and dead-letter queue (DLQ) for failed alert delivery**. Items added or changed for this are marked **[DLQ]**. See section 8 for the full list of changes and the follow-up edits needed in other files.

## 1. Strategy

1. **Vertical slices, not horizontal layers.** Each phase delivers a working piece of the workflow that can be demonstrated and tested, instead of building all models first and all screens last.
2. **Backend first, then UI.** The API carries every rule and every test. The UI is built on a stable API.
3. **Guardrails from the first commit.** The guardrail script and the config guard exist in P0 so violations are caught early.
4. **Core before stretch.** The core demo is protected: stretch work starts only when the core passes all tests, and a broken demo always outranks a new feature.
5. **Docker from the start.** A containerised skeleton runs in P0, so every later phase is tested in the same environment the judges will use.
6. **Honest documentation as we go.** Each phase updates docs and the AI assistance record, so the final pitch matches reality.
7. **[DLQ] Delivery failure is a designed path, not an afterthought.** A failed delivery is retried automatically, and one that keeps failing is parked in a dead-letter queue where an operator can see it and redrive it. No alert delivery is ever lost silently. Retry and redrive only re-send an alert that already passed the human gate; they can never create or approve an alert.

## 2. Repository layout

```
campusguard/
  README.md  Makefile  docker-compose.yml  .env.example  .gitignore  .dockerignore
  backend/
    Dockerfile  entrypoint.sh  requirements.txt  requirements-dev.txt  pyproject.toml (ruff)  alembic.ini
    alembic/versions/
    app/
      main.py  config.py  db.py  models.py  schemas.py  auth.py  rbac.py  errors.py  logging_setup.py  seed.py
      services/  incidents.py  alerts.py  acks.py  assistance.py  audit.py  notifications.py  ports_stubs.py  responses.py
                 retry.py  dead_letters.py                                  # [DLQ]
      routers/   auth.py  users.py  zones.py  incidents.py  alerts.py  acks.py  audit.py  health.py
                 dead_letters.py                                            # [DLQ]
    tests/       conftest.py  test_health.py  test_config_guard.py  test_auth_rbac.py  test_rbac_matrix.py
                 test_incidents.py  test_decisions_alerts.py  test_gate_bypass.py  test_alerts_flow.py
                 test_acks.py  test_responses.py  test_audit.py  test_ports.py  test_seed.py
                 test_delivery_retry.py  test_dead_letters.py  test_delivery_faults.py   # [DLQ]
                 test_end_to_end.py  test_stretch_*.py
  frontend/
    Dockerfile  nginx.conf  package.json  vite.config.js  tailwind.config.js  index.html
    src/
      main.jsx  App.jsx  index.css
      api/client.js  api/endpoints.js
      auth/AuthContext.jsx  auth/RequireRole.jsx  auth/storage.js
      components/  SeverityBadge.jsx  StatusBadge.jsx  ErrorBanner.jsx  Layout.jsx  EmptyState.jsx
                   DeliveryHealthBadge.jsx                                  # [DLQ]
      pages/login/LoginPage.jsx
      pages/student/  ReportForm.jsx  MyReports.jsx  ActiveAlerts.jsx
      pages/staff/    StaffHome.jsx (reuses student components with staff copy)
      pages/operator/ Queue.jsx  DecisionPanel.jsx  AlertComposer.jsx  ActiveAlertsOps.jsx  ResponseView.jsx  AuditView.jsx
                      DeadLetters.jsx                                       # [DLQ]
    tests/   setup.js  guards.test.jsx  reportForm.test.jsx  ackButton.test.jsx  alertComposer.test.jsx
             deadLetters.test.jsx                                           # [DLQ]
  scripts/   dev.sh  reset_db.sh  check_guardrails.sh  smoke.sh  offline_check.sh  seed_check.sh
             fault_inject_check.sh                                          # [DLQ]
  docs/
    architecture.md  demo-script.md  AI_ASSISTANCE.md  presentation-trace.md
    adr/        ADR-001-stack.md ... (one per decision)  ADR-019-delivery-retry-dlq.md   # [DLQ]
    aws/        PROPOSED.md  mapping.md  cost-model.md  iam/*.json
    phase-reports/  P0-report.md ... P9-report.md
```

## 3. Phase order and rationale

| Phase | Name | Why this position | Output |
|---|---|---|---|
| P0 | Foundation and Docker skeleton | Everything depends on a runnable, containerised, guarded skeleton | Repo, configs, health, empty UI shell, Docker images build, guardrail script |
| P1 | Identity and RBAC | Every later endpoint needs authentication and role checks | Users, zones, login, JWT, rbac dependencies, audit |
| P2 | Incident intake and verification queue | The input side of the workflow; proves G1 early | Report submission, own reports, operator queue |
| P3 | Decisions and alert creation | The human gate and alert shape; proves G2 and G4 creation | Decision endpoint, alert from approved incident |
| P4 | Fan-out, acknowledgement, response **and delivery retry/DLQ** | The core of the problem statement: display, acknowledge, and make sure delivery failures are never lost | Deliveries, **retry with backoff, dead-letter queue, redrive**, active alerts, acknowledgement, updates, resolve, responses |
| P5 | Frontend MVP | Makes the whole workflow usable for judges | Three role areas wired to the API, guards, states, **delivery health and dead-letter screen** |
| P6 | Stretch (chosen items) | Adds depth only after the core is proven | Assistance, duplicates, zone filter, safety updates |
| P7 | Hardening, Docker final, demo | Turns the build into a reliable demo | Tests green, **fault-injection tests**, container hardening, scripts, demo script executed |
| P8 | AWS blueprint (documentation) | Hackathon requires an AWS architecture; docs follow a stable build | PROPOSED architecture, **SQS retry queue and DLQ design**, IAM examples, mapping, cost model |
| P9 | Final alignment and submission readiness | Ensures deck, docs and build agree | Presentation trace, final report, sign-off |

## 4. Phase details

### P0 Foundation and Docker skeleton
- **Build:** repo layout (section 2); FastAPI app factory with /health; config with APP_ENV guard; JSON logging; requirements pinned; Vite React app with Tailwind and route shells; ADR-001 stack decision; Dockerfiles for both services; docker-compose.yml; nginx.conf; Makefile; .env.example (**[DLQ]** includes `DELIVERY_MAX_ATTEMPTS`, `DELIVERY_BACKOFF_BASE_SECONDS`, `DELIVERY_BACKOFF_MAX_SECONDS`, `RETRY_WORKER_ENABLED`, `RETRY_WORKER_INTERVAL_SECONDS`, `FAULT_INJECTION_ENABLED` with safe defaults); guardrail script; README run section.
- **Verify:** health test; config guard test (**[DLQ]** `FAULT_INJECTION_ENABLED` must be refused outside `APP_ENV=development`); `docker compose up --build` gives both services healthy; smoke test passes; guardrail script passes.
- **Risks:** Docker not available to the agent (mitigate per 08 section 11). Version drift (pin at P0).
- **Exit:** AC-DOCKER-1 (partial), AC-GR-1, health and config tests.

### P1 Identity and RBAC
- **Build:** User, Zone, AuditLog models and migration; bcrypt; JWT with role and zone claims; database-authoritative current_user; require_roles; scope_zone; login, /me, /zones; seed (development only, passwords from environment).
- **Verify:** AC-RBAC-1, AC-RBAC-3, AC-RBAC-4 (partial), AC-RBAC-5 (login), AC-DOCKER-4.
- **Risks:** forged claims; accidental seed in production; leaking password hashes. Mitigate with tests listed in the acceptance file.
- **Exit:** auth and seed tests green.

### P2 Incident intake and verification queue
- **Build:** Incident model and migration; submit (pending only, no import of alerts or notifications); my reports; operator queue; enums and length limits; 404 for invisible incidents.
- **Verify:** AC-GATE-1, AC-RBAC-2 (for these routes), AC-RBAC-5 (submit and decide audit), G11 tests.
- **Risks:** accidental coupling that lets reports trigger alerts. Mitigate by the import rule checked in the guardrail script.
- **Exit:** G1 and G11 tests green.

### P3 Decisions and alert creation
- **Build:** Decision and Alert models; decision endpoint (one per incident, pending only); alert creation (approved only, copies type, zone or campus-wide, severity, instructions); audit rows.
- **Verify:** AC-GATE-2, AC-GATE-3 (partial, grows in P7), AC-ALERT-1, AC-ALERT-2, AC-RBAC-2 for these routes.
- **Risks:** a second route creating alerts, bypassing the gate. Mitigate with test_gate_bypass.py enumerating routes.
- **Exit:** gate and alert-creation tests green.

### P4 Fan-out, acknowledgement, response and delivery retry / DLQ
P4 is the largest phase. Work it in two blocks and run the full suite between them: **P4a** (fan-out, acknowledgement, response) first, then **P4b [DLQ]** (retry, dead letters, redrive).

#### P4a Fan-out, acknowledgement and response
- **Build:** Delivery, Acknowledgement, AlertUpdate models; NotificationPort and InAppNotifier (one Delivery per in-scope user in the same transaction as the alert); port stubs raising NotImplementedError; active alerts with scope; acknowledge (idempotent); updates; status change; response summary; audit list with filters; end-to-end test.
- **Verify:** AC-CORE-1, AC-FAN-1 to AC-FAN-3, AC-ACK-1 to AC-ACK-3, AC-OPS-1, AC-OPS-2, AC-RBAC-4, AC-RBAC-5 complete.
- **Risks:** fan-out counts wrong for campus-wide alerts; race conditions on acknowledgement (use a unique constraint and handle IntegrityError as idempotent success). Mitigate with tests.
- **Exit:** AC-CORE-1 passes; the whole backend works end to end through the API.

#### P4b [DLQ] Delivery retry path and dead-letter queue
- **Design (recorded in ADR-019):**
  - **Delivery states.** `Delivery.status` is one of `PENDING`, `DELIVERED`, `FAILED` (retry scheduled), `DEAD` (retries exhausted, parked in the DLQ), `CANCELLED` (alert resolved before delivery succeeded). Delivery gains `attempt_count`, `last_error` (short, no secrets, no stack traces), `next_attempt_at`, `delivered_at`. A unique constraint on (alert_id, user_id) is kept, so a retry can never create a duplicate delivery.
  - **Dispatch.** Alert creation still commits the alert and its Delivery rows (status `PENDING`) in one transaction. Dispatch then goes through `NotificationPort.send(delivery)`. `InAppNotifier` succeeds and marks the row `DELIVERED`. A send that raises, or returns failure, marks the row `FAILED`, increments `attempt_count`, records `last_error`, and schedules `next_attempt_at`. **A failure for one recipient never blocks other recipients and never rolls back the alert.**
  - **Retry with backoff.** `services/retry.py` provides `process_due_deliveries(now)`: selects `FAILED` and due `PENDING` rows, retries each, uses exponential backoff with a cap (`base * 2^(attempt-1)`, capped at `DELIVERY_BACKOFF_MAX_SECONDS`; jitter optional and seedable for tests). It is run by a small background loop in the app when `RETRY_WORKER_ENABLED=true`, and can be called directly in tests and via `make retry-run`. The worker is disabled in the test configuration so tests control time.
  - **Dead-letter queue.** When `attempt_count` reaches `DELIVERY_MAX_ATTEMPTS`, the delivery becomes `DEAD` and `services/dead_letters.py` writes a `DeadLetter` row in the same transaction: delivery id, alert id, user id, channel, final error, attempt count, created_at, `redriven_at` (null until redriven). A `DEAD` delivery always has exactly one open DeadLetter.
  - **Redrive.** `POST /dead-letters/{id}/redrive` (operator only) resets the delivery to `PENDING` with `attempt_count = 0`, sets `redriven_at`, and writes an audit row. Redrive is refused with 409 if the alert is already resolved. Redrive is idempotent: redriving an already redriven letter returns success and creates nothing new.
  - **Resolved alerts.** When an alert is resolved, its `PENDING` and `FAILED` deliveries become `CANCELLED` and are not retried. Stale safety messages are not sent after an all-clear.
  - **Gate rule.** Retry and redrive operate on existing Delivery rows only. They never create alerts, never create incidents, and never change a decision. `retry.py` and `dead_letters.py` must not import the incident or decision creation code; the guardrail script checks this.
  - **Visibility.** `GET /dead-letters` lists open dead letters (operator only; filter by alert and by redriven or open). The response summary (`responses.py`) adds delivery health per alert: counts of `DELIVERED`, `FAILED` (retrying), `DEAD`, `CANCELLED`, so operators can see who has not received the alert. Student and staff users never see delivery internals or error text.
  - **Audit.** Audit rows for: delivery marked `DEAD` (system actor), redrive (operator actor), cancellation on resolve. Individual retry attempts are logged (JSON log with delivery id and attempt number) but not written to the audit table, to avoid noise.
  - **Port stubs.** SMS, push, email and any other channel stubs still raise NotImplementedError. A test double `FlakyNotifier` (tests only) and an env-gated fault injector (`FAULT_INJECTION_ENABLED`, development only, refused by the config guard otherwise) let the demo and tests force failures deterministically.
- **Verify:** AC-DLQ-1 to AC-DLQ-5 (new, see section 8); AC-FAN and AC-ACK criteria still pass unchanged; AC-GATE-3 route enumeration includes the new routes.
- **Tests:** `test_delivery_retry.py` (backoff schedule, attempt counting, success on a later attempt, no duplicate deliveries, one failing recipient does not block others, alert is still created when dispatch fails); `test_dead_letters.py` (exhaustion creates exactly one DeadLetter, audit row written, list and RBAC, redrive success, redrive idempotent, redrive refused on resolved alert, retry skipped for resolved alert); `test_delivery_faults.py` (fault injection refused outside development, retry worker survives an exception from the port).
- **Risks:**
  - Retry storm or duplicate sends. Mitigate with the unique constraint, row-level claiming of due deliveries (single worker in the MVP, documented), and a cap on batch size per tick.
  - Worker crash loses retries. Mitigate by keeping all state in the database (`next_attempt_at`), so a restart resumes where it stopped; covered by the restart test in P7.
  - Retry path becoming a second alert-creation route. Mitigate with the import rule and `test_gate_bypass.py`.
  - Leaking error details to non-operators. Mitigate with schema tests on student and staff responses.
  - P4 grows too large. Mitigate by finishing and committing P4a before starting P4b.
- **Exit:** AC-CORE-1 still passes; a forced delivery failure is retried, lands in the DLQ after the maximum attempts, is visible to an operator, and can be redriven, all through the API; tag `p4-complete` only after both blocks pass.

### P5 Frontend MVP
- **Build:** API client; login; auth context; RequireRole guard; student and staff screens (report form, my reports, active alerts with acknowledge); operator screens (queue with decision panel, alert composer, active alerts with update and resolve, response view, audit view); states and error banners; labels and keyboard support. **[DLQ]** Operator additions: `DeliveryHealthBadge` on active alerts and in the response view (delivered, retrying, dead); `DeadLetters.jsx` screen listing open dead letters with alert, recipient, attempts, last error and a Redrive button (with confirmation, disabled while the request is in flight, clear error banner on a 409); empty state when the DLQ is empty.
- **Verify:** AC-UI-1 to AC-UI-4; AC-CORE-2 begins (walkthrough log). **[DLQ]** `deadLetters.test.jsx` covers the loading, empty, error and populated states, the redrive button and the guard that blocks non-operator roles.
- **Risks:** UI drifting from API rules; silent failures. Mitigate with tests for states and the walkthrough.
- **Exit:** three-role walkthrough completes in the browser through Docker.

### P6 Stretch (chosen items only)
- **Build order (default):** assistance requests; duplicate grouping; zone filter; safety updates. The team may reorder in ADR-006. **[DLQ]** Safety updates and assistance notifications reuse the same delivery pipeline, so they inherit retry and DLQ behaviour and must not add a separate send path.
- **Verify:** AC-STR-1 to AC-STR-4 for each attempted item; core demo unchanged.
- **Risks:** scope creep and destabilising the core. Mitigate by finishing one item fully before starting the next, and by running the full suite after each.
- **Exit:** each attempted item passes; NOT ATTEMPTED items listed as such in the report.

### P7 Hardening, Docker final and demo
- **Build:** rate limit on login; consistent error bodies; no stack traces outside development; container hardening (non-root, healthchecks, volume persistence); scripts (reset, smoke, offline check, **[DLQ]** `fault_inject_check.sh`); demo script executed on a reset database; content review against G10. **[DLQ]** Fault-injection hardening: force failures through the development-only injector and confirm the full path (failure, retries, dead letter, operator sees it, redrive, delivered); restart the backend container mid-retry and confirm pending retries resume; confirm no secrets or stack traces appear in `last_error`, logs or API responses; add the DLQ failure-and-redrive moment to `demo-script.md`.
- **Verify:** AC-DOCKER-1 to AC-DOCKER-4, AC-OPS-3, AC-GATE-3 (full route enumeration, **[DLQ]** including `GET /dead-letters` and `POST /dead-letters/{id}/redrive`), AC-UI-4, AC-CORE-2, AC-GR-2, **[DLQ]** AC-DLQ-1 to AC-DLQ-5 re-run in the container.
- **Risks:** demo fragility; untested failure modes. Mitigate with the restart test and the walkthrough log. **[DLQ]** The fault injector left on by mistake: mitigate with the config guard test and by checking `.env.example` and compose defaults.
- **Exit:** full test pass in the container; demo log saved.

### P8 AWS blueprint (documentation)
- **Build:** docs/aws/PROPOSED.md (six layers, services, core flow with the human gate explicit); docs/aws/iam/*.json (one policy per function, least privilege, placeholders for ARNs, labelled NOT APPLIED); docs/aws/mapping.md (MVP component to AWS service); docs/aws/cost-model.md (assumptions, unit prices with sources and dates, free-tier notes, SMS caveat, pricing calculator step).
- **[DLQ] Delivery retry and DLQ section in PROPOSED.md:**
  - The alert fan-out function puts one delivery message per recipient and channel on a **delivery SQS queue**. A delivery function consumes it, with **partial batch failure reporting** so only failed messages are retried.
  - The delivery queue has a **redrive policy** with a maximum receive count that mirrors `DELIVERY_MAX_ATTEMPTS`, pointing at a **DLQ (SQS)**. The queue visibility timeout is set above the delivery function timeout. DLQ message retention is set longer than the source queue.
  - A **CloudWatch alarm** on DLQ depth (messages visible greater than zero) notifies operators through a topic. Alarm thresholds are stated as proposals.
  - **Redrive** from the DLQ back to the source queue uses the SQS DLQ redrive capability, performed by an operator action. Delivery is **idempotent** on the delivery id, so redelivery never double-sends.
  - Failed deliveries to SNS-backed channels (for example SMS or push) can additionally use an SNS subscription redrive policy to a DLQ.
  - The human gate stays explicit in the diagram: the queue only ever receives messages for alerts that were approved by an operator.
  - Mapping: MVP `Delivery` retry fields and `DeadLetter` table map to the SQS queue, redrive policy and DLQ; the retry worker maps to the Lambda event source mapping; the operator Dead Letters screen maps to a DLQ inspection and redrive action; the audit rows map to the audit log store.
- **IAM additions:** least-privilege policies for the fan-out function (send to the delivery queue only), the delivery function (receive and delete on the delivery queue, no access to the DLQ), and the operator redrive function (read the DLQ, send to the delivery queue). Placeholders for ARNs; labelled NOT APPLIED.
- **Cost model additions:** SQS requests (delivery queue, DLQ, redrives), extra Lambda invocations for retries, CloudWatch alarm, with an assumed failure and retry rate stated as an assumption. Unit prices with source URLs and retrieval dates.
- **Verify:** AC-AWS-1 to AC-AWS-4; **[DLQ]** AC-DLQ-5 (docs show the retry and DLQ path and mapping); G8 (no AWS SDK import); G13 review.
- **Risks:** AWS claims without sources; stale prices. Mitigate by recording source URLs and retrieval dates and by re-verifying before submission. **[DLQ]** Claiming the MVP uses SQS: the MVP uses a database-backed retry and DLQ, and the docs must say so plainly and label the SQS design as PROPOSED.
- **Exit:** docs reviewed; every AWS claim labelled or sourced.

### P9 Final alignment and submission readiness
- **Build:** docs/presentation-trace.md mapping each deck section and claim to a document, a test or a reference (**[DLQ]** add rows for the retry path, the DLQ, redrive, and the AWS SQS design); check the deck figures against the cost model and the build; confirm the local stack named in the deck matches the build; check references resolve; history secret scan; final demo run (**[DLQ]** including the forced failure and redrive); final phase report; final project state summary; AI assistance record completed.
- **Verify:** AC-PRES-1, AC-PRES-2, AC-DISC-1, AC-GR-1, AC-GR-2; full top task list ticked; demo executed.
- **Risks:** deck and build drifting apart in the last hours. Mitigate by running this check early, not last.
- **Exit:** sign-off per 06 section 13.

## 5. Timeline guidance

The hackathon timeline is set by the organisers and is not in this folder. Size phases against the time left. If time runs short, cut in this order: P6 stretch items (keeping one if the core is safe), then P8 detail (keeping the required AWS sections, **[DLQ]** and keeping the DLQ section of PROPOSED.md), then polish in P5. Never cut P0, P1, P2, P3, P4 (**[DLQ]** including P4b retry, DLQ and redrive, since the mentor asked for it), P7's tests, or P9's presentation alignment. If P4b is under pressure, the minimum acceptable version is: retry with backoff, dead letter on exhaustion, operator list, redrive, and tests for those four. The UI polish of the dead-letter screen may be reduced, but the API must be complete.

## 6. Definition of ready for each phase

- Previous phase exit gate is PASS in its phase report.
- The phase's task file in `10_phase_tasks/` has been read.
- Working tree is clean (all previous work committed) and the guardrail script passes.
- Docker stack still builds if the phase changes containers.

## 7. Definition of done for each phase

- Every task in the phase file is ticked with its test evidence.
- Every acceptance criterion listed for the phase is PASS in the phase report.
- Guardrail checklist complete with no FAIL.
- Phase report saved in docs/phase-reports/, and project state updated.
- Commit tagged (for example `p2-complete`).

## 8. [DLQ] Revision 2: change summary and follow-up edits

### 8.1 New acceptance criteria (add to the acceptance file)

| ID | Criterion |
|---|---|
| AC-DLQ-1 | A failed delivery is retried automatically with exponential backoff, up to `DELIVERY_MAX_ATTEMPTS`, and succeeds if a later attempt works. No duplicate Delivery rows are created. |
| AC-DLQ-2 | A delivery that exhausts its attempts becomes `DEAD`, exactly one DeadLetter is recorded with the final error and attempt count, and an audit row is written. |
| AC-DLQ-3 | An operator can list open dead letters and redrive one; redrive is idempotent, is refused (409) for a resolved alert, is forbidden to student and staff roles, and is audited. |
| AC-DLQ-4 | A delivery failure for one recipient does not block other recipients and does not roll back or hide the alert; the response summary shows delivered, retrying, dead and cancelled counts. Student and staff responses expose no delivery error text. |
| AC-DLQ-5 | The AWS documents describe the SQS delivery queue, redrive policy, DLQ, alarm and redrive path, labelled PROPOSED, with sources and dates for any price or limit, and map each MVP component to its AWS counterpart. |

### 8.2 Guardrails touched

- G1, G2, G4 (human gate): unchanged and re-asserted. Retry and redrive never create or approve alerts. The guardrail script gains an import check for `retry.py` and `dead_letters.py`.
- G8 (no AWS SDK import): unchanged. The MVP retry and DLQ are database-backed; SQS appears only in documents.
- Config guard: `FAULT_INJECTION_ENABLED` refused outside development.
- AC-GATE-3 route enumeration: now includes the two new routes.

### 8.3 Other files that must be updated to match this plan

1. `10_phase_tasks/`: add P4b tasks (models and migration, retry service, dead-letter service, routes, tests); add the P5 dead-letter screen tasks; add the P7 fault-injection tasks; add the P8 DLQ documentation tasks; add the P9 trace rows.
2. `11_TOP_TASK_LIST.md`: add the checklist items for AC-DLQ-1 to AC-DLQ-5 and the new ADR.
3. Acceptance file: add the AC-DLQ criteria in 8.1.
4. `docs/adr/ADR-019-delivery-retry-dlq.md` (numbered `ADR-019` since `ADR-007` in `context/13_DECISIONS.md` is already assigned to phase P9): record the state model, backoff parameters, redrive and cancel rules, and the choice of a database-backed MVP with an SQS design for AWS.
5. `docs/architecture.md`, `docs/demo-script.md`, `docs/aws/*`, `docs/presentation-trace.md`: update as described in P4b, P7, P8 and P9.
6. Pitch deck: add one slide or one section showing the failure path (delivery fails, retries, DLQ, operator redrive) and keep the claim honest: the MVP demonstrates the behaviour locally, and SQS and CloudWatch are the proposed AWS implementation.
