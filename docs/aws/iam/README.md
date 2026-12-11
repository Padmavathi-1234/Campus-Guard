# PROPOSED IAM Least-Privilege Policy Examples

> **Status: PROPOSED — NOT APPLIED.**
>
> These JSON policies are reference examples for the proposed AWS Lambda architecture (`AC-AWS-2`). They use placeholder ARNs (`<REGION>`, `<ACCOUNT_ID>`), contain **zero wildcard (`*`) actions**, and have **not** been applied to any AWS account (`G8`, `G13`).

| Policy file | Proposed Lambda | Permissions boundary (least privilege) |
|---|---|---|
| `report-intake.json` | `campusguard-report-intake` | Writes pending incidents (`Incidents`) and audit rows (`AuditLog`) only; **no** access to `Alerts`, EventBridge, SQS, or SNS (`G1`) |
| `operator-decision.json` | `campusguard-operator-decision` | Reads queue and updates incident status (`Incidents`), records `Decisions` and `AuditLog` (`G2`) |
| `alert-create-fanout.json` | `campusguard-alert-create-fanout` | Verifies approved incident, writes `Alerts` and `Deliveries`, emits `AlertApproved` to EventBridge, sends to `campusguard-delivery-queue` only |
| `delivery-worker.json` | `campusguard-delivery-worker` | Consumes `campusguard-delivery-queue` only (no DLQ access), updates `Deliveries`, publishes to per-zone SNS topics |
| `dlq-redrive.json` | `campusguard-dlq-redrive` | Reads/moves messages from `campusguard-delivery-dlq` to `campusguard-delivery-queue`, resets `Deliveries`, writes `AuditLog`; no `Incidents`/`Decisions` access |
| `acknowledge-assist.json` | `campusguard-acknowledge-assist` | Reads active `Alerts`, writes idempotent `Acknowledgements` / `AssistanceRequests`, writes `AuditLog` |
| `safety-updates.json` | `campusguard-safety-updates` | Reads/writes `SafetyUpdates` and `AuditLog` only; isolated from `Incidents`, `Alerts`, SQS, and SNS (`AC-STR-4`) |
