# 14. Demo script (what the judges will see)

Target length: about 5 minutes. Everything runs locally with `make up`; no internet is needed after the build. Demo accounts are development-only and are printed by `make seed` (or set from SEED_PASSWORD).

## Setup (before judges arrive)

1. `make reset` (development only), then `make up`.
2. Open http://localhost:8080.
3. Open a second browser window (private mode) for the second role, and a third for the operator.
4. Keep `docs/aws/PROPOSED.md` and the architecture diagram in the deck ready for the architecture part.

## Steps

| # | Actor | Action | Expected result | Maps to |
|---|---|---|---|---|
| 1 | Student (Hostel A) | Log in; open Report form; submit a fire report at Hostel A with severity suggestion high and a short location detail | "Report submitted, status: pending". No alert is visible to anyone | AC-GATE-1, G1 |
| 2 | Student (Hostel A) | Open My reports | The new report shows pending | AC-CORE-2 |
| 3 | Student (Library) | Open Active alerts | Empty, or only alerts for Library and campus-wide | AC-FAN-2, G4 |
| 4 | Operator | Log in; open Verification queue | The pending report appears with type, zone, suggested severity and reporter name (visible to operator only) | G11 |
| 5 | Operator | Reject a second, unsuitable report with a note | Status becomes rejected; it cannot become an alert | AC-GATE-2 |
| 6 | Operator | Approve the fire report with a note | Status becomes approved | AC-GATE-2 |
| 7 | Operator | Open Alert composer; try to pick a rejected incident | Composer refuses it and explains why (409 message) | AC-GATE-2, AC-UI-2 |
| 8 | Operator | Create alert: type fire, zone Hostel A, severity high, instructions "Leave the building by the stairs. Do not use lifts." | Alert active; response view shows deliveries for Hostel A users only | AC-ALERT-1, AC-FAN-1 |
| 9 | Student (Hostel A) | Open Active alerts | The alert appears with type, zone, severity (text and colour) and instructions. Press Acknowledge. The button changes to Acknowledged. Press again: no change, no error | AC-ACK-1, AC-ACK-2 |
| 10 | Student (Library) | Open Active alerts | The Hostel A alert does not appear (zone scope) | AC-FAN-2, AC-RBAC-4 |
| 11 | Staff (Hostel A) | Acknowledge the same alert | Acknowledgement recorded; response counts update | AC-OPS-1 |
| 12 | Operator | Open Response view | Shows deliveries count and acknowledgement count for the alert; post an update; then resolve the alert | AC-OPS-1, AC-OPS-2 |
| 13 | Student (Hostel A) | Try to acknowledge the resolved alert (refresh page, press if visible) | Refused with a clear message (409) | AC-ACK-3 |
| 14 | Operator | Open Audit log | Shows the decisions, alert creation, acknowledgement and resolve actions with actor and time | AC-RBAC-5, G6 |
| 15 | Anyone | Open browser developer tools network tab; try a student token on an operator endpoint with curl (show 403) | 403 from the server, not only the UI | AC-RBAC-2, G3 |
| 16 | Presenter | Show `docs/aws/PROPOSED.md` and the layered diagram; explain the proposed AWS services and the human gate | Clearly labelled proposed; no claim of deployment | AC-AWS-1, G13 |

## Stretch segment (only if built and tested)

- Assistance request from Hostel A student on the alert; operator sees the open request.
- Duplicate report marked as duplicate; duplicate cannot be converted to an alert.
- Zone filter on the operator queue.

## Fallbacks

- If the browser fails: run the same flow through the API with the prepared curl script (`scripts/demo_api.sh`), which exercises steps 1 to 15.
- If Docker fails on the demo machine: run the backend with uvicorn and the frontend with `npm run dev` per README, and use the same accounts.
- Never improvise a feature live. Say what is proposed instead.

## What to say about AWS

"The local MVP runs without any cloud account, and it does not call AWS. The AWS design is a proposed production architecture: Cognito, API Gateway, Lambda, DynamoDB, EventBridge, SNS, S3 for optional attachments and CloudWatch. We have not deployed it, and SMS delivery is not part of the MVP."

## Things not to say

- "It sends SMS." "It is on AWS." "It prevents emergencies." "It guarantees delivery." "Competitors lack this." Any unsourced percentage or saving.
