# Decision log

New entries are appended. An entry is never deleted; supersede it with a new one that
names the old ID. Source decisions ADR-001 to ADR-010 are recorded in
`context/13_DECISIONS.md`; this file records the decisions taken while building.

| ID | Decision | Reason | Status |
|---|---|---|---|
| ADR-001 | Stack: React.js with Vite and Tailwind CSS; Python 3.12 with FastAPI; SQLite via SQLAlchemy; REST APIs; Docker and Compose | Matches the deck; runs offline; one-command reproducibility | Accepted |
| ADR-008 | Non-root containers, named SQLite volume, nginx serving the build and proxying /api | Reproducible demo; no secrets in images; backend not exposed on the host | Accepted |
| ADR-011 | Merge protection is the CI gate (`ci` must pass) plus the PR merge-confidence checklist. GitHub branch protection is not enabled because the repository is private on a plan without the feature (API returns 403). | A required check cannot be configured; CI still runs on every PR and the agent never merges without it. Re-check if the repository becomes public or the plan changes. | Accepted, with OPEN QUESTION OQ-001 |
| ADR-012 | The CI workflow guards the backend and frontend steps with `hashFiles(...)` until P0 lands, and the P0 documentation issue removes the guards. | The repository is empty before P0, so the steps would fail on missing directories. The guard is temporary and tracked as a task, not a weakening of the gate. | Accepted, temporary |
