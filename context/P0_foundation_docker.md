# P0: Foundation and Docker skeleton

Goal: a runnable, containerised, guarded empty system. Read 03, 08, 09 (section 4 P0), 07.
Acceptance in scope: AC-DOCKER-1 (partial), AC-GR-1.
Exit gate: `make up` brings both services healthy; `make smoke` passes; `make test` (backend) passes; `make guardrails` passes; ADR-001 written.

## Tasks

- [ ] P0-T01 Create the repository layout in 09 section 2 (empty files allowed where listed). Add .gitignore (node_modules, __pycache__, .env, *.db, dist, .venv).
  - Verify: `tree` (or `find`) matches the layout.
- [ ] P0-T02 Pin the stack. Verify the latest stable patch of each item in 03 and write exact versions to requirements.txt, requirements-dev.txt and package.json / lockfile.
  - Verify: `pip install -r requirements.txt` and `npm ci` succeed.
- [ ] P0-T03 Backend app factory in app/main.py with logging setup, error handler (consistent JSON error body), and router registration point.
  - Verify: `uvicorn app.main:app` starts.
- [ ] P0-T04 config.py with pydantic-settings: APP_ENV (development|test|production), DATABASE_URL, JWT_SECRET, JWT_EXPIRY_MINUTES, SEED_PASSWORD, LOG_LEVEL, CORS_ORIGINS. Refuse production start without JWT_SECRET.
  - Test: tests/test_config_guard.py (production without secret refuses; development allows with logged warning).
- [ ] P0-T05 GET /health returns {status, version, environment}; no secret fields.
  - Test: tests/test_health.py (200, status ok, no key containing secret or password).
- [ ] P0-T06 Frontend skeleton: Vite React app, Tailwind configured, route shells for /login, /student, /staff, /operator; api/client.js reads VITE_API_BASE_URL.
  - Test: `npm run build` succeeds; one Vitest smoke test renders the login route.
- [ ] P0-T07 backend/Dockerfile (non-root uid 10001, HEALTHCHECK via Python one-liner, entrypoint.sh running migrations then uvicorn). Alembic initialised (empty baseline) so the entrypoint works.
  - Verify: `docker build ./backend` succeeds.
- [ ] P0-T08 frontend/Dockerfile (multi-stage: node build with VITE_API_BASE_URL=/api, nginx:alpine runtime) and frontend/nginx.conf (SPA fallback, /api/ proxy to backend:8000 with prefix stripped, security headers, client_max_body_size 1m).
  - Verify: `docker build ./frontend` succeeds.
- [ ] P0-T09 docker-compose.yml per 08 section 6 (backend without published ports; frontend on 8080; named volume campusguard-data; depends_on with health condition; restart policies).
  - Verify: `docker compose config` valid; `docker compose up --build -d` shows both healthy.
- [ ] P0-T10 .env.example with every variable documented; .dockerignore files.
  - Verify: `grep -r` shows no real secret in tracked files.
- [ ] P0-T11 Makefile with targets: up, down, logs, seed, reset, test, lint, guardrails, smoke.
- [ ] P0-T12 scripts/check_guardrails.sh: fails on boto3/botocore/AWS SDK imports in backend/app; provider SDK imports (twilio, sendgrid, firebase_admin, pywebpush, boto3 SNS usage); tracked .env file; AWS access key pattern (AKIA + 16 uppercase/digits) in tracked files.
  - Test: create a temporary bad file in a scratch copy and confirm the script fails (record this check).
- [ ] P0-T13 scripts/smoke.sh: GET http://localhost:8080/ returns 200; GET /api/health returns status ok; GET /api/alerts/active without token returns 401 (the route may be stubbed as 401 in P0 by returning 401 for any unauthenticated request on a placeholder route).
- [ ] P0-T14 README.md: what it is, Docker run steps, non-Docker run steps, tests, reset, demo accounts placeholder, statement "the MVP does not call AWS".
- [ ] P0-T15 docs/adr/ADR-001-stack.md recording the stack and the Docker packaging decision (ADR-001, ADR-008 cross-reference). Create docs/AI_ASSISTANCE.md with the first entry. Create docs/phase-reports/P0-report.md.

## Phase tests to pass
- tests/test_health.py, tests/test_config_guard.py, frontend smoke test, scripts/check_guardrails.sh, scripts/smoke.sh.
