# CAMPUSGUARD

Intelligent Campus Emergency Coordination System. Students and staff report incidents;
authorised operators verify them and publish in-app alerts; users acknowledge alerts and
operators see the responses in one place.

**Beyond Alerts. Towards Coordinated Safety.**

Entry for AWS Archathon 2026, Problem Statement 4: Campus Emergency Alert Hub
(domain: Campus Safety; category: Pub/Sub and Access Control).

## Honesty statement

- The local MVP runs without any cloud account and **does not call AWS**.
- Alerts are **in-app only**. SMS, email and push are interfaces with stub
  implementations and are not delivered.
- The AWS architecture in `docs/aws/` (documented in P8) is **PROPOSED** and is not deployed.
- No statistic, saving or safety guarantee is claimed anywhere in this repository.

## Status

Phases P0 (foundation and Docker skeleton), P1 (identity and RBAC), P2 (incident intake
and queue), P3 (verification decisions and alert creation), P4 (fan-out, acknowledgement,
response summary, and delivery retry/DLQ), P5 (frontend MVP), and P6 (stretch features
#48–#51 and login-page student self-registration) are complete; P7 (hardening, developer
scripts, and demo verification) is implemented and verified locally (Docker host checks
pending). See `docs/phase-reports/` for the evidence recorded at each gate.

## Quick start (Docker)

Requirements: Docker Desktop (or Docker Engine with Compose v2).

```bash
cp .env.example .env
docker compose up --build -d
```

Open http://localhost:8080. The first build takes a few minutes; afterwards the stack
starts in seconds. Both services report `healthy` in `docker compose ps`.

The backend has no published host port. All traffic goes through nginx, which serves the
SPA and proxies `/api/` to `backend:8000` with the prefix stripped. Data lives in the
named volume `campusguard-data` at `/data/campusguard.db`.

`make up` is the same command if `make` is installed.

## Run without Docker (development)

Backend:

```bash
python -m venv backend/.venv
backend/.venv/Scripts/pip install -r backend/requirements-dev.txt   # Windows
# source backend/.venv/bin/activate && pip install -r backend/requirements-dev.txt   # macOS/Linux
cd backend
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

Frontend (second terminal):

```bash
cd frontend
npm ci
npm run dev
```

Vite serves http://localhost:5173 and proxies `/api` to `http://127.0.0.1:8000`.

## Tests and checks

| What | Command |
|---|---|
| Backend tests | `cd backend && pytest -q` |
| Backend tests in the container | `docker compose --profile tools run --rm backend-dev pytest -q` |
| Frontend tests | `cd frontend && npm test -- --run` |
| Frontend build | `cd frontend && npm run build` |
| Lint | `make lint` (ruff + eslint) |
| Guardrails G7/G8/G9 | `bash scripts/check_guardrails.sh` |
| Smoke checks against the running stack | `bash scripts/smoke.sh` |
| Offline internal-network check | `make offline-check` (`bash scripts/offline_check.sh`) |
| Production seed & config guard check | `make seed-check` (`bash scripts/seed_check.sh`) |
| DLQ fault-injection & restart check | `make fault-check` (`bash scripts/fault_inject_check.sh`) |
| API walkthrough fallback | `make demo-api` (`bash scripts/demo_api.sh`) |
| CI gate | GitHub Actions on every pull request |

`make test` runs the backend suite in the compose `tools` profile and the frontend suite
locally.

## Reset

The demo data is disposable. On a development machine only:

```bash
make reset
```

This refuses unless `APP_ENV=development` is set in `.env`, then drops the
`campusguard-data` volume, rebuilds the stack and runs the seed. It deletes all local
data.

If `make` is not available: `docker compose down -v && docker compose up --build -d`.

## Demo accounts

Accounts are created by the development seed (`python -m app.seed`, refuses unless
`APP_ENV=development`), never by self-registration. Zones (`Hostel A`, `Academic Block`,
`Library`, `Canteen`, `Sports Ground`) are illustrative until confirmed (ADR-005).

| Role | Email | Zone | Password |
|---|---|---|---|
| Student | `student@campusguard.local` | Hostel A | `SEED_PASSWORD` from `.env` (random and printed once if empty) |
| Staff | `staff@campusguard.local` | Hostel A | same |
| Operator | `operator@campusguard.local` | Campus-wide (`None`) | same |

## Documentation

- `docs/architecture.md` - in-repo copy of the layers, permissions, data model, API
  surface and ports (source: `context/04_ARCHITECTURE.md`).
- `docs/demo-script.md` - 5-minute three-role and DLQ demo walkthrough.
- `docs/adr/ADR-001-stack.md` - the frozen stack and packaging decision.
- `docs/decisions.md` - the project decision log (ADR-011 to ADR-019).
- `docs/design/DESIGN.md` - visual source of truth for the frontend.
- `docs/phase-reports/` - one report per phase with command summary lines.
- `docs/AI_ASSISTANCE.md` - the AI assistance record required by G14.
- `docs/aws/` - PROPOSED AWS architecture (documentation only, scheduled in P8).
- `context/` - project context, guardrails, implementation plan, acceptance criteria and
  phase task lists (source material).

## Guardrails

Non-negotiable rules are in `context/07_GUARDRAILS.md` (G1 to G14). The guardrail script
is `scripts/check_guardrails.sh` and runs in CI on every pull request. It fails on AWS
or provider SDK imports, a tracked `.env`, and AWS access-key patterns.
