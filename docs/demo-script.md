# CAMPUSGUARD Demo Script

Target length: about 5 minutes. Everything runs locally with `make up`; no internet is needed after the build. Demo accounts are development-only and are printed by `make seed` (or set from `SEED_PASSWORD`).

## Setup (before judges arrive)

1. `make reset` (development only; refuses unless `APP_ENV=development` is set in `.env`), then confirm `docker compose ps` shows `backend` and `frontend` healthy.
2. Open `http://localhost:8080`.
3. Open a second browser window (private mode) for the second role, and a third for the operator.
4. Keep `docs/aws/PROPOSED.md` ready for the architecture walkthrough once P8 is completed.

## Core Three-Role Walkthrough (Steps 1–16)

| # | Actor | Action | Expected result | Maps to |
|---|---|---|---|---|
| 1 | Student (Hostel A) | Log in (`student@campusguard.local`); open **Submit report**; submit a fire report at Hostel A with severity suggestion `high` and a short location detail | `"Report submitted, status: pending"`. Zero alerts or deliveries are created | AC-GATE-1, G1 |
| 2 | Student (Hostel A) | Open **My reports** | The new report shows status `pending` | AC-CORE-2 |
| 3 | Student (Library) | Open **Active alerts** | Empty, or only alerts for Library and campus-wide | AC-FAN-2, G4 |
| 4 | Operator | Log in (`operator@campusguard.local`); open **Verification queue** | The pending report appears with type, zone, suggested severity, and reporter name (visible to operator only) | G11 |
| 5 | Operator | Reject a second, unsuitable report with a note | Status becomes `rejected`; it cannot become an alert | AC-GATE-2 |
| 6 | Operator | Approve the fire report with a note | Status becomes `approved` | AC-GATE-2 |
| 7 | Operator | Open **Alert composer**; check a `rejected` or `pending` incident | Composer stays disabled / API returns `409` if called directly | AC-GATE-2, AC-UI-2 |
| 8 | Operator | Create alert: type `fire`, zone `Hostel A`, severity `high`, instructions `"Leave the building by the stairs. Do not use lifts."` | Alert `active`; **Response view** shows deliveries for Hostel A students and staff only | AC-ALERT-1, AC-FAN-1 |
| 9 | Student (Hostel A) | Open **Active alerts** | Alert appears with type, zone, severity (text + badge), and instructions. Click **Acknowledge**: button changes to acknowledged; repeat call is idempotent | AC-ACK-1, AC-ACK-2 |
| 10 | Student (Library) | Open **Active alerts** | The Hostel A alert does not appear (zone scope) | AC-FAN-2, AC-RBAC-4 |
| 11 | Staff (Hostel A) | Log in (`staff@campusguard.local`); acknowledge the same alert | Acknowledgement recorded; response counts update | AC-OPS-1 |
| 12 | Operator | Open **Response view** | Shows `DeliveryHealthBadge` counts (delivered, retrying, dead, cancelled) and acknowledgement count; post an update; then resolve the alert | AC-OPS-1, AC-OPS-2 |
| 13 | Student (Hostel A) | Try to acknowledge the resolved alert | Refused with a clear `409` message | AC-ACK-3 |
| 14 | Operator | Open **Audit log** | Shows decisions, alert creation, acknowledgements, updates, and resolve actions with actor and time | AC-RBAC-5, G6 |
| 15 | Anyone | In a terminal or browser dev tools, call an operator route (`GET /api/incidents`) using the student token | Server returns `403` (enforced server-side, not just UI hiding) | AC-RBAC-2, G3 |
| 16 | Presenter | Explain the proposed AWS architecture and human approval gate | Clearly labelled **PROPOSED**; no claim of AWS deployment or live SMS | AC-AWS-1, G13 |

## Delivery Retry and Dead-Letter Queue (DLQ) Moment

Demonstrates how CAMPUSGUARD handles failed deliveries without dropping alerts or bypassing the human approval gate (`ADR-019`, `AC-DLQ-1`..`AC-DLQ-4`):

1. In a development-only environment (`APP_ENV=development`), enable `FAULT_INJECTION_ENABLED=true` and `RETRY_WORKER_ENABLED=true` (production refuses `FAULT_INJECTION_ENABLED=true` at startup).
2. Operator approves a report and publishes an alert.
3. Dispatch fails for the recipient without hiding or rolling back the alert; retries run with exponential backoff up to `DELIVERY_MAX_ATTEMPTS`.
4. After exhaustion, the delivery moves to `DEAD` and appears on the operator **Dead letters** screen (`GET /dead-letters`), while student/staff responses expose zero internal error details.
5. Clear `FAULT_INJECTION_ENABLED=false` (restart backend; pending retries resume from DB state), then click **Redrive** (`POST /dead-letters/{id}/redrive`) on the **Dead letters** screen and confirm delivery succeeds and is audited (`dead_letter.redrive`).

## Stretch Segment (P6, #48–#51)

1. **Assistance requests (`#48`):** A Hostel A student submits an assistance request on the active alert (`POST /alerts/{id}/assist`); the operator sees the open request count and handles it (`PATCH /alerts/assist/{id}`).
2. **Duplicate grouping (`#49`):** Operator marks a same-zone pending report as a duplicate (`POST /incidents/{id}/duplicate`); confirm it cannot become an alert (`409`).
3. **Zone filter (`#50`):** Operator filters the verification queue and alert lists by zone; student/staff zone filters still refuse cross-zone queries (`403`).
4. **Voluntary safety updates (`#51`):** Operator publishes a standalone safety update (`POST /safety-updates`); confirm it appears in `SafetyUpdatesPanel` and creates zero incidents, alerts, or deliveries.

## Fallbacks

- **API-only fallback:** Run `BASE_URL=http://localhost:8080/api SEED_PASSWORD=<password> bash scripts/demo_api.sh` to execute steps 1–15 via `curl`.
- **No-Docker fallback:** Run `bash scripts/dev.sh` (or start `uvicorn app.main:app` in `backend/` and `npm run dev` in `frontend/`) with the same seeded accounts.
- Never improvise an unbuilt feature live; describe what is proposed instead.

## What to say about AWS

> "The local MVP runs without any cloud account, and it does not call AWS. The AWS design is a proposed production architecture: Cognito, API Gateway, Lambda, DynamoDB, EventBridge, SQS with a dead-letter queue, SNS, S3 for optional attachments, and CloudWatch. We have not deployed it, and SMS delivery is not part of the MVP."

## Things not to say

- Never say: *"It sends SMS"*, *"It is deployed on AWS"*, *"It prevents emergencies"*, *"It guarantees delivery"*, or *"Competitors lack this"*.
- Never cite any unsourced statistic, percentage, or cost saving.
