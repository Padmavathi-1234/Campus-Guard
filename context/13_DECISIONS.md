# 13. Decision log

Each entry: ID, date, decision, reason, status. Add new entries at the bottom. Never delete an entry; supersede it with a new one that names the old ID.

| ID | Decision | Reason | Status |
|---|---|---|---|
| ADR-001 | Stack: React.js with Vite and Tailwind CSS; Python 3.12 with FastAPI; SQLite via SQLAlchemy; REST APIs; Docker and Compose for packaging | Matches the stack stated in our deck; runs offline; packaging gives one-command reproducibility | Accepted |
| ADR-002 | MVP notifications are in-app only. SMS, email and push are interfaces with stubs that raise NotImplementedError | Avoids unverified delivery claims and provider cost; required by G7 | Accepted |
| ADR-003 | The AWS architecture is documented only and labelled PROPOSED; nothing is deployed and the MVP never calls AWS | Hackathon honesty rules; the design is proven by the local MVP and the docs | Accepted |
| ADR-004 | Human approval gate is mandatory for every alert (no auto-broadcast from reports) | Core safety principle; G1 and G2 | Accepted |
| ADR-005 | Zones come from configuration and are illustrative until the campus confirms | Avoids inventing campus geography | Accepted |
| ADR-006 | Stretch order: assistance requests, duplicate grouping, zone filter, safety updates | Assistance requests strengthen the acknowledgement story most | Proposed, team to confirm |
| ADR-007 | A final phase P9 (alignment and submission readiness) is added to the earlier P0 to P8 plan | Judges check that the deck and the build agree; this must be an explicit gate | Accepted |
| ADR-008 | Docker packaging uses non-root containers, a named volume for SQLite, nginx serving the built frontend and proxying /api to the backend | Reproducible demo; no secrets in images; backend not exposed on host | Accepted |
| ADR-009 | Acknowledgement uniqueness is enforced by a database unique constraint, and an IntegrityError from a concurrent duplicate is treated as an idempotent success | Race-safe idempotency | Accepted |
| ADR-010 | Operator accounts are created only by seed (development) or by another operator; no self-registration as operator | Limits privilege escalation | Accepted |

## Agent decision authority (summary; full table in 12_AGENT_OPERATING_MODEL.md section 5)

- Agent may decide alone: internal names, file structure, test structure, UI layout and copy within G10, minor in-stack dependencies recorded in a new ADR, safe internal improvements that keep every rule.
- Agent must ask the team: stack changes, new runtime services, guardrail or acceptance changes, stretch order changes, team name and members, zone names, anything touching AWS deployment.

## Template for a new entry

```
| ADR-0NN | <decision in one sentence> | <reason, citing guardrail or criterion IDs where relevant> | Proposed / Accepted / Superseded by ADR-0MM |
```
