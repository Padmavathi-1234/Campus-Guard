# 09. Detailed implementation plan

This is the plan of record for building CAMPUSGUARD. It states the order of work, why that order, what each phase delivers, how it is verified, and what could go wrong. The task-level detail is in `10_phase_tasks/`, and the checklist is in `11_TOP_TASK_LIST.md`.

## 1. Strategy

1. **Vertical slices, not horizontal layers.** Each phase delivers a working piece of the workflow that can be demonstrated and tested, instead of building all models first and all screens last.
2. **Backend first, then UI.** The API carries every rule and every test. The UI is built on a stable API.
3. **Guardrails from the first commit.** The guardrail script and the config guard exist in P0 so violations are caught early.
4. **Core before stretch.** The core demo is protected: stretch work starts only when the core passes all tests, and a broken demo always outranks a new feature.
5. **Docker from the start.** A containerised skeleton runs in P0, so every later phase is tested in the same environment the judges will use.
6. **Honest documentation as we go.** Each phase updates docs and the AI assistance record, so the final pitch matches reality.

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
      routers/   auth.py  users.py  zones.py  incidents.py  alerts.py  acks.py  audit.py  health.py
    tests/       conftest.py  test_health.py  test_config_guard.py  test_auth_rbac.py  test_rbac_matrix.py
                 test_incidents.py  test_decisions_alerts.py  test_gate_bypass.py  test_alerts_flow.py
                 test_acks.py  test_responses.py  test_audit.py  test_ports.py  test_seed.py
                 test_end_to_end.py  test_stretch_*.py
  frontend/
    Dockerfile  nginx.conf  package.json  vite.config.js  tailwind.config.js  index.html
    src/
      main.jsx  App.jsx  index.css
      api/client.js  api/endpoints.js
      auth/AuthContext.jsx  auth/RequireRole.jsx  auth/storage.js
      components/  SeverityBadge.jsx  StatusBadge.jsx  ErrorBanner.jsx  Layout.jsx  EmptyState.jsx
      pages/login/LoginPage.jsx
      pages/student/  ReportForm.jsx  MyReports.jsx  ActiveAlerts.jsx
      pages/staff/    StaffHome.jsx (reuses student components with staff copy)
      pages/operator/ Queue.jsx  DecisionPanel.jsx  AlertComposer.jsx  ActiveAlertsOps.jsx  ResponseView.jsx  AuditView.jsx
    tests/   setup.js  guards.test.jsx  reportForm.test.jsx  ackButton.test.jsx  alertComposer.test.jsx
  scripts/   dev.sh  reset_db.sh  check_guardrails.sh  smoke.sh  offline_check.sh  seed_check.sh
  docs/
    architecture.md  demo-script.md  AI_ASSISTANCE.md  presentation-trace.md
    adr/        ADR-001-stack.md ... (one per decision)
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
| P4 | Fan-out, acknowledgement and response | The core of the problem statement: display and acknowledge | Deliveries, active alerts, acknowledgement, updates, resolve, responses |
| P5 | Frontend MVP | Makes the whole workflow usable for judges | Three role areas wired to the API, guards, states |
| P6 | Stretch (chosen items) | Adds depth only after the core is proven | Assistance, duplicates, zone filter, safety updates |
| P7 | Hardening, Docker final, demo | Turns the build into a reliable demo | Tests green, container hardening, scripts, demo script executed |
| P8 | AWS blueprint (documentation) | Hackathon requires an AWS architecture; docs follow a stable build | PROPOSED architecture, IAM examples, mapping, cost model |
| P9 | Final alignment and submission readiness | Ensures deck, docs and build agree | Presentation trace, final report, sign-off |

## 4. Phase details

### P0 Foundation and Docker skeleton
- **Build:** repo layout (section 2); FastAPI app factory with /health; config with APP_ENV guard; JSON logging; requirements pinned; Vite React app with Tailwind and route shells; ADR-001 stack decision; Dockerfiles for both services; docker-compose.yml; nginx.conf; Makefile; .env.example; guardrail script; README run section.
- **Verify:** health test; config guard test; `docker compose up --build` gives both services healthy; smoke test passes; guardrail script passes.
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

