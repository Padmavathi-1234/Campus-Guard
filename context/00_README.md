# CAMPUSGUARD: Agent Context Folder

This folder is everything a coding agent needs to build the CAMPUSGUARD project from start to finish, make sound decisions on its own, and know when it is done. Read it in the order below. The master prompt is in `MASTER_PROMPT.md` (the file you give the agent).

## Reading order

1. `01_PROJECT_CONTEXT.md`: what we are building, why, for whom, and everything decided so far.
2. `02_HACKATHON_REQUIREMENTS.md`: what the AWS Archathon 2026 judges require, and where each requirement is met.
3. `03_TECH_STACK.md`: the exact technologies and versions.
4. `04_ARCHITECTURE.md`: layered architecture (local MVP and proposed AWS), core workflow, data model, API.
5. `05_TARGET_FINAL_STATE.md`: what "finished" looks like.
6. `06_ACCEPTANCE_CRITERIA.md`: testable criteria that decide whether the project is finished.
7. `07_GUARDRAILS.md`: rules that must never be broken.
8. `08_DOCKER.md`: how the project is containerised and run.
9. `09_IMPLEMENTATION_PLAN.md`: the detailed plan, repository layout and phase order.
10. `10_phase_tasks/`: task list per phase (P0 to P9), with tests and done criteria.
11. `11_TOP_TASK_LIST.md`: the master checklist of phases and test gates. The agent ticks it off.
12. `12_AGENT_OPERATING_MODEL.md`: how the agent works, iterates, decides, reports, and stops.
13. `13_DECISIONS.md`: decision log, including what the agent may decide alone.
14. `14_DEMO_SCRIPT.md`: the demo the judges will see.
15. `15_JUDGING_CHECKS.md`: red flags and direction checks used by mentors.
16. `16_PROJECT_STATE.md`: live status file the agent updates after every work session.
20_reference/: glossary, references, source problem statement text.

## Rules for everyone using this folder

- The guardrails in `07_GUARDRAILS.md` override every other file.
- Nothing is deployed to AWS. The MVP never calls AWS. AWS material is labelled PROPOSED.
- Claims in code, UI copy, documentation and the pitch must be traceable to a source or to a passing test.
- Keep the folder current: when a decision changes, update `13_DECISIONS.md`; when progress changes, update `16_PROJECT_STATE.md`.
