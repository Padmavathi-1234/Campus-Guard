# PROPOSED AWS Production Architecture

> **Status: PROPOSED — NOT DEPLOYED.**
>
> This document describes the proposed AWS production target for **CAMPUSGUARD**. The local MVP runs offline in Docker without any AWS account or AWS SDK (`G8`, `G13`).

## 1. Design Principles & Non-Negotiable Safety Gates

1. **Structural human approval gate (`G1`, `G2`):** Student and staff incident reports land in the `Incidents` DynamoDB table with `status = "pending"`. The report-intake Lambda has **no IAM permission** to write to `Alerts`, publish to EventBridge, enqueue on SQS, or publish to SNS. Only an operator decision (`status = "approved"`) unlocks alert creation.
2. **Zone isolation (`G4`):** Alerts target a specific `zone_id` or `campus_wide = true` (operator-only). EventBridge rules and SNS topics enforce per-zone fan-out.
3. **Least privilege per step (`G3`, `AC-AWS-2`):** Every workflow action is an isolated AWS Lambda function with its own IAM execution role (`docs/aws/iam/*.json`) scoped to the exact tables, buses, queues, or topics it owns.
4. **Resilient delivery with DLQ (`ADR-019`, `AC-DLQ-5`):** Approved alert fan-out dispatches via an **Amazon SQS delivery queue** with partial batch failure reporting, a redrive policy into an **Amazon SQS Dead-Letter Queue (DLQ)**, a **CloudWatch alarm** on DLQ depth, and an operator-triggered redrive path. Retry and redrive never create or approve alerts.

---

## 2. Six-Layer Architecture (`AC-AWS-1`, PROPOSED)

| Layer | Responsibility | Proposed AWS Services (PROPOSED, NOT DEPLOYED) |
|---|---|---|
| **1. User Interface** | Student, staff, and operator SPA screens; role-guarded routes | Static web hosting (Amazon S3 + CloudFront or AWS Amplify Hosting) serving the same React + Tailwind SPA |
| **2. Authentication & API** | Sign-in, JWT verification, role/zone claims, throttling, request validation | **Amazon Cognito** User Pool (`Student`, `Staff`, `Operator` groups) + **Amazon API Gateway (HTTP API)** with Cognito JWT Authorizer |
| **3. Application Processing** | Report intake, verification queue, decision gate, alert creation, fan-out, acks, assistance, duplicate grouping, safety updates, DLQ redrive | **AWS Lambda** (one function per workflow step, each with a dedicated least-privilege IAM role) |
| **4. Data** | Users, zones, incidents, decisions, alerts, deliveries, acks, assistance requests, safety updates, audit log, optional attachments | **Amazon DynamoDB** (on-demand tables keyed by access patterns in Section 4) + **Amazon S3** (optional attachments via pre-signed URLs) |
| **5. Events & Notification** | Per-zone event routing, queued delivery retries, DLQ isolation, multi-channel fan-out | **Amazon EventBridge** (custom bus + rule per zone on `AlertApproved`) -> **Amazon SQS** delivery queue + **SQS DLQ** -> **Amazon SNS** (per-zone topics; SMS via AWS End User Messaging subject to DLT rules) |
| **6. Monitoring & Audit** | Structured logs, metrics, DLQ depth alarms, immutable business audit trail | **Amazon CloudWatch** (Logs, Metrics, Alarms on DLQ depth) + DynamoDB `AuditLog` table |

---

## 3. Core Workflow & Human Gate (PROPOSED)

