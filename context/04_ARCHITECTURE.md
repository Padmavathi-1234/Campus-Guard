# 04. Architecture

## 1. Design principles

1. **Business rules live in one place.** Services in the backend hold the rules. Routers are thin HTTP. React components only display and call the API.
2. **The human gate is structural.** The report-intake code cannot reach the alert or notification code. The approval decision is the only route to an alert.
3. **Every external capability sits behind a port (interface).** The MVP has a working in-app implementation. Other channels and AWS services are documented as proposed; their stubs raise an error if called.
4. **Serverless-ready shape.** Each workflow step is a separate service function that could become one AWS Lambda function later. Data access patterns are chosen so they map to DynamoDB keys.
5. **Least privilege everywhere.** Each role sees only what it needs; each service function reads and writes only the tables it owns.

## 2. Six-layer breakdown

| Layer | Responsibility | Local MVP (built) | AWS production (PROPOSED, not deployed) |
|---|---|---|---|
| 1. User interface | Student, staff and operator screens; role routes | React + Tailwind SPA served by nginx | Static web hosting with the same screens (not in cost estimate) |
| 2. Authentication and API | Login, token issue and check, role and zone claims, validation, rate limiting | FastAPI routers; JWT (HS256); bcrypt hashes | Amazon Cognito user pool with groups Student, Staff, Operator; Amazon API Gateway with Cognito authorizer |
| 3. Application processing | Report intake, verification, decision, alert creation, fan-out, acknowledgement, assistance, updates, audit | Python service modules | AWS Lambda functions, one per workflow step, each with its own least-privilege role |
| 4. Data | Users, zones, incidents, decisions, alerts, deliveries, acknowledgements, audit | SQLite via SQLAlchemy; Alembic migrations | Amazon DynamoDB tables; Amazon S3 for optional attachments via pre-signed URLs |
| 5. Events and notification | Fan-out of approved alerts to in-scope users; delivery status | NotificationPort with InAppNotifier writing Delivery rows | Amazon EventBridge rule per zone on AlertApproved; Amazon SNS topic per zone; subscriptions per contact |
| 6. Monitoring and audit | Logs, health, audit trail, failure visibility | JSON logs, /health, AuditLog table and operator view | Amazon CloudWatch logs, metrics and alarms; business audit kept in the data layer |

## 3. Core workflow (the path every test and demo follows)

```
Student/Staff --(1) submit report--> Incident [pending]        (no alert, no delivery: G1)
                                         |
Operator --(2) views queue--------------+
Operator --(3) APPROVE or REJECT------> Decision -> Incident [approved | rejected]   <== HUMAN APPROVAL GATE
Operator --(4) create alert (approved only, type+zone+severity+instructions)  (G2)
                                         |
                              Alert [active] --(5) fan-out--> Delivery rows, one per in-scope user (G4)
                                         |
Student/Staff --(6) view active alerts (own zone + campus-wide)
Student/Staff --(7) acknowledge (idempotent)  -> Acknowledgement (G5)
Operator --(8) response summary, updates, resolve -> Alert [resolved]
```

Proposed AWS equivalent of the same flow:
`Users -> Cognito (authentication) -> API Gateway (secure entry) -> Lambda (report intake) -> DynamoDB (incidents) -> Operator approval (human gate, via API) -> Lambda (alert creation) -> EventBridge (AlertApproved event, rule per zone) -> SNS (per-zone topic) -> targeted users; acknowledgements return via API Gateway and Lambda to DynamoDB and the operator dashboard; CloudWatch observes all layers.`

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

## 5. Data model

