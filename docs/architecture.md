# Architecture

In-repo copy of the architecture that guides the build. The source material is
`context/04_ARCHITECTURE.md`; when the two disagree, the context file wins and this
page is corrected in the same pull request.

## 1. Design principles

1. Business rules live in one place: services hold them, routers are thin HTTP, React
   components only display and call the API.
2. The human gate is structural: report intake cannot reach alert or notification code;
   an operator decision is the only path to an alert.
3. Every external capability sits behind a port. Only the in-app implementation exists;
   other channels are stubs that raise `NotImplementedError` (G7).
4. Serverless-ready shape: each workflow step is a service function that could become
   one Lambda later, and the data access patterns map to DynamoDB keys.
5. Least privilege: each role sees only what it needs and each service touches only the
   tables it owns.

## 2. Six layers

| Layer | Responsibility | Local MVP (built) | AWS production (PROPOSED, not deployed) |
|---|---|---|---|
| 1. User interface | Student, staff and operator screens; role routes | React + Tailwind SPA served by nginx | Static web hosting, same screens |
| 2. Authentication and API | Login, token issue and check, role and zone claims, validation, rate limiting | FastAPI routers; JWT HS256; bcrypt hashes | Cognito user pool with Student/Staff/Operator groups; API Gateway with a Cognito authorizer |
| 3. Application processing | Intake, verification, decision, alert creation, fan-out, acknowledgement, assistance, updates, audit | Python service modules | One Lambda per workflow step, each with a least-privilege role |
| 4. Data | Users, zones, incidents, decisions, alerts, deliveries, acknowledgements, audit | SQLite via SQLAlchemy; Alembic migrations | DynamoDB tables; S3 for optional attachments via pre-signed URLs |
| 5. Events and notification | Fan-out of approved alerts to in-scope users; delivery status | `NotificationPort` with `InAppNotifier` writing `Delivery` rows | EventBridge rule per zone on `AlertApproved`; SNS topic per zone |
| 6. Monitoring and audit | Logs, health, audit trail, failure visibility | JSON logs, `/health`, `AuditLog` and the operator view | CloudWatch logs, metrics and alarms; business audit in the data layer |

## 3. Core workflow

```
Student/Staff --(1) submit report--> Incident [pending]        (no alert, no delivery: G1)
                                         |
Operator --(2) views queue---------------+
Operator --(3) APPROVE or REJECT------> Decision -> Incident [approved | rejected]   <== HUMAN APPROVAL GATE
Operator --(4) create alert (approved only: type, zone, severity, instructions)  (G2)
                                         |
                              Alert [active] --(5) fan-out--> Delivery rows, one per in-scope user (G4)
                                         |
Student/Staff --(6) view active alerts (own zone + campus-wide)
Student/Staff --(7) acknowledge (idempotent)  -> Acknowledgement (G5)
Operator --(8) response summary, updates, resolve -> Alert [resolved]
```

## 4. Roles and permissions

| Action | Student | Staff | Operator |
|---|---|---|---|
| Submit report (own zone) | Yes | Yes | Yes |
| View own reports | Yes | Yes | Yes |
| View verification queue | No | No | Yes |
| Approve or reject report | No | No | Yes |
| Create alert from approved incident | No | No | Yes |
| View active alerts (own zone + campus-wide) | Yes | Yes | Yes (all zones) |
| Acknowledge alert | Yes | Yes | No |
| Request assistance (stretch) | Yes | Yes | No |
| Post update, resolve alert | No | No | Yes |
| Response summary and audit log | No | No | Yes |

Zone scope rule: a user sees alerts with `zone_id` equal to their zone plus campus-wide
alerts (`zone_id` null). Operators see all alerts; deliveries are created only for
students and staff.

## 5. Data model

