# 01. Project context

## 1. The project in one paragraph

CAMPUSGUARD (full name: CAMPUSGUARD, Intelligent Campus Emergency Coordination System) is a student-centric emergency coordination platform for a campus. Students and staff report incidents. Authorised operators verify those reports, approve or reject them, and publish official emergency alerts with an incident type, location and severity. Alerts reach only the affected campus zones. Users acknowledge alerts or request assistance, and operators see the responses in one place. Tagline: **"Beyond Alerts. Towards Coordinated Safety."**

It is our entry for **AWS Archathon 2026**, organised by the AWS Student Builder Group (SBG) at Indore Institute of Science and Technology (IIST), for **Problem Statement 4: Campus Emergency Alert Hub** (Domain: Campus Safety; Category: Pub/Sub and Access Control).

## 2. Why we are building it

Campus emergency communication is more than sending a notification. The real problem has four parts:
- Communication is fragmented across channels, so nobody has one record of who was reached.
- Incident reports arrive informally and are not verified before the community sees them.
- Organisers cannot see who acknowledged an alert or who needs help.
- Alerts are sometimes sent to everyone, not to the people affected.

CAMPUSGUARD solves this by linking the whole lifecycle (report, verify, alert, acknowledge, monitor) in one workflow with a mandatory human approval step. The central safety principle is that **a student report never triggers an official broadcast by itself**.

Why it matters for the hackathon: the judges want an architecture that is technically sound, a working local MVP of the core workflow, and an honest feasibility and impact story. We are building to meet exactly that.

## 3. Who it is for

| Persona | Needs | Can do |
|---|---|---|
| Student | Quick way to report, clear alerts for own zone, confirm they have seen an alert | Submit reports, view own reports, view active alerts, acknowledge, request assistance (stretch) |
| Staff | Same as student, plus confidence that a report reached the right people | Same as student |
| Authorised Operator | Verify reports fast, publish accurate alerts, see responses, keep an audit trail | Verify and decide, create alerts from approved incidents, post updates, resolve, see response summary, audit log |

Accounts for operators are created by a seed (development) or by another operator. Self-registration as operator is not allowed.

## 4. What the MVP must demonstrate (from the official problem statement)

The official Problem Statement 4 says: authorised operators broadcast alerts with type, location and severity; users view active alerts and acknowledge them; teams design role-based access and alert fan-out on AWS and build a local MVP to create, display and acknowledge alerts.

So the MVP must demonstrate, end to end:
1. Role-based access (student, staff, operator).
2. Incident reporting (the input side).
3. Operator approval (the human gate).
4. Alert creation with type, location (zone) and severity.
5. Alert display to the right users (zone scope).
6. Alert acknowledgement.

Stretch items (only after the core is solid and tested): assistance requests, duplicate grouping of reports, zone filter for operators, voluntary safety updates.

## 5. What we decided (and must not drift from)

These decisions are settled. Changing one requires a logged decision in `13_DECISIONS.md` and a reason.

- **Local MVP stack:** React.js frontend with Tailwind CSS; Python FastAPI backend; SQLite database; REST APIs between frontend and backend. (Stated in our presentation.)
- **Packaging:** Docker and Docker Compose, so the whole system runs with one command on any machine. No cloud account needed.
- **Notifications in the MVP:** in-app only. SMS, email and push are interfaces with stub implementations. We do not claim live SMS delivery.
- **AWS architecture:** a proposed production design using Amazon Cognito, Amazon API Gateway, AWS Lambda, Amazon DynamoDB, Amazon EventBridge, Amazon SNS, Amazon S3 (optional attachments) and Amazon CloudWatch. It is documented, labelled PROPOSED, and not deployed.
- **Human approval gate:** mandatory before any alert exists.
- **Access control:** enforced on the server for every endpoint. The UI hiding of controls is cosmetic only.
- **Zones:** a configured list (for example Hostel A, Academic Block, Library, Canteen, Sports Ground). Marked illustrative until the campus confirms.
- **Honesty:** no unsupported statistics, savings figures, carbon claims, competitor claims or safety guarantees.

## 6. What already exists (outside the code)

These deliverables already exist from earlier work and must stay aligned with the build:
- **Pitch deck, 18 slides** (`CAMPUSGUARD_AWS_Archathon_2026.pptx`, and a v2 in the reference format). Sections: problem, idea, how it fixes the problem, differentiation, architecture, AWS services, RBAC and fan-out, build plan, feasibility, risks, cost, impact, references, closing.
- **Six-slide deck** built on the official template `AWS_ARCHATHON_PPT_TEMPLATE_1.pptx` (Title, The Idea, The Blueprint, AWS Services and How we'll build it, Will It Hold Up, Why It Matters with references).
- **Implementation plan PDF** (`CAMPUSGUARD_Implementation_Plan.pdf`) with guardrails and phase prompts. This folder supersedes its prompts; the PDF remains a reference.

Key figures used in the deck (must stay consistent unless re-sourced): estimated AWS production cost is about $1.65 per month for a small campus (2,000 monthly active users, 500 SMS on the local India route); the same SMS on the international route would be about $34.50 per month; the local prototype costs $0. These come from AWS pricing pages retrieved December 2026 and must be re-verified with the AWS Pricing Calculator before submission.

## 7. Presentation and disclosure rules from the organisers

- The presentation must be primarily text-based and editable. No AI-generated images, stock photographs or decorative backgrounds.
- Architecture and workflow diagrams must be editable shapes, not flattened images.
- Do not disguise AI assistance or bypass any organiser disclosure rule. Any AI-assisted development must be disclosed as the organisers require. The agent must record AI assistance in `16_PROJECT_STATE.md` so the team can declare it.

## 8. Team and open items

- Team name used so far: **CAMPUSGUARD**. The registered team name must be confirmed by the team.
- Team member names: to be confirmed by the team (not invented in any file).
- Zone list: illustrative until the campus confirms.
- Stretch order: proposed as assistance requests, duplicate grouping, zone filter, safety updates. Needs team agreement.

## 9. Success in one sentence

A judge can run one command, open the app, see three roles work through the full report-to-acknowledgement workflow with the approval gate enforced, read an AWS architecture that is honestly labelled as proposed, and find every claim in the pitch backed by the working system or a cited source.
