# Issue index

One issue per task group. Depends on uses the real issue numbers.

| # | Title | Phase | Milestone | Depends on |
|---|---|---|---|---|
| [#1](https://github.com/Padmavathi-1234/Campus-Guard/issues/1) | [P0][backend] Repository layout and pinned stack | P0 | P0 Foundation | none |
| [#2](https://github.com/Padmavathi-1234/Campus-Guard/issues/2) | [P0][backend] App factory, config guard and health endpoint | P0 | P0 Foundation | #1 |
| [#3](https://github.com/Padmavathi-1234/Campus-Guard/issues/3) | [P0][frontend] Vite and Tailwind shell | P0 | P0 Foundation | #1 |
| [#4](https://github.com/Padmavathi-1234/Campus-Guard/issues/4) | [P0][backend] Backend container and Alembic baseline | P0 | P0 Foundation | #2 |
| [#5](https://github.com/Padmavathi-1234/Campus-Guard/issues/5) | [P0][frontend] Frontend container and nginx proxy | P0 | P0 Foundation | #3 |
| [#6](https://github.com/Padmavathi-1234/Campus-Guard/issues/6) | [P0][backend] Compose, environment example and Docker ignores | P0 | P0 Foundation | #4, #5 |
| [#7](https://github.com/Padmavathi-1234/Campus-Guard/issues/7) | [P0][ci] Makefile, real guardrail script and smoke script | P0 | P0 Foundation | #6 |
| [#8](https://github.com/Padmavathi-1234/Campus-Guard/issues/8) | [P0][docs] README, ADR-001, AI assistance record and P0 report | P0 | P0 Foundation | #7 |
| [#9](https://github.com/Padmavathi-1234/Campus-Guard/issues/9) | [P1][backend] User, Zone and AuditLog models with migration 0001 | P1 | P1 Identity and RBAC | #8 |
| [#10](https://github.com/Padmavathi-1234/Campus-Guard/issues/10) | [P1][backend] Database session and append-only audit service | P1 | P1 Identity and RBAC | #9 |
| [#11](https://github.com/Padmavathi-1234/Campus-Guard/issues/11) | [P1][backend] Password hashing and JWT issue/verify | P1 | P1 Identity and RBAC | #10 |
| [#12](https://github.com/Padmavathi-1234/Campus-Guard/issues/12) | [P1][backend] RBAC dependencies, scope_zone and forged-claim defence | P1 | P1 Identity and RBAC | #11 |
| [#13](https://github.com/Padmavathi-1234/Campus-Guard/issues/13) | [P1][backend] Login, /me, /zones routers and consistent error bodies | P1 | P1 Identity and RBAC | #12 |
| [#14](https://github.com/Padmavathi-1234/Campus-Guard/issues/14) | [P1][backend] Development-only seed (G12) | P1 | P1 Identity and RBAC | #13 |
| [#15](https://github.com/Padmavathi-1234/Campus-Guard/issues/15) | [P1][frontend] Login form and token session storage | P1 | P1 Identity and RBAC | #13, #3 |
| [#16](https://github.com/Padmavathi-1234/Campus-Guard/issues/16) | [P2][backend] Incident model, migration 0002 and validation schemas | P2 | P2 Incident intake and queue | #14 |
| [#17](https://github.com/Padmavathi-1234/Campus-Guard/issues/17) | [P2][backend] Incident submit service with import rule and zone rule | P2 | P2 Incident intake and queue | #16 |
| [#18](https://github.com/Padmavathi-1234/Campus-Guard/issues/18) | [P2][backend] Submit and my-reports routers | P2 | P2 Incident intake and queue | #17 |
| [#19](https://github.com/Padmavathi-1234/Campus-Guard/issues/19) | [P2][backend] Operator queue and invisible-id 404 | P2 | P2 Incident intake and queue | #18 |
| [#20](https://github.com/Padmavathi-1234/Campus-Guard/issues/20) | [P2][frontend] Report form and my reports | P2 | P2 Incident intake and queue | #18, #3 |
| [#21](https://github.com/Padmavathi-1234/Campus-Guard/issues/21) | [P3][backend] Decision and Alert models with migration 0003 | P3 | P3 Verification and alert creation | #19 |
| [#22](https://github.com/Padmavathi-1234/Campus-Guard/issues/22) | [P3][backend] Record decision service and decision router | P3 | P3 Verification and alert creation | #21 |
| [#23](https://github.com/Padmavathi-1234/Campus-Guard/issues/23) | [P3][backend] Create alert service and router with one-alert rule | P3 | P3 Verification and alert creation | #22 |
| [#24](https://github.com/Padmavathi-1234/Campus-Guard/issues/24) | [P3][backend] Gate bypass enumeration test | P3 | P3 Verification and alert creation | #23 |
| [#25](https://github.com/Padmavathi-1234/Campus-Guard/issues/25) | [P3][frontend] Decision panel and alert composer | P3 | P3 Verification and alert creation | #23, #20 |
| [#26](https://github.com/Padmavathi-1234/Campus-Guard/issues/26) | [P4][backend] Delivery, Acknowledgement and AlertUpdate models with migration 0004 | P4 | P4 Fan-out, acknowledgement, updates | #24 |
| [#27](https://github.com/Padmavathi-1234/Campus-Guard/issues/27) | [P4][backend] Notification port, InAppNotifier and recipient resolution | P4 | P4 Fan-out, acknowledgement, updates | #26 |
| [#28](https://github.com/Padmavathi-1234/Campus-Guard/issues/28) | [P4][backend] SMS, email and push stubs (G7) | P4 | P4 Fan-out, acknowledgement, updates | #27 |
| [#29](https://github.com/Padmavathi-1234/Campus-Guard/issues/29) | [P4][backend] Transactional fan-out inside alert creation | P4 | P4 Fan-out, acknowledgement, updates | #28 |
| [#30](https://github.com/Padmavathi-1234/Campus-Guard/issues/30) | [P4][backend] Active alerts and idempotent acknowledgement | P4 | P4 Fan-out, acknowledgement, updates | #29 |
| [#31](https://github.com/Padmavathi-1234/Campus-Guard/issues/31) | [P4][backend] Updates, status changes, responses and audit routes | P4 | P4 Fan-out, acknowledgement, updates | #30 |
| [#32](https://github.com/Padmavathi-1234/Campus-Guard/issues/32) | [P4][backend] End-to-end API workflow test | P4 | P4 Fan-out, acknowledgement, updates | #31 |
| [#33](https://github.com/Padmavathi-1234/Campus-Guard/issues/33) | [P4][frontend] Student and staff active alerts with acknowledge | P4 | P4 Fan-out, acknowledgement, updates | #32, #20 |
| [#34](https://github.com/Padmavathi-1234/Campus-Guard/issues/34) | [P4][frontend] Operator alert actions and response view | P4 | P4 Fan-out, acknowledgement, updates | #33 |
| [#35](https://github.com/Padmavathi-1234/Campus-Guard/issues/35) | [P5][frontend] Design tokens and base styles | P5 | P5 Frontend MVP | #8 |
| [#36](https://github.com/Padmavathi-1234/Campus-Guard/issues/36) | [P5][frontend] API client for every endpoint | P5 | P5 Frontend MVP | #31 |
| [#37](https://github.com/Padmavathi-1234/Campus-Guard/issues/37) | [P5][frontend] Auth context and route guards | P5 | P5 Frontend MVP | #36, #15 |
| [#38](https://github.com/Padmavathi-1234/Campus-Guard/issues/38) | [P5][frontend] Shared components | P5 | P5 Frontend MVP | #35 |
| [#39](https://github.com/Padmavathi-1234/Campus-Guard/issues/39) | [P5][frontend] App shell and login hero | P5 | P5 Frontend MVP | #35, #37 |
| [#40](https://github.com/Padmavathi-1234/Campus-Guard/issues/40) | [P5][frontend] Report form | P5 | P5 Frontend MVP | #38, #20 |
| [#41](https://github.com/Padmavathi-1234/Campus-Guard/issues/41) | [P5][frontend] My reports | P5 | P5 Frontend MVP | #38, #20 |
| [#42](https://github.com/Padmavathi-1234/Campus-Guard/issues/42) | [P5][frontend] Active alerts and acknowledge | P5 | P5 Frontend MVP | #38, #33 |
| [#43](https://github.com/Padmavathi-1234/Campus-Guard/issues/43) | [P5][frontend] Verification queue and decision panel | P5 | P5 Frontend MVP | #38, #25 |
| [#44](https://github.com/Padmavathi-1234/Campus-Guard/issues/44) | [P5][frontend] Alert composer and operator alerts | P5 | P5 Frontend MVP | #43, #34 |
| [#45](https://github.com/Padmavathi-1234/Campus-Guard/issues/45) | [P5][frontend] Response summary and audit view | P5 | P5 Frontend MVP | #44 |
| [#46](https://github.com/Padmavathi-1234/Campus-Guard/issues/46) | [P5][frontend] Copy and accessibility check | P5 | P5 Frontend MVP | #39, #41, #42, #45 |
| [#47](https://github.com/Padmavathi-1234/Campus-Guard/issues/47) | [P5][manual-check] Browser walkthrough for three roles on a reset database | P5 | P5 Frontend MVP | #46 |
| [#48](https://github.com/Padmavathi-1234/Campus-Guard/issues/48) | [P6][stretch] Assistance requests | P6 | P6 Stretch features | #46 |
| [#49](https://github.com/Padmavathi-1234/Campus-Guard/issues/49) | [P6][stretch] Duplicate grouping | P6 | P6 Stretch features | #46 |
| [#50](https://github.com/Padmavathi-1234/Campus-Guard/issues/50) | [P6][stretch] Zone filter for operators | P6 | P6 Stretch features | #46 |
| [#51](https://github.com/Padmavathi-1234/Campus-Guard/issues/51) | [P6][stretch] Safety updates | P6 | P6 Stretch features | #46 |
| [#52](https://github.com/Padmavathi-1234/Campus-Guard/issues/52) | [P7][testing] Full test pass and acceptance review | P7 | P7 Hardening and demo | #46 |
| [#53](https://github.com/Padmavathi-1234/Campus-Guard/issues/53) | [P7][backend] Error and rate-limit hardening | P7 | P7 Hardening and demo | #52 |
| [#54](https://github.com/Padmavathi-1234/Campus-Guard/issues/54) | [P7][ci] Developer scripts (reset, dev, offline check) | P7 | P7 Hardening and demo | #53 |
| [#55](https://github.com/Padmavathi-1234/Campus-Guard/issues/55) | [P7][backend] Docker hardening and persistence verification | P7 | P7 Hardening and demo | #54 |
| [#56](https://github.com/Padmavathi-1234/Campus-Guard/issues/56) | [P7][docs] Demo script and content review | P7 | P7 Hardening and demo | #55 |
| [#57](https://github.com/Padmavathi-1234/Campus-Guard/issues/57) | [P7][manual-check] Execute demo on a reset database | P7 | P7 Hardening and demo | #56 |
| [#58](https://github.com/Padmavathi-1234/Campus-Guard/issues/58) | [P8][aws-docs] PROPOSED architecture | P8 | P8 AWS blueprint (documentation) | #56 |
| [#59](https://github.com/Padmavathi-1234/Campus-Guard/issues/59) | [P8][aws-docs] IAM least-privilege examples | P8 | P8 AWS blueprint (documentation) | #58 |
| [#60](https://github.com/Padmavathi-1234/Campus-Guard/issues/60) | [P8][aws-docs] MVP-to-AWS mapping | P8 | P8 AWS blueprint (documentation) | #59 |
| [#61](https://github.com/Padmavathi-1234/Campus-Guard/issues/61) | [P8][aws-docs] Cost model with sources | P8 | P8 AWS blueprint (documentation) | #60 |
| [#62](https://github.com/Padmavathi-1234/Campus-Guard/issues/62) | [P8][aws-docs] Guardrail grep confirmation | P8 | P8 AWS blueprint (documentation) | #61 |
