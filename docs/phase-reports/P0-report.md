# P0 phase report

## Issue #1 - Repository layout and pinned stack

- Issue: #1 `[P0][backend] Repository layout and pinned stack`
- Branch: `chore/1-repo-layout`
- Date: 2026-12-10

### Files created or changed

- `backend/requirements.txt`, `backend/requirements-dev.txt` (pinned runtime and dev versions).
- `backend/pyproject.toml` (ruff and pytest configuration).
- `backend/app/__init__.py`, `backend/app/services/__init__.py`, `backend/app/routers/__init__.py`.
- `backend/alembic/versions/.gitkeep`.
- `frontend/package.json`, `frontend/package-lock.json`.
- `frontend/tests/.gitkeep`, `frontend/public/.gitkeep`.
- `scripts/merge_when_green.sh` (CI merge gate requested by the team; executable bit set).
- `context/CAMPUSGUARD_Implementation_Plan.pdf` moved from the repository root (identical blob `e0f25f1`), no content change.
- `docs/project/OPEN_QUESTIONS.md` (OQ-002 and OQ-003 closed against plan Section 8).

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt` | `Requirement already satisfied: ...` for every pinned package (installed via `requirements-dev.txt`) | 0 |
| `npm ci` (in `frontend/`) | `added 308 packages in 30s` | 0 |
| `bash scripts/check_guardrails.sh` | `placeholder: replaced in P0` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G1 | N/A | No incident or alert code yet. |
| G2 | N/A | No decision or alert code yet. |
| G3 | N/A | No protected endpoint yet. |
| G4 | N/A | No alert scope code yet. |
| G5 | N/A | No acknowledgement code yet. |
| G6 | N/A | No privileged action yet. |
| G7 | PASS | Only FastAPI/SQLAlchemy/Pydantic pinned; no Twilio, SendGrid, Firebase or pywebpush. |
| G8 | PASS | No boto3, botocore or aws-sdk in either requirements file. |
| G9 | PASS | No `.env` committed; `.gitignore` covers it; no key material added. |
| G10 | N/A | No user-facing copy in this issue. |
| G11 | N/A | No incident data yet. |
| G12 | N/A | No seed yet. |
| G13 | PASS | README states the MVP does not call AWS. |
| G14 | PASS | `docs/AI_ASSISTANCE.md` created in issue #8; this report records the work. |

### Design compliance

N/A for this issue (no frontend screens). The dependency set follows ADR-001 and DESIGN.md section 4 (system fonts, no icon font).

### Deviations and open questions

- Local Python is 3.11.7; the CI runner and the target are 3.12. The venv is only a local check; pinned versions have 3.12 wheels (CI proves it on the first backend PR).
- The frontend toolchain is pinned to majors that support the Node 20 runtime in the CI gate: Vite 6.4.6, Vitest 3.2.7, jsdom 26.1.0, `@testing-library/jest-dom` 6.9.1. The newest Vite 8, Vitest 5 and jsdom 31 require Node 22+ and would break the specified CI. Recorded as ADR-013.
- `eslint@9.39.5` prints an upstream deprecation notice; it still runs. Revisit only if ADR-001 changes.
- No open question blocks this issue.