### P4 Fan-out, acknowledgement and response
- **Build:** Delivery, Acknowledgement, AlertUpdate models; NotificationPort and InAppNotifier (one Delivery per in-scope user in the same transaction as the alert); port stubs raising NotImplementedError; active alerts with scope; acknowledge (idempotent); updates; status change; response summary; audit list with filters; end-to-end test.
- **Verify:** AC-CORE-1, AC-FAN-1 to AC-FAN-3, AC-ACK-1 to AC-ACK-3, AC-OPS-1, AC-OPS-2, AC-RBAC-4, AC-RBAC-5 complete.
- **Risks:** fan-out counts wrong for campus-wide alerts; race conditions on acknowledgement (use a unique constraint and handle IntegrityError as idempotent success). Mitigate with tests.
- **Exit:** AC-CORE-1 passes; the whole backend works end to end through the API.

### P5 Frontend MVP
- **Build:** API client; login; auth context; RequireRole guard; student and staff screens (report form, my reports, active alerts with acknowledge); operator screens (queue with decision panel, alert composer, active alerts with update and resolve, response view, audit view); states and error banners; labels and keyboard support.
- **Verify:** AC-UI-1 to AC-UI-4; AC-CORE-2 begins (walkthrough log).
- **Risks:** UI drifting from API rules; silent failures. Mitigate with tests for states and the walkthrough.
- **Exit:** three-role walkthrough completes in the browser through Docker.

### P6 Stretch (chosen items only)
- **Build order (default):** assistance requests; duplicate grouping; zone filter; safety updates. The team may reorder in ADR-006.
- **Verify:** AC-STR-1 to AC-STR-4 for each attempted item; core demo unchanged.
- **Risks:** scope creep and destabilising the core. Mitigate by finishing one item fully before starting the next, and by running the full suite after each.
- **Exit:** each attempted item passes; NOT ATTEMPTED items listed as such in the report.

### P7 Hardening, Docker final and demo
- **Build:** rate limit on login; consistent error bodies; no stack traces outside development; container hardening (non-root, healthchecks, volume persistence); scripts (reset, smoke, offline check); demo script executed on a reset database; content review against G10.
- **Verify:** AC-DOCKER-1 to AC-DOCKER-4, AC-OPS-3, AC-GATE-3 (full route enumeration), AC-UI-4, AC-CORE-2, AC-GR-2.
- **Risks:** demo fragility; untested failure modes. Mitigate with the restart test and the walkthrough log.
- **Exit:** full test pass in the container; demo log saved.

### P8 AWS blueprint (documentation)
- **Build:** docs/aws/PROPOSED.md (six layers, services, core flow with the human gate explicit); docs/aws/iam/*.json (one policy per function, least privilege, placeholders for ARNs, labelled NOT APPLIED); docs/aws/mapping.md (MVP component to AWS service); docs/aws/cost-model.md (assumptions, unit prices with sources and dates, free-tier notes, SMS caveat, pricing calculator step).
- **Verify:** AC-AWS-1 to AC-AWS-4; G8 (no AWS SDK import); G13 review.
- **Risks:** AWS claims without sources; stale prices. Mitigate by recording source URLs and retrieval dates and by re-verifying before submission.
- **Exit:** docs reviewed; every AWS claim labelled or sourced.

### P9 Final alignment and submission readiness
- **Build:** docs/presentation-trace.md mapping each deck section and claim to a document, a test or a reference; check the deck figures against the cost model and the build; confirm the local stack named in the deck matches the build; check references resolve; history secret scan; final demo run; final phase report; final project state summary; AI assistance record completed.
- **Verify:** AC-PRES-1, AC-PRES-2, AC-DISC-1, AC-GR-1, AC-GR-2; full top task list ticked; demo executed.
- **Risks:** deck and build drifting apart in the last hours. Mitigate by running this check early, not last.
- **Exit:** sign-off per 06 section 13.

## 5. Timeline guidance

The hackathon timeline is set by the organisers and is not in this folder. Size phases against the time left. If time runs short, cut in this order: P6 stretch items (keeping one if the core is safe), then P8 detail (keeping the required AWS sections), then polish in P5. Never cut P0, P1, P2, P3, P4, P7's tests, or P9's presentation alignment.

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
