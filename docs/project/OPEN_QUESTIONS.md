# Open questions

Questions that need a human or team decision. The agent continues with the safe
default where one exists and never silently changes a rule.

| ID | Question | Safe default used | Blocks | Status |
|---|---|---|---|---|
| OQ-001 | GitHub branch protection on `main` cannot be enabled (private repo, feature unavailable: HTTP 403). Should the repository be made public or upgraded so a required status check can be set? | CI gate and the PR merge-confidence checklist; the agent does not merge a red PR. | Nothing today; a human should re-check before submission. | Open |
| OQ-002 | `context/09_IMPLEMENTATION_PLAN.md` has no Section 8 and there is no `10_phase_tasks/` folder; the phase task files are `context/P0_*.md` to `context/P4_*.md`. The master prompt references Section 8.1 to 8.9. | Issues were derived from the phase task files, architecture 04, acceptance 06 and DESIGN.md. | Nothing; documented so the mapping is explicit. | Open |
| OQ-003 | There is no P5 task file in `context/`; the P5 issue set comes from prompt Part C8. | Used prompt Part C8 and DESIGN.md. | Nothing. | Open |
| OQ-004 | Plan Section 5 step 6 says "alert view recorded only if acknowledged", which is ambiguous and implies view tracking. | No view tracking is built. | P5-8 and the audit view. | Open |
| OQ-005 | Zone names are illustrative until the campus confirms (ADR-005). | Hostel A, Academic Block, Library, Canteen, Sports Ground. | P1 seed, P5 copy. | Open |
| OQ-006 | Stretch order ADR-006 is "Proposed, team to confirm"; P6 issues are therefore labelled `blocked` and `open-question`. | Do not start P6. | P6 milestone. | Open |