```mermaid
flowchart LR
    U["Student / Staff"] -->|"1. POST /incidents"| APIGW["API Gateway + Cognito JWT"]
    APIGW --> Intake["Lambda: report-intake"]
    Intake -->|"Write status=pending (G1)"| DDB_Inc["DynamoDB: Incidents"]

    Op["Operator"] -->|"2. Review & Approve (G2)"| APIGW
    APIGW --> Dec["Lambda: operator-decision"]
    Dec -->|"Update status=approved"| DDB_Inc
    Dec -->|"Write Decision + Audit"| DDB_Dec["DynamoDB: Decisions & AuditLog"]

    Op -->|"3. POST /alerts (approved only)"| APIGW
    APIGW --> AlertFn["Lambda: alert-create-fanout"]
    AlertFn -->|"Verify approved -> Put Alert"| DDB_Alert["DynamoDB: Alerts"]
    AlertFn -->|"4. Emit AlertApproved"| EB["EventBridge (rule per zone)"]
    EB -->|"5. Enqueue per recipient"| SQS["SQS: delivery-queue"]
    SQS -->|"Batch + Partial Batch Failure"| Worker["Lambda: delivery-worker"]
    Worker -->|"Publish"| SNS["SNS: per-zone topic"]
    Worker -->|"maxReceiveCount exceeded"| DLQ["SQS: delivery-dlq"]
    DLQ -->|"ApproximateNumberOfMessagesVisible > 0"| CW["CloudWatch Alarm -> Operator SNS"]
    Op -->|"Operator Redrive"| Redrive["Lambda: dlq-redrive"]
    Redrive -->|"Re-enqueue to delivery-queue"| SQS
```

### Delivery Retry, Dead-Letter Queue & Redrive (`AC-DLQ-5`, PROPOSED)

1. **Enqueue (`alert-create-fanout`):** After persisting an approved `Alert`, the fan-out function writes one `Delivery` record per in-scope recipient (`status = PENDING`) and places one delivery message per recipient and channel onto `campusguard-delivery-queue` (SQS Standard).
2. **Delivery & partial batch failure (`delivery-worker`):** An SQS event-source mapping invokes `delivery-worker` with `ReportBatchItemFailures` enabled. Only failed message IDs are returned in `batchItemFailures`, so a failure for one recipient never blocks other recipients and never rolls back the alert.
3. **Redrive policy & visibility timeout:** `campusguard-delivery-queue` is configured with:
   - `VisibilityTimeout`: set to at least 6x the `delivery-worker` Lambda timeout (for example `180s` for a `30s` Lambda timeout).
   - `RedrivePolicy`: `maxReceiveCount` mirroring `DELIVERY_MAX_ATTEMPTS` (default `3`), targeting `campusguard-delivery-dlq`.
   - `MessageRetentionPeriod`: `campusguard-delivery-dlq` retains messages longer than the source queue (proposed `14 days` vs `4 days` on `campusguard-delivery-queue`).
4. **CloudWatch DLQ alarm:** A CloudWatch standard-resolution metric alarm monitors `ApproximateNumberOfMessagesVisible > 0` (proposed threshold: `>= 1` for `1` evaluation period of `60s`) on `campusguard-delivery-dlq` and notifies the operator operations topic.
5. **Operator redrive & idempotency:** An operator triggers `dlq-redrive` (using SQS DLQ redrive / `StartMessageMoveTask` or controlled move back to `campusguard-delivery-queue`) and records an `AuditLog` entry. `delivery-worker` checks the `Delivery` item's status (`DELIVERED` / `CANCELLED` if alert resolved) before sending, ensuring redelivery is idempotent and stale messages for resolved alerts are skipped.
6. **Optional SNS subscription redrive:** For future SNS-backed endpoints (such as SMS or mobile push), each SNS subscription can attach an SNS subscription `RedrivePolicy` pointing to an endpoint-specific SQS DLQ.
7. **Human gate preservation:** `campusguard-delivery-queue`, `delivery-worker`, `campusguard-delivery-dlq`, and `dlq-redrive` never touch `Incidents` or `Decisions`; they only process deliveries for operator-approved alerts.

---

## 4. DynamoDB Access Patterns & Key Design (PROPOSED)

Derived from the access patterns in `context/04_ARCHITECTURE.md` (Section 5) and `docs/architecture.md` (Section 5):