| Entity | Key fields | Rules |
|---|---|---|
| User | id, name, email (unique), role (student, staff, operator), zone_id, password_hash, is_active | Role set by seed or operator only |
| Zone | id, name (unique), is_active | From configuration; illustrative names |
| Incident | id, reporter_id, type (fire, medical, security, flood, power, other), zone_id, location_detail (<=200), description (<=1000), suggested_severity (low, medium, high, critical), status (pending, approved, rejected, duplicate), duplicate_of_id, created_at, updated_at | Created only as pending (G1); status changes only via Decision |
| Decision | id, incident_id (unique), operator_id, decision (approved, rejected), note (<=500), created_at | One per incident; operator only |
| Alert | id, incident_id (unique), type (copied), severity (low, medium, high, critical), instructions (<=1000), zone_id (null = campus-wide), status (active, resolved), created_by, created_at, updated_at | Requires approved incident (G2); campus-wide only by operator (G4) |
| AlertUpdate | id, alert_id, message (<=500), created_by, created_at | Append-only |
| Delivery | id, alert_id, user_id, channel (in_app), status (queued, delivered_local, failed), created_at; unique (alert_id, user_id, channel) | One row per in-scope recipient; only in_app implemented (G7) |
| Acknowledgement | id, alert_id, user_id, created_at; unique (alert_id, user_id) | Idempotent (G5) |
| AssistanceRequest (stretch) | id, alert_id, user_id, note (<=300), status (open, handled), created_at | Visible to operators only |
| AuditLog | id, actor_id (nullable), action, entity, entity_id, meta_json, created_at | Append-only; operator view only (G6, G11) |

Zone scope rule: a user's visible alerts are those with zone_id equal to their zone, plus those with zone_id null. Operators see all.

## 6. API surface (MVP)

| Method and path | Who | Purpose |
|---|---|---|
| POST /auth/login | anyone | Returns token with role and zone claims |
| GET /me | any user | Current profile |
| GET /zones | any user | Zone list |
| POST /incidents | student, staff | Submit report (always pending) |
| GET /incidents/mine | student, staff | Own reports and status |
| GET /incidents?status=pending | operator | Verification queue |
| POST /incidents/{id}/decision | operator | Approve or reject with note |
| POST /alerts | operator | Create alert from approved incident; fan-out |
| GET /alerts/active | any user | Active alerts in scope |
| POST /alerts/{id}/acknowledge | student, staff | Idempotent acknowledgement |
| POST /alerts/{id}/updates | operator | Append update |
| PATCH /alerts/{id}/status | operator | Resolve or reactivate |
| GET /alerts/{id}/responses | operator | Delivery and acknowledgement counts |
| GET /audit | operator | Filterable audit log |
| POST /alerts/{id}/assist (stretch) | student, staff | Assistance request |
| GET /health | anyone | Liveness, version, environment; no secrets |

Error codes: 401 missing or invalid token; 403 role or zone violation; 404 unknown or invisible entity (do not reveal existence); 409 invariant violation (for example alert from pending incident); 422 validation error.

## 7. Security model

- Passwords hashed with bcrypt. Never returned by any endpoint.
- JWT access tokens with short expiry (default 60 minutes), signed with JWT_SECRET from the environment.
- The database is authoritative for role, zone and is_active on every request; the token is not trusted alone.
- Pydantic validation on every body; enums for every categorical field; length limits on free text.
- Reporter identity visible only to operators (G11).
- Login rate limit (in memory, local only, documented as such).
- No stack traces in responses outside development.

## 8. Adapter ports

| Port | MVP implementation | Proposed AWS implementation |
|---|---|---|
| NotificationPort.send(alert, recipients) | InAppNotifier (writes Delivery rows, delivered_local) | SNS publish to zone topic from EventBridge rule |
| AuditPort.record(...) | SQLAlchemy AuditLog | DynamoDB audit table or CloudWatch log group |
| AttachmentPort.issue_upload(...) | Disabled (HTTP 501) | S3 pre-signed upload URL |
| IdentityPort.verify(token) | Local JWT verification | Cognito JWT verification at API Gateway |
| SMSNotifier / EmailNotifier / PushNotifier | Stubs raising NotImplementedError | Not in MVP; SNS SMS would need sender ID and DLT registration in India |

## 9. Proposed AWS production notes (PROPOSED, documented only)

- Cost drivers: SMS delivery is the main variable cost. The estimate in the deck is about $1.65 per month for the small-campus assumptions; the international SMS route would be about $34.50 per month for 500 messages. Verify with the AWS Pricing Calculator.
- Scalability: DynamoDB on-demand capacity and serverless Lambda absorb bursts during incidents.
- Reliability: EventBridge and SNS retries and monitoring via CloudWatch alarms; no guarantee of perfect delivery is claimed.
- Least privilege: one IAM role per Lambda function with only the table or topic it needs.
