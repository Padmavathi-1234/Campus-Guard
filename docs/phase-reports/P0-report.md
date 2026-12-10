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

## Issue #2 - App factory, config guard and health endpoint

- Issue: #2 `[P0][backend] App factory, config guard and health endpoint`
- Branch: `feat/2-app-factory`
- Date: 2026-12-10

### Files created or changed

- `backend/app/main.py` (factory, CORS, error handlers, router registration).
- `backend/app/config.py` (pydantic-settings and the production `JWT_SECRET` guard).
- `backend/app/logging_setup.py` (JSON logging).
- `backend/app/errors.py` (one `{status, code, message}` error shape).
- `backend/app/routers/health.py`, `backend/app/__init__.py`.
- `backend/tests/conftest.py`, `backend/tests/test_health.py`, `backend/tests/test_config_guard.py`.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `python -m pytest -q` (backend) | `9 passed, 1 warning in 0.06s` | 0 |
| `python -m ruff check .` (backend) | `All checks passed!` | 0 |
| `python -m uvicorn app.main:app --port 8011` then `GET /health` | `{"status":"ok","version":"0.1.0","environment":"development"}`, HTTP 200 | 0 |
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
| G7 | PASS | No provider SDK imported; only FastAPI, Pydantic and stdlib. |
| G8 | PASS | No AWS SDK imported; no AWS call. |
| G9 | PASS | Secrets come from `Settings`; the JSON formatter does not log them and `/health` exposes none (test asserts no secret/password/token/key field). |
| G10 | PASS | No statistics or safety claims; `/health` returns only status, version, environment. |
| G11 | N/A | No incident data yet. |
| G12 | PASS | Production refuses to start without a real `JWT_SECRET`; development uses a logged fallback only. |
| G13 | PASS | No deployment claim. |
| G14 | PASS | This report records the work. |

### Design compliance

N/A (no screens). `/health` exposes no design surface.

### Deviations and open questions

- `docs_url` is disabled when `APP_ENV=production`; not required by the plan but consistent with "no stack traces outside development". No ADR needed.
- The error shape `{status, code, message}` is fixed now so the P5 API client can match it.
- No open question blocks this issue.

## Issue #3 - Vite and Tailwind shell

- Issue: #3 `[P0][frontend] Vite and Tailwind shell`
- Branch: `feat/3-frontend-shell`
- Date: 2026-12-10

### Files created or changed

- `frontend/index.html`, `frontend/vite.config.js` (dev proxy `/api` -> `127.0.0.1:8000`, Vitest jsdom config).
- `frontend/tailwind.config.js`, `frontend/postcss.config.js` (design tokens from DESIGN.md section 4: shout yellow, void, surface, line, muted text, system font stack).
- `frontend/src/index.css`, `frontend/src/main.jsx`.
- `frontend/src/App.jsx` with `/login`, `/student`, `/staff`, `/operator` and a `*` redirect to `/login`.
- `frontend/src/api/client.js` (reads `VITE_API_BASE_URL`, one `request` helper, `ApiError`/`NetworkError` normalised to `{status, code, message}`).
- Role page shells: `LoginPage`, `StudentHome`, `StaffHome`, `OperatorHome`.
- `frontend/tests/setup.js`, `frontend/tests/app.test.jsx`.
- `frontend/package.json`: removed the byte-order mark introduced by the earlier PowerShell write.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `npm test -- --run` (frontend) | `Test Files 1 passed (1)` / `Tests 2 passed (2)` | 0 |
| `npm run build` (frontend) | `✓ built in 1.87s` (45 modules) | 0 |
| `npm ci` (frontend) | `added 308 packages in 30s` | 0 |
| `bash scripts/check_guardrails.sh` | `placeholder: replaced in P0` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G1 | N/A | No incident or alert UI yet. |
| G2 | N/A | No decision UI yet. |
| G3 | PASS | No route renders protected data; the shell shows headings only. The client attaches a token only when one is passed. |
| G4 | N/A | No alert scope code yet. |
| G5 | N/A | No acknowledgement code yet. |
| G6 | N/A | No privileged action yet. |
| G7 | PASS | Notifier channel not reachable from the frontend; no provider library. |
| G8 | PASS | No AWS SDK, no AWS URL. |
| G9 | PASS | No secret or key in source; `VITE_API_BASE_URL` is a URL only. |
| G10 | PASS | Only the DESIGN.md tagline ("Beyond Alerts. Towards Coordinated Safety.") and neutral shell copy; no statistics or safety claims. |
| G11 | N/A | No incident data yet. |
| G12 | N/A | No seed yet. |
| G13 | PASS | No deployment claim; the client defaults to the local `/api` proxy. |
| G14 | PASS | This report records the work. |

