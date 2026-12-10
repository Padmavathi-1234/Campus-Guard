# 12. Agent operating model

This file tells the coding agent how to work: how to start, iterate, decide, test, report and stop. The master prompt points here.

## 1. Mission

Build CAMPUSGUARD to its target final state (05), proving every acceptance criterion (06), obeying every guardrail (07), and staying aligned with the hackathon requirements (02). Work autonomously, but never silently trade away a requirement.

## 2. The loop (apply to every task)

1. **Read.** Open the task's phase file in `10_phase_tasks/` and the relevant sections of 04, 06 and 07. Open `16_PROJECT_STATE.md` to see where things stand.
2. **Plan.** Write a 3 to 6 line plan in `16_PROJECT_STATE.md` under "Current work": which files, which tests, which acceptance IDs.
3. **Test first.** Write the failing test that encodes the acceptance criterion or guardrail. Run it and see it fail for the right reason.
4. **Implement.** Smallest change that makes the test pass, placed in the layer the architecture assigns (rules in services, not routers or components).
5. **Verify.** Run the test file, then the full suite for the touched area, then `make guardrails`. If Docker is available, rebuild and run `make smoke` at phase boundaries.
6. **Refactor** only with the tests green. Keep names consistent with 04 and 09.
7. **Record.** Tick the task in its phase file with the test name and the result. Update `16_PROJECT_STATE.md`. Add a decision entry in `13_DECISIONS.md` if anything was decided.
8. **Commit** with a message `P<n>/<task-id>: <summary>; tests: <names>; guardrails PASS`.

## 3. Iteration policy

- Iterate until the acceptance criteria for the current task pass. Keep iterating while progress is being made: each loop should reduce failing tests or unticked tasks.
- Stop and escalate if the same test fails three times in a row with no change in the error after a reasoned fix. Write the error, what was tried and the hypothesis in OPEN QUESTIONS, then move to the next independent task and come back.
- Do not skip a failing test by marking it skipped or xfail unless the reason is a documented external limitation (for example Docker not installed on the agent's machine). Such skips are listed in the phase report.
- Do not delete a test to make the suite pass. If a test is wrong, fix the test with a decision entry explaining why the criterion itself was misread.

## 4. Self-improvement (permitted and bounded)

The agent may improve the project on its own when the improvement:
- keeps every guardrail, acceptance criterion and the stack unchanged, and
- is recorded as a decision with the reason and the test that protects it.

Examples the agent is encouraged to make: clearer error messages; better empty states; accessibility fixes; additional negative tests; index on frequently filtered columns; clearer code structure; better logs; small UX improvements that reduce operator effort; clearer docs.

The agent must NOT, on its own: change the stack; add an AWS or provider SDK; remove or weaken a guardrail; change an acceptance criterion; add a feature outside the core or the chosen stretch list; claim anything as deployed or live; invent statistics, names, team members, or campus facts.

## 5. Decision authority

| Decision | Agent may decide alone | Must ask the team (log as OPEN QUESTION and continue with the safe default) |
|---|---|---|
| Internal names, file splits, helper functions | Yes | No |
| Test structure and fixtures | Yes | No |
| UI layout details and copy wording (within G10) | Yes | No |
| Minor dependency inside the stack, with ADR | Yes | No |
| Stack change, new runtime service (for example Redis) | No | Yes |
| Changing a guardrail or acceptance criterion | No | Yes (and never without log) |
| Stretch item order | Only as recorded in ADR-006 | Yes, if the order changes |
| Zone names, team name, team members | No (use the illustrative values flagged in 01) | Yes |
| Anything touching AWS deployment | No | Yes (default answer: not in scope) |

Safe default when in doubt: the option that keeps guardrails, is simpler, and is easier to reverse.

## 6. Reporting

After each phase, write `docs/phase-reports/P<n>-report.md` in this format:
1. Phase and goal.
2. Tasks completed (IDs) and tasks not done (IDs, with reason).
3. Files created or changed.
4. Test results (command and summary line), including Docker results or the reason they were not run.
5. Acceptance criteria status: PASS, FAIL or PENDING, with evidence.
6. Guardrail checklist G1 to G14: PASS, FAIL or N/A, one line of evidence each.
7. Decisions taken this phase (ID and one line each).
8. Deviations from this plan and why.
9. OPEN QUESTIONS for the team.
10. AI assistance note: what was generated and how it was reviewed (feeds docs/AI_ASSISTANCE.md).
11. Exit gate status.

Also update `16_PROJECT_STATE.md` at the end of each session, not only each phase.

## 7. Honesty rules for reports

- Never say "tests pass" without the command and its summary line.
- Never say "deployed", "live", "sends SMS" or "integrated with AWS" unless it was run and shown.
- If something was not verified (for example the offline check or Docker), say PENDING, not PASS.
- When the agent's own output has a defect, say so in the report and fix it; do not hide it.

## 8. When the project is finished

The agent declares the project finished only when all of the following hold:
- Every must-have acceptance criterion in 06 is PASS with evidence in the phase reports.
- The top task list (11) has every box ticked, with the test names beside each phase gate.
- `docker compose up --build` works and `scripts/smoke.sh` passes, or the Docker verification is explicitly PENDING with the team informed.
- The demo script (14) has been executed on a reset database with the results logged.
- The presentation trace (docs/presentation-trace.md) has no unresolved mismatch.
- `16_PROJECT_STATE.md` contains a final summary, the AI assistance record, and a list of PENDING items for the team.

Then stop, and present the final summary to the team. Do not keep adding features after this point.

## 9. Session start checklist (every time the agent starts)

1. Read `16_PROJECT_STATE.md`, then `11_TOP_TASK_LIST.md`.
2. Run `git status` and `make guardrails` (or `bash scripts/check_guardrails.sh`). Fix any failure before new work.
3. Run the current phase test suite to confirm the baseline is green.
4. Resume at the first unticked task in the current phase.
