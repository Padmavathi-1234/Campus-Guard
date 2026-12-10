# 05. Target final state

The project is finished when everything below is true. This is the definition of done for the whole project, not just the MVP.

## 1. The running system

1. `docker compose up --build` starts the backend and frontend on a clean machine with no AWS account and no internet access after the build.
2. The app is reachable at http://localhost:8080. Health is reported at /api/health.
3. A development reset (`make reset`) recreates the database and seeds demo accounts. Production mode (`APP_ENV=production`) refuses to seed.
4. Three demo accounts work: one student, one staff, one operator. Their passwords come from the environment and are printed once in development only.

## 2. Functional end state (core, must be complete)

- **Login and roles:** each role sees only the screens and data it is allowed to see; the server rejects other requests with 403 even when called directly.
- **Report:** a student or staff member submits an incident with type, zone, location detail, description and suggested severity. The report appears as pending. Nothing else changes.
- **My reports:** the reporter sees the status of their own reports only.
- **Verification queue:** the operator sees pending reports, including reporter identity, and records approve or reject with an optional note.
- **Alert creation:** the operator creates an alert only from an approved incident, sets severity and instructions, and chooses a zone or campus-wide. A pending or rejected incident is refused with a clear message.
- **Fan-out:** creating an alert creates one delivery record per user in scope. Zone A users never receive zone B alerts. Campus-wide alerts reach everyone.
- **Active alerts:** users see active alerts for their zone and campus-wide alerts, with type, location (zone), severity and instructions.
- **Acknowledge:** a user acknowledges an alert once; repeated presses are harmless; the acknowledgement is visible to the operator.
- **Operator response view:** counts of deliveries and acknowledgements per alert; updates can be posted; alerts can be resolved; resolved alerts stop accepting acknowledgements.
- **Audit log:** every privileged action appears in the operator's audit view.

## 3. Stretch end state (only items the team chose, each fully tested)

- Assistance requests from users on an alert, visible to operators.
- Duplicate grouping: an operator marks a report as a duplicate; duplicates cannot become alerts.
- Zone filter in the operator views.
- Voluntary safety updates that are separate from alerts and create no broadcast.

## 4. Quality end state

- All acceptance criteria in `06_ACCEPTANCE_CRITERIA.md` pass, and the evidence is recorded in the project state.
- Backend tests, frontend tests, lint and the guardrail script all pass in the container and on the host.
- No guardrail violated (see `07_GUARDRAILS.md`).
- No console errors in the browser during the demo.
- The UI works at common laptop widths and with keyboard navigation.

## 5. Documentation end state

- `README.md`: what the project is, how to run it with Docker, how to run it without Docker, how to test, how to reset, the demo accounts, and the statement that the MVP does not call AWS.
- `docs/architecture.md`: the layered architecture and workflow, matching `04_ARCHITECTURE.md`.
- `docs/aws/PROPOSED.md`, `docs/aws/iam/*.json`, `docs/aws/mapping.md`, `docs/aws/cost-model.md`: every AWS statement labelled PROPOSED with a source.
- `docs/adr/`: decisions recorded.
- `docs/demo-script.md`: the demo steps and expected results.
- `docs/phase-reports/`: one report per completed phase.
- `docs/AI_ASSISTANCE.md`: the AI assistance record for disclosure.

## 6. Presentation alignment end state

- Every feature claimed in the pitch is demonstrable in the running system, or it is labelled as proposed.
- Every AWS service named in the deck appears in the proposed architecture document with the same responsibility.
- Every number in the deck (cost, counts, durations) matches the cost model and is labelled as an estimate with its source.
- The local stack named in the deck (React.js, Tailwind CSS, Python FastAPI, SQLite, REST APIs) is exactly what the build uses, plus Docker for packaging.
- References in the deck resolve to real sources listed in `20_reference/REFERENCES.md`.

## 7. What "finished" is not

- It is not "all stretch items built". Stretch items are optional and must not destabilise the core.
- It is not "deployed to AWS". Deployment is out of scope.
- It is not "every idea implemented". Improvements the agent proposes are welcome only if they pass the guardrails and the acceptance criteria and are logged.
