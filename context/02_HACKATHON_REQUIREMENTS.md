# 02. Hackathon requirements and traceability

Source: "AWS Hackathon 2026, Problem Statements" document (organised by AWS Student Builder Group, IIST). Challenge focus: *design an AWS cloud architecture and build a working local MVP of the core workflow.*

## 1. Official Problem Statement 4 (verbatim summary)

- **Title:** Campus Emergency Alert Hub
- **Domain:** Campus Safety
- **Category:** Pub/Sub and Access Control
- **Description:** Authorised operators broadcast alerts with type, location and severity, while users view active alerts and acknowledge them. Teams design role-based access and alert fan-out on AWS and build a local MVP to create, display, and acknowledge alerts.

## 2. What the organisers expect from every team

| # | Expectation | Source |
|---|---|---|
| E1 | An AWS cloud architecture design | Challenge focus; PS-04 "design role-based access and alert fan-out on AWS" |
| E2 | A working local MVP of the core workflow | Challenge focus; PS-04 "build a local MVP to create, display and acknowledge alerts" |
| E3 | Role-based access control | PS-04 keyword "Access Control"; PS-04 description |
| E4 | Alert fan-out (distribution to affected users) | PS-04 "alert fan-out" |
| E5 | Alerts with type, location and severity | PS-04 description |
| E6 | Users can view active alerts and acknowledge them | PS-04 description |
| E7 | Authorised operators broadcast alerts | PS-04 description |
| E8 | Presentation with architecture, feasibility, impact and references | Hackathon presentation requirements as captured in our presentation brief |
| E9 | Presentation primarily text-based and editable; no AI images or decorative backgrounds | Presentation brief rule |
| E10 | Honest disclosure of AI assistance; no bypass of organiser rules | Presentation brief rule |

## 3. Traceability matrix (requirement to where it is met)

| Requirement | Where it is met in the build | Acceptance criterion | Phase |
|---|---|---|---|
| E1 AWS architecture | `docs/aws/PROPOSED.md`, `docs/aws/iam/`, `docs/aws/mapping.md` | AC-AWS-1 to AC-AWS-4 | P8 |
| E2 Working local MVP | Full stack via Docker Compose; demo script | AC-CORE-1, AC-DOCKER-1 | P4, P5, P7 |
| E3 Role-based access | `rbac.py`, role and zone checks on every route | AC-RBAC-1 to AC-RBAC-5 | P1 |
| E4 Alert fan-out | `notifications.py` (InAppNotifier), Delivery rows, zone scope | AC-FAN-1 to AC-FAN-3 | P4 |
| E5 Type, location, severity | Alert model: type copied from incident, zone, severity enum | AC-ALERT-1, AC-ALERT-2 | P3 |
| E6 View and acknowledge | `GET /alerts/active`, `POST /alerts/{id}/acknowledge` | AC-ACK-1 to AC-ACK-3 | P4, P5 |
| E7 Operators broadcast | `POST /alerts` operator-only; decision gate | AC-GATE-1, AC-GATE-2 | P3 |
| E8 Presentation coverage | Deck slides map to sections in `04_ARCHITECTURE.md` and `09_IMPLEMENTATION_PLAN.md` | AC-PRES-1 | P9 |
| E9 Editable, text-based deck | Deck built from editable shapes and text | AC-PRES-2 | P9 |
| E10 AI disclosure | `16_PROJECT_STATE.md` section "AI assistance record" kept current | AC-DISC-1 | every phase, P9 |

## 4. Judging emphases we must cover (from the brief and the pitch)

- Strong AWS technical understanding: serverless, event-driven, least privilege, scalability, reliability, cost optimisation. Named AWS services with what, why and how.
- Practical implementation capability: a working system, not slides only.
- Feasibility: prototype feasibility separated from production readiness; honest limits.
- Risks and mitigations: a risk table with mitigations, and honest limitations.
- Cost: transparent assumptions, sources, regional differences, free-tier notes, SMS caveat.
- Impact: social, economic and environmental value, without unsupported claims.
- References: reliable, verifiable sources with URLs. Research claims cited, our design decisions labelled as ours.

## 5. Things we must not do (judging red flags)

- Claim the AWS system is deployed or that it sends real SMS.
- Claim that competitors lack features.
- Use statistics that cannot be traced.
- Present AI-generated images or stock photos in the deck.
- Hide AI assistance.
