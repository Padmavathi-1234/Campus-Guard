## What and why
Closes #ISSUE_NUMBER
Phase: P_X
Summary (2 to 4 sentences):

## Changes
-

## Tests
- [ ] Backend tests run: `cd backend && pytest -q` result: ______
- [ ] Frontend tests run: `cd frontend && npm test -- --run` result: ______
- [ ] Frontend build: `cd frontend && npm run build` result: ______
- [ ] Guardrail script: `bash scripts/check_guardrails.sh` result: ______

## Guardrails (Charter G1 to G12). Tick each that this PR touches and note evidence.
- [ ] G1 report creates pending incident only, no alert or delivery. Evidence:
- [ ] G2 only operators decide and create alerts; 409 for non-approved. Evidence:
- [ ] G3 role and zone checked on server, UI hiding is cosmetic. Evidence:
- [ ] G4 zone scope on alerts; campus-wide only by operator. Evidence:
- [ ] G5 acknowledgement unique, idempotent, visibility checked. Evidence:
- [ ] G6 privileged actions write one audit row. Evidence:
- [ ] G7 only in-app notifier implemented; no provider SDK. Evidence:
- [ ] G8 no AWS SDK in backend/app; AWS docs labelled PROPOSED. Evidence:
- [ ] G9 no secrets committed. Evidence:
- [ ] G10 no unsupported statistics, savings, carbon, competitor or safety claims in code, docs or UI copy. Evidence:
- [ ] G11 reporter identity visible only to operators. Evidence:
- [ ] G12 seed runs only in development. Evidence:
- [ ] Not applicable to this PR (write "none" if all guardrails are untouched)

## Design (only for frontend PRs; otherwise write N/A)
- [ ] Follows docs/design/DESIGN.md sections touched: ______
- [ ] Copy checked against DESIGN.md section 10 (banned terms)
- [ ] No remote fonts, icons, scripts or images added

## Docs and decisions
- [ ] Phase report section added to docs/phase-reports/
- [ ] ADR added or updated if a stack, API shape or rule changed (ADR number: ______)
- [ ] Open questions recorded in the phase report (or none)

## Merge confidence (all must be ticked to auto-merge; otherwise leave this PR open)
- [ ] Every acceptance criterion in the linked issue is checked off with evidence
- [ ] CI is green on this branch
- [ ] No open question blocks this issue
- [ ] No new dependency outside ADR-001 stack
- [ ] No change to a rule in Charter Section 2 or to the decision log entries