### Design compliance

- Design tokens follow DESIGN.md section 4 (system font stack, shout yellow `#FDE047`, dark surfaces, no remote font, no icon font).
- The tagline matches DESIGN.md section 6 (Login) exactly.
- Full screens and states land in P5 against the same tokens.

### Deviations and open questions

- Shell copy is intentionally minimal; it is not the final screen copy (P5 owns that).
- The `*` route redirects to `/login` so no unknown path renders a blank page.
- No open question blocks this issue.

## Issue #4 - Backend container and Alembic baseline

- Issue: #4 `[P0][backend] Backend container and Alembic baseline`
- Branch: `feat/4-backend-container`
- Date: 2026-12-10

### Files created or changed

- `backend/Dockerfile`: python:3.12-slim, pinned requirements, non-root uid/gid 10001, `/data` owned by it, stdlib `HEALTHCHECK`, `entrypoint.sh` as entrypoint.
- `backend/entrypoint.sh`: `alembic upgrade head` then `exec uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- `backend/.dockerignore`: excludes `.venv`, caches, `*.db`, `.env`, `.git`; keeps `tests/` because compose runs pytest in the image.
- `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`.
- `backend/alembic/versions/0001_baseline.py`: empty baseline so `upgrade head` works from an empty database.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `docker build -t campusguard-backend:test ./backend` | `naming to docker.io/library/campusguard-backend:test done` | 0 |
| `docker run` with `DATABASE_URL=sqlite:////data/campusguard.db`, then `GET /health` | container `Up 8 seconds (healthy)`, `{"status":"ok","version":"0.1.0","environment":"development"}` | 0 |
| `docker inspect --format 'user={{.Config.User}} health={{.State.Health.Status}}'` | `user=10001 health=healthy` | 0 |
| `docker exec ... id` | `uid=10001(appuser) gid=10001(appuser)` | 0 |
| `docker exec ... select version_num from alembic_version` | `[('0001_baseline',)]` | 0 |
| `DATABASE_URL=sqlite:///./tmp_baseline.db alembic upgrade head` on an empty file | `Running upgrade  -> 0001_baseline`, exit 0 | 0 |
| `python -m pytest -q` (backend) | `9 passed, 1 warning in 0.16s` | 0 |
| `python -m ruff check .` (backend) | `All checks passed!` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G7 | PASS | Runtime requirements unchanged; no provider SDK in the image. |
| G8 | PASS | No AWS SDK; the image never calls AWS. The health probe is a local HTTP GET. |
| G9 | PASS | No secret in the image or the Dockerfile; `JWT_SECRET` and `DATABASE_URL` are runtime env. `.dockerignore` excludes `.env` and `*.db`. |
| G13 | PASS | README/plan still state the MVP does not call AWS; no deployment script runs by default. |
| G1-G6, G10-G12, G14 | N/A | No product behaviour in this issue. |

### Design compliance

N/A (no screens).

### Deviations and open questions

