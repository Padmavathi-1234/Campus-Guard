# ADR-001: Stack and packaging

- Status: Accepted
- Date: 2026-12-10
- Source: `context/13_DECISIONS.md` (ADR-001, ADR-008) and plan section 3

## Context

The project must run fully offline for the demo, be reproducible for the judges, and
match the stack stated in the deck. The team needs one command to start the system and
one command to run the tests, on a laptop without a cloud account.

## Decision

- **Frontend:** React 19 with Vite and Tailwind CSS, React Router, Vitest and React
  Testing Library. System font stack, no remote assets (DESIGN.md section 4).
- **Backend:** Python 3.12 with FastAPI, SQLAlchemy 2 and Alembic, Pydantic 2,
  `passlib[bcrypt]` and PyJWT. Ruff for lint.
- **Data:** SQLite, one file on a Docker named volume for the demo.
- **API:** REST with one error body `{status, code, message}`.
- **Packaging:** Docker and Docker Compose. Multi-stage builds; the backend runs as
  uid 10001 and the frontend as the unprivileged nginx user (ADR-008, ADR-016).
- **CI:** GitHub Actions on every pull request: guardrail script, backend pytest,
  frontend Vitest and build.

Exact pinned versions live in `backend/requirements.txt`,
`backend/requirements-dev.txt` and `frontend/package.json` (with the lockfile).
Node 20-compatible frontend majors are recorded in ADR-013.

## Consequences

- The stack is fixed. Changing React, Tailwind, FastAPI or SQLite requires a new ADR.
- The demo is one command (`make up` or `docker compose up --build -d`) and needs no
  network after the images are built.
- The backend image has a separate `dev` stage so tests run in a container without
  shipping test dependencies in the runtime image (ADR-018).
- See ADR-008 for the container security decisions: non-root users, named volume,
  backend not published on the host, nginx proxying `/api`.

## Links

- `context/03_TECH_STACK.md`
- `docs/decisions.md` (project decision log)
- `docs/architecture.md`
