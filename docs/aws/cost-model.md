# PROPOSED AWS Cost Model (Estimates Only)

> **Status: PROPOSED — NOT DEPLOYED.**
>
> **Important (`AC-AWS-4`, `G10`, `G13`):** The local MVP costs **$0** in cloud fees and makes **zero** AWS calls. All figures below are **illustrative unit-price estimates** for the proposed AWS architecture. **No total is presented as final**—every estimate must be re-verified in the **AWS Pricing Calculator** (`https://calculator.aws/#/`) for the chosen AWS Region before any deployment or submission.

---

## 1. Small-Campus Workload Assumptions (Illustrative)

To compare unit drivers (including the `[DLQ]` retry and dead-letter path, `AC-DLQ-5`):

| Parameter | Assumed Value | Notes |
|---|---|---|
| Campus active users | `2,000` MAUs | Students + staff + operators |
| API requests / month | `50,000` requests | Logins, report intake, active-alert polling, acks, operator actions |
| Approved alerts / month | `10` alerts | Average `1,000` targeted deliveries per alert = `10,000` in-app/push/SMS events |
| Delivery failure & retry rate (`[DLQ]`) | `5%` transient failures (`500` retries); `0.1%` DLQ (`10` messages -> `10` redrives) | Stated assumption for SQS/Lambda retry overhead |
| CloudWatch DLQ alarms | `2` standard-resolution alarms | `delivery-dlq` depth > 0 + Lambda error alarm |
| DynamoDB storage & S3 attachments | `< 1 GB` DynamoDB; `~1 GB` S3 optional attachments | Well below free-tier storage caps |
| SMS messages / month (optional channel) | `500` transactional SMS | **Not in MVP (`G7`)**; see Section 4 SMS caveat |

---

## 2. Official Unit Prices & Sources (Retrieved `2026-12-12`)

> Region note: Baseline public list rates below reflect standard US East (`us-east-1`) / global published pricing pages as retrieved on **`2026-12-12`**. Regional rates (such as `ap-south-1` Mumbai) differ slightly; confirm in the AWS Pricing Calculator.

| Service | Metric / Unit | Published Unit Rate (USD) | Free Tier Note | Source URL & Retrieval Date |
|---|---|---|---|---|
| **Amazon Cognito** (Essentials Tier) | Monthly Active Users (MAUs) | `$0.015` per MAU beyond free tier | First `10,000` MAUs/month free (Lite/Essentials tiers) | `https://aws.amazon.com/cognito/pricing/` (retrieved `2026-12-12`) |
| **Amazon API Gateway** (HTTP API) | Requests | `$1.00` per million requests | 12-month new-account free tier only (`1M` HTTP API calls/mo) | `https://aws.amazon.com/api-gateway/pricing/` (retrieved `2026-12-12`) |
| **AWS Lambda** | Requests + Compute (GB-s) | `$0.20` per 1M requests + `$0.0000166667` per GB-second (x86) | Permanent free tier: `1M` requests + `400,000` GB-s/month | `https://aws.amazon.com/lambda/pricing/` (retrieved `2026-12-12`) |
| **Amazon DynamoDB** (On-Demand) | WRUs, RRUs, Storage | `$0.625` per 1M WRUs; `$0.125` per 1M RRUs; `$0.25` per GB-month | Permanent free tier: `25 GB` storage + `25 WCU`/`25 RCU` provisioned equivalent | `https://aws.amazon.com/dynamodb/pricing/on-demand/` (retrieved `2026-12-12`) |
| **Amazon EventBridge** | Custom event bus publishes | `$1.00` per million custom events | AWS service events free; custom events billed per 1M | `https://aws.amazon.com/eventbridge/pricing/` (retrieved `2026-12-12`) |
| **Amazon SQS** (Standard — Delivery Queue + DLQ + Redrive) | Requests (64 KB chunks) | `~$0.40` per million requests beyond free tier | Permanent free tier: `1M` Standard queue requests/month | `https://aws.amazon.com/sqs/pricing/` (retrieved `2026-12-12`) |
| **Amazon SNS** (Topics) | Publishes + SQS/Lambda deliveries | `~$0.50` per million publishes; `$0` delivery fee to SQS/Lambda | First `1M` SNS publishes/month in free tier | `https://aws.amazon.com/sns/pricing/` (retrieved `2026-12-12`) |
| **Amazon CloudWatch** | Standard-resolution metric alarms | `$0.10` per alarm metric per month | `10` standard-resolution metric alarms/month free | `https://aws.amazon.com/cloudwatch/pricing/` (retrieved `2026-12-12`) |
| **Amazon S3** (Standard, optional attachments) | Storage + PUT/GET requests | `$0.023` per GB-month; `$0.005` per 1,000 PUTs; `$0.0004` per 1,000 GETs | 12-month new-account free tier (`5 GB`); `100 GB`/mo egress free | `https://aws.amazon.com/s3/pricing/` (retrieved `2026-12-12`) |