- The Dockerfile installs only `requirements.txt` (runtime). `tests/` is copied so `docker compose run --rm backend pytest -q` needs `requirements-dev.txt` mounted or installed by the caller; the compose task (#6) records the exact command. Locally the venv runs the suite.
- `alembic/env.py` sets `render_as_batch=True` for SQLite so later `ALTER` migrations work without table rebuilds being hand-written.
- No open question blocks this issue.

## Issue #5 - Frontend container and nginx proxy

- Issue: #5 `[P0][frontend] Frontend container and nginx proxy`
- Branch: `feat/5-frontend-container`
- Date: 2026-12-10

### Files created or changed

- `frontend/Dockerfile`: `node:20-alpine` build stage with `VITE_API_BASE_URL=/api`, `nginxinc/nginx-unprivileged:1.27-alpine` runtime, wget healthcheck (ADR-016).
- `frontend/nginx.conf`: SPA fallback, `/api/` prefix strip to `backend:8000`, security headers, `client_max_body_size 1m`, request-time DNS resolution through Docker's resolver.
- `frontend/.dockerignore`: no `node_modules`, `dist`, `.git`, `.env`, `tests`.
- `.gitattributes`: LF for shell, Mako and YAML files (ADR-017).

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `docker build -t campusguard-frontend:test ./frontend` | `naming to docker.io/library/campusguard-frontend:test done` | 0 |
| `docker run --rm --entrypoint nginx campusguard-frontend:test -t` | `nginx: configuration file /etc/nginx/nginx.conf test is successful` | 0 |
| `docker run` then `GET /` and `GET /staff` | both `200`; headers `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` | 0 |
| `docker inspect` + `docker exec id` | `user=101 health=healthy`, `uid=101(nginx) gid=101(nginx)` | 0 |
| Frontend + backend on a shared network, `GET /api/health` | `{"status":"ok","version":"0.1.0","environment":"development"}` | 0 |
| `npm test -- --run` (frontend) | `Test Files 1 passed (1)` / `Tests 2 passed (2)` | 0 |
| `npm run build` (frontend) | `✓ built in 1.87s` | 0 |
| `bash scripts/check_guardrails.sh` | `placeholder: replaced in P0` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G7 | PASS | No provider SDK; the image only serves static files and proxies to the local backend. |
| G8 | PASS | No AWS SDK; no AWS endpoint; the proxy target is the compose service `backend:8000`. |
| G9 | PASS | No secret baked into the image; `.dockerignore` excludes `.env`; nginx config contains no credentials. |
| G10 | PASS | Image serves the existing shell; no new copy or claim. |
| G13 | PASS | The proxy is local compose only; no deployment claim. |
| G1-G6, G11, G12, G14 | N/A | No product behaviour in this issue. |

### Design compliance

N/A for layout (shell unchanged). Security headers (`nosniff`, `no-referrer`, `DENY`) are applied to every response.

### Deviations and open questions

- `nginxinc/nginx-unprivileged:1.27-alpine` replaces `nginx:1.27-alpine` so the container runs as uid 101 and still passes the phase exit check that both containers are non-root (ADR-016). The host port stays 8080; compose maps `8080:8080`.
- Upstream DNS is resolved per request (`resolver 127.0.0.11` plus a variable `proxy_pass`). A static `proxy_pass http://backend:8000/` made `nginx -t` fail when the backend container was absent and stale after a backend restart.
- `backend/entrypoint.sh` was rewritten to LF after a Windows checkout turned it into CRLF, which broke the container with `exec /app/entrypoint.sh: no such file or directory`; `.gitattributes` now prevents a repeat (ADR-017).
- No open question blocks this issue.

## Issue #6 - Compose, environment example and Docker ignores

- Issue: #6 `[P0][backend] Compose, environment example and Docker ignores`
- Branch: `feat/6-compose`
- Date: 2026-12-10

### Files created or changed

- `docker-compose.yml`: one network, named volume `campusguard-data:/data`, backend without published ports, frontend on `8080:8080`, health-gated `depends_on`, `restart: unless-stopped`, optional `.env` (`required: false`).
- `.env.example`: every variable documented with placeholder values only.
- `.dockerignore` at the repository root (per-service files landed in #4 and #5).

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `docker compose config --quiet` | `compose config OK` | 0 |
| `docker compose up --build -d` | both containers created; backend `Healthy` before frontend starts | 0 |
| `docker compose ps` | `campusguard-backend-1 Up (healthy) 8000/tcp`; `campusguard-frontend-1 Up (healthy) 0.0.0.0:8080->8080/tcp` | 0 |
| `GET http://127.0.0.1:8080/` | `200` | 0 |
| `GET http://127.0.0.1:8080/api/health` | `{"status":"ok","version":"0.1.0","environment":"development"}` | 0 |
| `docker compose config --format json` | backend has no published ports; volume `campusguard-data` -> `/data`; frontend `8080` -> `8080`; `depends_on: service_healthy` | 0 |
| `git check-ignore .env` | `.env` is ignored | 0 |
| `python -m pytest -q` (backend) | `9 passed, 1 warning in 0.16s` | 0 |
| `npm test -- --run` (frontend) | `Test Files 1 passed (1)` / `Tests 2 passed (2)` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G9 | PASS | `.env.example` has placeholders only; the real `.env` is git-ignored and excluded from every build context. |
| G7 | PASS | No provider SDK added. |
| G8 | PASS | No AWS SDK; no external service in compose. |
| G13 | PASS | Local demo only; no deployment step or claim. |
| G1-G6, G10-G12, G14 | N/A | No product behaviour in this issue. |

### Design compliance

N/A (infrastructure only). The app served through compose is the shell built in #3.

### Deviations and open questions

- The issue text and Docker plan say frontend `8080:80`; the unprivileged nginx image listens on 8080, so compose maps `8080:8080` (ADR-016). The host-facing URL is unchanged.
- `.env` is optional in compose (`required: false`) so a fresh clone validates and starts with development defaults; the README still tells the team to copy `.env.example` to `.env`.
- The backend healthcheck and frontend healthcheck are defined in the Dockerfiles, not repeated in compose, so there is one source of truth.
- No open question blocks this issue.

## Issue #7 - Makefile, real guardrail script and smoke script

- Issue: #7 `[P0][ci] Makefile, real guardrail script and smoke script`
- Branch: `feat/7-dev-tooling`
- Date: 2026-12-10

### Files created or changed

- `Makefile`: `up`, `down`, `logs`, `seed`, `reset` (development-only guard), `test`, `lint`, `guardrails`, `smoke`.
- `scripts/check_guardrails.sh`: real G7/G8/G9 checks (forbidden imports and pins, tracked `.env`, `AKIA` pattern).
- `scripts/smoke.sh`: `/` 200, `/api/health` 200 with `status:ok`, `/api/alerts/active` 401.
- `backend/app/routers/alerts.py` + `backend/tests/test_alerts_placeholder.py`: the temporary protected route that returns the documented 401 shape until P1/P2 replace it.
- `frontend/eslint.config.js`: flat config for the existing `npm run lint` script.
- `backend/Dockerfile`: named `runtime` stage, `dev` stage with test dependencies (ADR-018), `pyproject.toml` copied for pytest config; `entrypoint.sh` now runs `exec "$@"` when arguments are given.
- `docker-compose.yml`: `backend-dev` under the `tools` profile for `make test`.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `bash scripts/check_guardrails.sh` (clean tree) | `RESULT: PASSED` (7 checks) | 0 |
| Probe 1: `backend/app/__guardrail_probe.py` containing `import boto3` | `RESULT: FAILED`, G8 failure printed | 1 |
| Probe 2: tracked `probe_secret.txt` containing a synthetic key matching the AWS `AKIA` pattern | `RESULT: FAILED`, G9 failure printed | 1 |
| `bash scripts/smoke.sh` against the running stack | `/` 200, `/api/health` 200 `status:ok`, `/api/alerts/active` 401, `RESULT: PASSED` | 0 |
| `docker compose --profile tools run --rm backend-dev pytest -q` | `10 passed, 1 warning in 0.06s` | 0 |
| `python -m pytest -q` in `backend/` (venv) | `10 passed, 1 warning in 0.06s` | 0 |
| `npx eslint .` in `frontend/` | no output, exit 0 | 0 |
| `npm test -- --run` in `frontend/` | `Test Files 1 passed (1)` / `Tests 2 passed (2)` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G7 | PASS | Script fails on `twilio`, `sendgrid`, `firebase_admin`, `pywebpush`, `onesignal` imports and pins; clean tree passes. |
| G8 | PASS | Script fails on `boto3`/`botocore`/`aioboto3` imports, calls and pins; probe exported a real failure. |
| G9 | PASS | Script fails on a tracked `.env` and on the `AKIA[0-9A-Z]{16}` pattern; probe exported a real failure. |
| G3 | PASS | The placeholder `/alerts/active` refuses every unauthenticated request with the standard 401 body. |
| G10 | PASS | No new user-facing copy or claim. |
| G1, G2, G4-G6, G11-G14 | N/A | No product behaviour in this issue. |

### Design compliance

N/A (tooling only). `frontend/eslint.config.js` follows the Vite template conventions.

### Deviations and open questions

- `make` is not installed on this Windows host, so each Makefile target was verified through the exact command it wraps (compose build/run, pytest, eslint, guardrails, smoke). The Makefile itself is exercised in CI only indirectly; the team on Linux/macOS uses it directly.
- The backend entrypoint now forwards arguments (`exec "$@"`). Without it, `docker compose run backend pytest` started uvicorn and hung; this was observed and fixed in this issue.
- `pyproject.toml` had to be copied into the image; without it pytest did not apply `pythonpath = ["."]` and failed with `ModuleNotFoundError: No module named 'app'` inside the container.
- No open question blocks this issue.

## Issue #8 - README, ADR-001, AI assistance record and P0 report

- Issue: #8 `[P0][docs] README, ADR-001, AI assistance record and P0 report`
- Branch: `docs/8-p0-docs`
- Date: 2026-12-10

### Files created or changed

- `README.md`: what it is, honesty statement, Docker quick start, non-Docker steps, tests, reset, demo-account placeholder, documentation links, guardrail notes.
- `docs/architecture.md`: in-repo copy of the six layers, workflow, permissions, data model, API surface, security model and ports from `context/04_ARCHITECTURE.md`.
- `docs/adr/ADR-001-stack.md`: the frozen stack and packaging decision, cross-referencing ADR-008.
- `docs/AI_ASSISTANCE.md`: first G14 entry.
- `.github/workflows/ci.yml`: removed the temporary `if: hashFiles(...)` conditions; backend and frontend steps always run (ADR-012 closed).
- `docs/decisions.md`: ADR-012 marked removed in #8.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `bash scripts/check_guardrails.sh` | `RESULT: PASSED` (7 checks, including the new docs) | 0 |
| `python -m pytest -q` in `backend/` (venv) | `10 passed, 1 warning in 0.06s` | 0 |
| `npm test -- --run` in `frontend/` | `Test Files 1 passed (1)` / `Tests 2 passed (2)` | 0 |
| `npm run build` in `frontend/` | `✓ built in 1.87s` | 0 |
| `bash scripts/smoke.sh` against the running stack | `RESULT: PASSED` | 0 |
| CI on this PR | backend and frontend steps run without conditions | pending merge gate |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G8 | PASS | README and architecture state that the MVP does not call AWS. |
| G10 | PASS | README reviewed: no statistics, savings, carbon or competitor claims; only the DESIGN.md tagline. |
| G13 | PASS | AWS material is labelled PROPOSED and not deployed; no live SMS is claimed. |
| G14 | PASS | `docs/AI_ASSISTANCE.md` records the assistance and the human decisions. |
| G7 | PASS | README states alerts are in-app only and other channels are stubs. |
| G1-G6, G9, G11, G12 | N/A | No product behaviour in this issue; the guardrail script still passes G9. |

### Design compliance

- The README repeats the DESIGN.md tagline exactly and makes no visual claim beyond the
  existing design reference.

### Deviations and open questions

- `docs/aws/` does not exist yet; the README marks it as added in P6 so no path is
  claimed before it lands.
- Demo account names and zones are labelled "seeded in P1"; they are not invented here.
- This report is the P0 evidence required by the issue; it is appended to, not rewritten,
  as phases land.
- No open question blocks this issue. P0 has no open blocker at exit.