| Entity | Key fields | Rules |
|---|---|---|
| User | id, name, email (unique), role, zone_id, password_hash, is_active | Role set by seed or operator only |
| Zone | id, name (unique), is_active | From configuration; illustrative names |
| Incident | id, reporter_id, type, zone_id, location_detail (<=200), description (<=1000), suggested_severity, status (pending, approved, rejected, duplicate), duplicate_of_id, created_at, updated_at | Created only as pending (G1); status changes only via Decision |
| Decision | id, incident_id (unique), operator_id, decision (approved, rejected), note (<=500), created_at | One per incident; operator only |
| Alert | id, incident_id (unique), type, severity, instructions (<=1000), zone_id (null = campus-wide), status (active, resolved), created_by, created_at, updated_at | Requires an approved incident (G2); campus-wide only by an operator (G4) |
| AlertUpdate | id, alert_id, message (<=500), created_by, created_at | Append-only |
| Delivery | id, alert_id, user_id, channel (in_app), status, created_at; unique (alert_id, user_id, channel) | One row per in-scope recipient; only in_app exists (G7) |
| Acknowledgement | id, alert_id, user_id, created_at; unique (alert_id, user_id) | Idempotent (G5) |
| AssistanceRequest (stretch) | id, alert_id, user_id, note (<=300), status (open, handled), created_at, handled_at, handled_by | One open request per (alert, user); operators only |
| SafetyUpdate (stretch) | id, title (<=120), body (<=1000), zone_id (null = campus-wide), created_by, created_at | Operator publishes; own zone + campus-wide visibility; creates no alert or delivery (AC-STR-4) |
| AuditLog | id, actor_id (nullable), action, entity, entity_id, meta_json, created_at | Append-only; operator view only (G6, G11) |

## 6. API surface

| Method and path | Who | Purpose |
|---|---|---|
| POST /auth/login | anyone | Token with role and zone claims |
| GET /me | any user | Current profile |
| GET /zones | any user | Zone list |
| POST /incidents | student, staff | Submit report (always pending) |
| GET /incidents/mine | student, staff | Own reports and status |
| GET /incidents?status=pending | operator | Verification queue |
| POST /incidents/{id}/decision | operator | Approve or reject with note |
| POST /alerts | operator | Create alert from an approved incident; fan-out |
| GET /alerts/active | any user | Active alerts in scope |
| POST /alerts/{id}/acknowledge | student, staff | Idempotent acknowledgement |
| POST /alerts/{id}/updates | operator | Append update |
| PATCH /alerts/{id}/status | operator | Resolve or reactivate |
| GET /alerts/{id}/responses | operator | Delivery and acknowledgement counts |
| GET /audit | operator | Filterable audit log |
| POST /incidents/{id}/duplicate (stretch) | operator | Mark pending incident as duplicate of same-zone incident |
| POST /alerts/{id}/assist (stretch) | student, staff | Request assistance on visible active alert (max 1 open per user) |
| GET /alerts/{id}/assist (stretch) | operator | List assistance requests for an alert |
| PATCH /alerts/assist/{request_id} (stretch) | operator | Mark an open assistance request as handled |
| POST /safety-updates (stretch) | operator | Publish voluntary safety update (no alert/broadcast) |
| GET /safety-updates (stretch) | any user | List safety updates in zone scope |
| GET /health | anyone | Liveness, version, environment; no secrets |

Every error uses one body: `{status, code, message}`. 401 missing or invalid token;
403 role or zone violation; 404 unknown or invisible entity; 409 invariant violation;
422 validation error; 500 unexpected error without a stack trace outside development.

## 7. Security model

- Passwords hashed with bcrypt and never returned by any endpoint.
- JWT access tokens (HS256, 60 minutes by default) signed with `JWT_SECRET` from the
  environment. Production refuses to start without a real secret.
- The database is authoritative for role, zone and `is_active` on every request; the
  token is never trusted alone.
- Pydantic validation on every body; enums for categorical fields; length limits on
  free text.
- Reporter identity is visible only to operators (G11).
- Login rate limit is in memory and documented as a local-only measure.
- No stack traces in responses outside development.

## 8. Ports (interfaces)

| Port | MVP implementation | Proposed AWS implementation |
|---|---|---|
| `NotificationPort.send(alert, recipients)` | `InAppNotifier` writes `Delivery` rows | SNS publish to the zone topic from EventBridge |
| `AuditPort.record(...)` | SQLAlchemy `AuditLog` | DynamoDB audit table or CloudWatch log group |
| `AttachmentPort.issue_upload(...)` | Disabled (501) | S3 pre-signed upload URL |
| `IdentityPort.verify(token)` | Local JWT verification | Cognito JWT verification at API Gateway |
| `SMSNotifier` / `EmailNotifier` / `PushNotifier` | Stubs raising `NotImplementedError` | Not in the MVP |

## 9. Local runtime

- Backend: FastAPI on port 8000 inside the compose network, no published host port.
- Frontend: nginx on container port 8080, published as host port 8080; `/api/` is
  proxied to `backend:8000` with the prefix stripped.
- Data: SQLite on the named volume `campusguard-data` at `/data/campusguard.db`.
- The MVP never calls AWS (G8, G13).