---

## 3. Retry & DLQ Cost Component (`AC-DLQ-5`)

Under the Section 1 assumption (`10,000` delivery messages/month, `5%` transient retry = `500` retries, `10` DLQ messages, `10` redrives):
- **SQS requests:** ~`21,000` total SQS requests/month (`SendMessage`, `ReceiveMessage`, `DeleteMessage`, plus `StartMessageMoveTask` redrive) — well inside SQS's `1,000,000` requests/month free tier (`~$0.00` incremental within free tier; `< $0.02` even without free tier).
- **Lambda retry invocations:** `510` extra `delivery-worker` invocations (at `128 MB`, `100 ms`) = `~6.4 GB-s` — negligible inside Lambda's `1M` requests and `400,000 GB-s` free tier (`~$0.00` incremental within free tier).
- **CloudWatch DLQ alarm:** `1` standard-resolution alarm on `ApproximateNumberOfMessagesVisible > 0` — covered inside CloudWatch's `10` free alarms (`$0.10/month` beyond free tier).

---

## 4. SMS Cost & Regulatory Caveat (India)

- **SMS is NOT implemented in the MVP (`G7`, `G13`).**
- In AWS production, SMS routing uses **AWS End User Messaging SMS** (`https://aws.amazon.com/end-user-messaging/pricing/`, retrieved `2026-12-12`, legacy reference `https://aws.amazon.com/sns/pricing/`).
- **Why SMS dominates variable cost:** Unlike serverless API/SQS/DynamoDB traffic (which stays within or near free-tier allowances at small-campus scale), SMS charges apply **per message** with **no free tier** and vary sharply by route:
  - **Local India DLT-registered route:** Requires registering the campus entity, Sender ID, and transactional templates on a TRAI DLT portal before local routing applies.
  - **International (ILDO) fallback route:** If DLT registration is absent, traffic may fall back to international ILDO rates, which are substantially higher and subject to carrier filtering.
- **Deck alignment note (`context/01_PROJECT_CONTEXT.md` Section 6):** Earlier presentation estimates cited illustrative figures of roughly `~$1.65/month` (local India route) vs `~$34.50/month` (international route) for `500` SMS/month; treat those strictly as illustrative estimates that depend on current carrier rate cards.

---

## 5. Final Verification Step (AWS Pricing Calculator)

1. Open `https://calculator.aws/#/` and select the target deployment Region (e.g., `ap-south-1` Asia Pacific Mumbai).
2. Add estimates for: Cognito, API Gateway (HTTP API), Lambda, DynamoDB (On-Demand), EventBridge, SQS (Standard + DLQ), SNS, CloudWatch Alarms, and optional S3.
3. For SMS, inspect the live India transactional vs ILDO rate card in the AWS End User Messaging console before quoting any production total.
4. **No single total in this file is final or binding.**
