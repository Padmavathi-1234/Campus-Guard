# MVP-to-AWS Component Mapping

> **Status: PROPOSED — NOT DEPLOYED.**
>
> Every local MVP component below runs today without any AWS account or SDK (`G8`, `G13`). The AWS column describes the proposed production counterpart only (`AC-AWS-3`, `AC-DLQ-5`).

## 1. Six-Layer Mapping Table

| Layer | Local MVP Component (Built) | Proposed AWS Counterpart (PROPOSED, NOT DEPLOYED) | Notes & Gaps |
|---|---|---|---|
| **1. UI** | React + Vite + Tailwind SPA served by unprivileged `nginx` (`frontend/Dockerfile`, `nginx.conf`) | Static web hosting (Amazon S3 + CloudFront or AWS Amplify Hosting) | Same React screens; static hosting replaces the `nginx` container proxy |
| **2. Auth & API** | FastAPI app (`app/main.py`, `app/routers/*`), HS256 JWT (`app/auth.py`), bcrypt password hashes, `rbac.py` | Amazon API Gateway (HTTP API) + Amazon Cognito User Pool (`Student`, `Staff`, `Operator` groups) + Cognito JWT Authorizer | MVP checks DB `role`, `zone_id`, `is_active` on every request; AWS mirrors via Cognito groups + server-side DynamoDB user profile check |
| **2. Auth Rate Limit** | In-memory sliding-window `LoginRateLimiter` (`app/services/rate_limit.py`) | Cognito built-in threat protection / API Gateway throttling + AWS WAF rate-based rule | MVP rate limit is single-process memory only; edge throttling handles multi-instance scale |
| **3. Processing** | `services/incidents.py` (`submit_incident`, `record_decision`, `mark_duplicate`) | AWS Lambda: `campusguard-report-intake` and `campusguard-operator-decision` | Intake function has zero IAM permissions on `Alerts`, EventBridge, or SQS (`G1`, `G2`) |
| **3. Processing** | `services/alerts.py` (`create_alert`, `add_update`, `update_status`) | AWS Lambda: `campusguard-alert-create-fanout`, `alert-updates-resolve` | Enforces one-alert-per-approved-incident gate before emitting `AlertApproved` |
| **3. Processing** | `services/acks.py` (`acknowledge`, `request_assistance`, `handle_assistance_request`) | AWS Lambda: `campusguard-acknowledge-assist` | Idempotent writes via DynamoDB conditional expressions |
| **3. Processing** | `services/safety_updates.py` (`publish_safety_update`, `list_safety_updates`) | AWS Lambda: `campusguard-safety-updates` | Isolated from incidents, alerts, SQS, and SNS (`AC-STR-4`) |
| **3. Processing** | `services/users.py` (`register_student`, `create_user`, `update_user_role`) | Cognito Admin/Self-Sign-Up triggers + Lambda user-profile sync | MVP self-registration pins new accounts to `student` (`ADR-021`) |
| **4. Data** | SQLite (`/data/campusguard.db`) via SQLAlchemy + Alembic (`0001`–`0006`) | Amazon DynamoDB on-demand tables (`Users`, `Zones`, `Incidents`, `Decisions`, `Alerts`, `AlertUpdates`, `Deliveries`, `Acknowledgements`, `AssistanceRequests`, `SafetyUpdates`, `AuditLog`) | Single-file SQLite named volume maps to partitioned DynamoDB tables keyed by access patterns (`PROPOSED.md` Section 4) |
| **4. Attachments** | `AttachmentPort` disabled (`HTTP 501` placeholder) | Amazon S3 private bucket with short-lived pre-signed upload/download URLs | Out of scope in MVP; requires virus scanning & lifecycle policies in production |
| **5. Events & Fan-Out** | `NotificationPort` + `InAppNotifier` (`services/notifications.py`) | Amazon EventBridge custom bus (`campusguard-events`, rule per zone on `AlertApproved`) + Amazon SNS topic per zone | MVP writes `Delivery` rows synchronously/in-app only (`G7`) |
| **5. Retry & DLQ (`[DLQ]`)** | `Delivery` retry fields (`attempt_count`, `next_attempt_at`, `last_error`) + `DeadLetter` table | Amazon SQS delivery queue (`campusguard-delivery-queue`) with `RedrivePolicy` (`maxReceiveCount` mirroring `DELIVERY_MAX_ATTEMPTS`) -> SQS DLQ (`campusguard-delivery-dlq`) | MVP stores retry state in SQLite; AWS offloads backoff/visibility retries and dead-letter parking to SQS |
| **5. Retry Worker (`[DLQ]`)** | `services/retry.py` (`process_due_deliveries`, `RETRY_WORKER_ENABLED` loop) | AWS Lambda Event Source Mapping on `campusguard-delivery-queue` (`ReportBatchItemFailures` enabled) | Partial batch failure reporting isolates single-recipient failures just like the MVP loop |
| **5. Redrive UI/API (`[DLQ]`)** | `DeadLetters.jsx` + `GET /dead-letters` + `POST /dead-letters/{id}/redrive` (`services/dead_letters.py`) | Operator DLQ console / `campusguard-dlq-redrive` Lambda (`StartMessageMoveTask` from DLQ to delivery queue) | Both enforce operator-only access, idempotency, resolved-alert refusal (`409`), and audit logging |
| **5. External Channels** | `SMSNotifier`, `EmailNotifier`, `PushNotifier` stubs raising `NotImplementedError` (`ports_stubs.py`) | AWS End User Messaging (SMS), Amazon SES / SNS Email, SNS Mobile Push + optional SNS subscription redrive DLQ | **Out of scope in MVP (`G7`, `G13`)**; India SMS requires DLT entity/template registration before local routing |
| **6. Monitoring & Audit** | JSON stdout logs (`logging_setup.py`), `GET /health`, `AuditLog` table, `AuditView.jsx`, `DeliveryHealthBadge.jsx` | Amazon CloudWatch Logs, Metrics, and CloudWatch Alarm on `ApproximateNumberOfMessagesVisible > 0` for `campusguard-delivery-dlq` + DynamoDB `AuditLog` | CloudWatch alarm notifies operators when any delivery enters the SQS DLQ |

---

## 2. Gaps & Explicitly Out-of-Scope Items

1. **No AWS runtime integration (`G8`, `G13`):** The MVP contains zero `boto3`, `botocore`, or AWS SDK calls. Nothing in `docs/aws/` is deployed.
2. **No live SMS, email, or push (`G7`, `G13`):** All external channel adapters raise `NotImplementedError`. Real SMS in India requires TRAI DLT entity/sender-ID/template registration via AWS End User Messaging.
3. **Single-node SQLite & in-memory rate limit:** Suitable for single-host hackathon/local evaluation (`docker-compose.yml`), whereas multi-AZ availability requires managed DynamoDB, API Gateway, and WAF/Cognito.
4. **Media attachments:** Disabled in the MVP; proposed S3 pre-signed URLs require malware scanning and retention policies before production use.
5. **Dev-only helpers excluded from production:** `app/seed.py` and `FAULT_INJECTION_ENABLED` are strictly blocked when `APP_ENV=production` (`G12`) and have no equivalent in the production AWS target.
