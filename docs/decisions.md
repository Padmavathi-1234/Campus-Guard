# Decision log

New entries are appended. An entry is never deleted; supersede it with a new one that
names the old ID. Source decisions ADR-001 to ADR-010 are recorded in
`context/13_DECISIONS.md`; this file records the decisions taken while building.

| ID | Decision | Reason | Status |
|---|---|---|---|
| ADR-001 | Stack: React.js with Vite and Tailwind CSS; Python 3.12 with FastAPI; SQLite via SQLAlchemy; REST APIs; Docker and Compose | Matches the deck; runs offline; one-command reproducibility | Accepted |
| ADR-008 | Non-root containers, named SQLite volume, nginx serving the build and proxying /api | Reproducible demo; no secrets in images; backend not exposed on the host | Accepted |
| ADR-011 | Merge protection is the CI gate (`ci` must pass) plus the PR merge-confidence checklist. GitHub branch protection is not enabled because the repository is private on a plan without the feature (API returns 403). | A required check cannot be configured; CI still runs on every PR and the agent never merges without it. Re-check if the repository becomes public or the plan changes. | Accepted, with OPEN QUESTION OQ-001 |
| ADR-012 | The CI workflow guards the backend and frontend steps with `hashFiles(...)` until the app entry points exist, and the P0 documentation issue (#8) removes the guards. Backend runs when `backend/tests/test_*.py` exists; frontend runs when `frontend/index.html` exists. | The repository is empty before P0 and the issues land in order, so a step would fail on a missing directory or on pytest/vitest finding no tests. The guards test for real entry points, not just directories, and are removed before P0 exits. Not a weakening of the gate once P0 lands. | Accepted, temporary |
| ADR-013 | Frontend toolchain is pinned to Node 20-compatible majors: Vite 6.4.6, Vitest 3.2.7, jsdom 26.1.0, `@testing-library/jest-dom` 6.9.1, `@vitejs/plugin-react` 5.2.0. | The CI gate pins Node 20 (plan and prompt Part A2). The newest Vite 8, Vitest 5 and jsdom 31 require Node 22+ and would fail the gate. Moving to Node 22 requires an ADR that changes the CI workflow. | Accepted |
| ADR-014 | `scripts/merge_when_green.sh` merges only when every check conclusion is SUCCESS, the PR is MERGEABLE and the `needs-human` label is absent. | GitHub has no branch protection on this private repository (ADR-011), and `gh pr checks --watch` can flake. The script reads conclusions instead of statuses and refuses on any non-SUCCESS conclusion. | Accepted |
| ADR-015 | CI installs `backend/requirements-dev.txt` (which includes the runtime file) before running pytest. | The prompted workflow installed only `requirements.txt`, so `pytest` was absent and the first backend PR failed with exit 127. Runtime and dev dependencies are already split in ADR-001's layout. | Accepted |
