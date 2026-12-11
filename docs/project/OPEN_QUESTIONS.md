# Open questions

Questions that need a human or team decision. The agent continues with the safe
default where one exists and never silently changes a rule.

| ID | Question | Safe default used | Blocks | Status |
|---|---|---|---|---|
| OQ-001 | GitHub branch protection on `main` cannot be enabled (private repo, feature unavailable: HTTP 403). Should the repository be made public or upgraded so a required status check can be set? | CI gate and the PR merge-confidence checklist; the agent does not merge a red PR. | Nothing today; a human should re-check before submission. | Open |
| OQ-002 | RESOLVED (2026-12-10): `context/CAMPUSGUARD_Implementation_Plan.pdf` contains Section 8.0 (Global Charter) and Sections 8.1 to 8.9 (phase prompts). There is no `10_phase_tasks/` folder; the phase task detail lives in those sections plus `context/P0_*.md` to `context/P4_*.md`. | Issues were reconciled with Section 8.1 to 8.9 on 2026-12-10 (recipient rule, staff route reuse, safety update limits, DynamoDB keys, E2E rejected report). | Nothing. | Closed |
| OQ-003 | RESOLVED (2026-12-10): Section 8.6 of the PDF is the P5 task list and it agrees with prompt Part C8. | Used Part C8 and DESIGN.md; added the staff-route reuse note from 8.6 item 3 to issues #40 to #42. | Nothing. | Closed |
| OQ-004 | Plan Section 5 step 6 says "alert view recorded only if acknowledged", which is ambiguous and implies view tracking. | No view tracking is built. | P5-8 and the audit view. | Open |
| OQ-005 | Zone names are illustrative until the campus confirms (ADR-005). | Hostel A, Academic Block, Library, Canteen, Sports Ground. | P1 seed, P5 copy. | Open |
| OQ-006 | RESOLVED (2026-12-11): User confirmed implementing all four P6 stretch items in ADR-006 order (`#48` assistance requests, `#49` duplicate grouping, `#50` zone filter, `#51` safety updates) and merging to `main`. | Implemented all 4 P6 items with automated tests and guardrails intact. | Nothing. | Closed |
