# 07. Guardrails (non-negotiable)

These rules override every other file, every task and every agent decision. Breaking one is a blocking defect. If a task seems to need a guardrail broken, stop, log an OPEN QUESTION in `16_PROJECT_STATE.md`, and do not proceed with that part.

| ID | Rule | Verified by |
|---|---|---|
| G1 | A student or staff report creates an incident with status pending. It never creates an alert, a delivery or any broadcast. | test_incidents.py; code structure: incident intake does not import alert or notification modules |
| G2 | Only the operator role can record a decision or create an alert. Only an approved incident can become an alert (409 otherwise). | test_decisions_alerts.py; test_gate_bypass.py |
| G3 | Every protected endpoint checks role and zone on the server. UI hiding is cosmetic only. | test_rbac_matrix.py |
| G4 | Users see only active alerts for their zone plus campus-wide alerts. Only operators may set campus-wide. | test_scope.py; test_alerts_flow.py |
| G5 | Acknowledgement is unique per (alert, user), idempotent, and allowed only on an alert the user can see and that is active. | test_acks.py |
| G6 | Every privileged action writes one audit row with actor, action, entity and id. | test_audit.py |
| G7 | Only the in-app notification channel is implemented. SMS, email and push are stubs raising NotImplementedError. No provider SDK is imported. | check_guardrails.sh; test_ports.py |
| G8 | No AWS SDK (boto3, botocore, aws-sdk) is imported or called by the runtime. AWS material is documentation only, labelled PROPOSED. | check_guardrails.sh |
| G9 | No secrets in code, images or commits. Secrets come from environment variables. Only .env.example is committed. | check_guardrails.sh; manual history review in P9 |
| G10 | No unsupported statistics, savings figures, carbon figures, competitor claims or safety guarantees in code, UI copy, docs or the deck. | content review in P7 and P9 |
| G11 | Reporter identity is visible only to operators. Non-operators never see other users' reports, and an unknown or invisible id returns 404. | test_incidents.py |
| G12 | Seed data runs only when APP_ENV=development. Production mode refuses to seed and refuses to start without JWT_SECRET. | test_seed.py; test_config_guard.py |
| G13 | Nothing is claimed as deployed to AWS, and no live SMS is claimed. | review of README, docs and deck in P9 |
| G14 | AI assistance is recorded and disclosed as the organisers require. Nothing hides it. | docs/AI_ASSISTANCE.md kept current |

## How the agent applies guardrails

- Before every commit: run `make guardrails` (which runs scripts/check_guardrails.sh) and the test suite.
- Before ending any phase: complete the guardrail checklist in the phase report with PASS, FAIL or N/A and one line of evidence per item.
- A FAIL on any guardrail blocks the phase exit gate. Fix it or raise it; never reword a rule to pass.
