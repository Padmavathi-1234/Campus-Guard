# ADR-019: Delivery Retry Path and Dead-Letter Queue (DLQ)

- **Status:** Accepted (Revision 2 mentor addition; config guard backfilled now, runtime implementation scheduled in P4b/P5/P7/P8)
- **Numbering note:** Referenced in Revision 2 notes as `ADR-007`, but `ADR-007` is already assigned in `context/13_DECISIONS.md` ("Add P9 final alignment phase"), so this decision takes the next sequential ID `ADR-019`.

## Context

In the original P4 design, an in-app delivery failure had no structured retry schedule or operator recovery path. Revision 2 of `context/09_IMPLEMENTATION_PLAN.md` introduces a retry path with exponential backoff and a dead-letter queue (DLQ) so failed deliveries are never silently lost while preserving the human approval gate (G1, G2) and offline/no-AWS runtime rule (G8).

## Decision

1. **Database-backed MVP retry and DLQ:** Delivery state (`PENDING`, `DELIVERED`, `FAILED`, `DEAD`, `CANCELLED`), `attempt_count`, `last_error`, `next_attempt_at`, and `delivered_at` live on `Delivery`, paired with a `DeadLetter` table. No AWS SQS or external broker is called at runtime (G8).
2. **Exponential backoff & isolation:** Retries run via `process_due_deliveries(now)` using `DELIVERY_BACKOFF_BASE_SECONDS * 2^(attempt - 1)` capped at `DELIVERY_BACKOFF_MAX_SECONDS`, up to `DELIVERY_MAX_ATTEMPTS`. Failure for one recipient never rolls back the alert or blocks other recipients.
3. **Resolved alert cancellation:** Resolving an alert cancels its `PENDING` and `FAILED` deliveries (`CANCELLED`) and blocks redrive (`409`).
4. **Role model alignment:** Existing `UserRole` values (`student`, `staff`, `operator`) remain unchanged; `GET /dead-letters` and `POST /dead-letters/{id}/redrive` are restricted to `operator` only (no new `admin` role is added).
5. **Gate & safety guards:** Retry and redrive operate strictly on existing `Delivery` rows and must never import incident or decision creation modules. `FAULT_INJECTION_ENABLED` is refused outside `APP_ENV=development` at startup.
6. **AWS production design:** SQS delivery queue, redrive policy, SQS DLQ, and CloudWatch alarms are documented as **PROPOSED** only in `docs/aws/` (P8).

## Consequences

- `.env.example`, `backend/app/config.py`, and `backend/tests/test_config_guard.py` carry the configuration knobs and the `FAULT_INJECTION_ENABLED` guard immediately.
- P4 is split into P4a (core fan-out, acks, updates, responses) and P4b (`[DLQ]` retry, dead letters, redrive).
