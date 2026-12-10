# 15. Judging and direction checks

Used by mentors and by the team before submission. The project is on course if every red flag below is absent and the evidence questions are answered.

## 1. Red flags (stop and fix before any other feedback)

| Red flag | What it looks like | Breaks |
|---|---|---|
| Reports auto-broadcast | A report creates an alert, delivery or broadcast without an operator decision | G1, AC-GATE-1 |
| Access control only in the UI | A hidden button is still reachable through the API by the wrong role | G3, AC-RBAC-2 |
| Gate bypass | Any route creates an alert from a pending or rejected incident | G2, AC-GATE-3 |
| AWS claimed as deployed or live SMS | Docs, README, UI or deck say so without a run log | G8, G13 |
| Unsourced statistics or claims | Numbers or comparisons without a reference or a test | G10, AC-GR-2 |
| Secrets committed | A key, password or token in the repository or its history | G9 |
| Stub presented as working | An SMS, email or push feature described as live | G7 |
| Docker claimed but not run | "Runs with Docker" without the smoke test output | AC-DOCKER-1 |

## 2. Evidence questions for each checkpoint

1. Run `docker compose up --build` (or the documented fallback). Does the app load and does `/api/health` return ok?
2. Run the three-role flow from 14. Does each step match the expected result?
3. Ask the agent for the test summary lines. Do they match the acceptance criteria in 06?
4. Run `make guardrails`. Is the result PASS?
5. Open `docs/aws/PROPOSED.md`. Is every AWS claim labelled PROPOSED or sourced?
6. Open `docs/presentation-trace.md`. Does each deck claim have a trace?
7. Open `docs/AI_ASSISTANCE.md`. Is it current?
8. Ask for one stretch item. Does it have tests and an ADR entry if its API shape changed?

## 3. Plan-to-build match

| Question | On track if | Off track if |
|---|---|---|
| Does the code follow the layers in 04? | Rules are in services; routers thin; UI calls API | Rules in routers or React components |
| Is the core demo stable? | Steps 1 to 14 run unchanged after each phase | Core breaks when stretch is added |
| Is the scope still sensible? | Stretch items finished one at a time | Several half-built items |
| Does the pitch match the build? | Every feature claimed is demonstrable or labelled proposed | Deck promises unbuilt features |
| Did the agent use its judgement well? | Self-improvements are logged and protected by tests | Silent changes or rule weakening |

## 4. Scoring guide for direction reviews (qualitative)

- **On course:** no red flags; evidence answers all yes; plan-to-build match all on track.
- **Adjust:** no red flags; one or two evidence gaps; fix within a phase.
- **Stop and fix:** any red flag, or the core demo fails.