| Table | Partition Key (`PK`) | Sort Key (`SK`) | Secondary Index (`GSI`) | Access Patterns Served |
|---|---|---|---|---|
| `Users` | `USER#<user_id>` | `PROFILE` | `GSI1`: `EMAIL#<email>` -> `USER#<user_id>`; `GSI2`: `ZONE#<zone_id>` -> `ROLE#<role>#USER#<user_id>` | Lookup user by ID/email (`GET /me`, login); list active students/staff by zone for fan-out |
| `Zones` | `ZONE#<zone_id>` | `METADATA` | — | List active campus zones (`GET /zones`, `GET /auth/zones`) |
| `Incidents` | `INCIDENT#<incident_id>` | `METADATA` | `GSI1`: `REPORTER#<user_id>` -> `<created_at>#<incident_id>`; `GSI2`: `STATUS#<status>` -> `<zone_id>#<created_at>` | Reporter own reports (`GET /incidents/mine`); operator queue filtered by status and optional zone (`GET /incidents`) |
| `Decisions` | `INCIDENT#<incident_id>` | `DECISION` | — | Enforce one decision per incident via conditional `attribute_not_exists(PK)` write (`POST /incidents/{id}/decision`) |
| `Alerts` | `ALERT#<alert_id>` | `METADATA` | `GSI1`: `STATUS#<status>` -> `<severity_rank>#<created_at>`; `GSI2`: `INCIDENT#<incident_id>` -> `ALERT#<alert_id>` | Active alerts by scope (`GET /alerts/active`); enforce one alert per approved incident (`GSI2` / conditional transaction) |
| `AlertUpdates` | `ALERT#<alert_id>` | `UPDATE#<created_at>#<update_id>` | — | Append-only operator updates for an alert (`POST /alerts/{id}/updates`, response view) |
| `Deliveries` | `ALERT#<alert_id>` | `USER#<user_id>#<channel>` | `GSI1`: `STATUS#<status>` -> `<next_attempt_at>#<delivery_id>` | Unique `(alert_id, user_id, channel)` per recipient; delivery counts by status (`GET /alerts/{id}/responses`); idempotent worker check |
| `Acknowledgements` | `ALERT#<alert_id>` | `USER#<user_id>` | — | Unique idempotent acknowledgement per `(alert, user)` (`POST /alerts/{id}/acknowledge`); ack count per alert |
| `AssistanceRequests` | `ALERT#<alert_id>` | `ASSIST#<user_id>#<req_id>` | `GSI1`: `STATUS#<status>` -> `<alert_id>#<created_at>` | One open request per user per alert; operator list & handle (`POST/GET /alerts/{id}/assist`, `PATCH /alerts/assist/{id}`) |
| `SafetyUpdates` | `SCOPE#<zone_id_or_CAMPUS>` | `SAFETY#<created_at>#<id>` | — | Standalone voluntary safety advisories (`POST/GET /safety-updates`); isolated from `Incidents`/`Alerts` |
| `AuditLog` | `AUDIT#<yyyy-mm>` | `<created_at>#<audit_id>` | `GSI1`: `ENTITY#<entity>#<entity_id>` -> `<created_at>` | Append-only operator audit trail with entity/action filtering (`GET /audit`) |

---

## 5. EventBridge Per-Zone Rule Design (PROPOSED)

When `alert-create-fanout` persists an approved alert, it publishes an `AlertApproved` event to the `campusguard-events` custom EventBridge bus:

- **Detail payload:** `{ "alert_id", "zone_id", "campus_wide", "severity", "type" }`
- **Per-zone rules:** One EventBridge rule per active zone (matching `detail.zone_id == "<zone>"` or `detail.campus_wide == true`) routes to the corresponding zone delivery target / SNS zone topic and delivery queue.
- **Campus-wide rule:** Matches `detail.campus_wide == true` to fan out across all active zones (`operator`-only creation enforced at API Gateway + `alert-create-fanout`).
