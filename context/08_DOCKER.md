# 08. Docker plan

Goal: one command runs the whole MVP on any machine with Docker, offline after the first build, with no AWS account. Docker is packaging for the MVP; it is not AWS deployment.

## 1. Services

| Service | Image base | Role | Exposed |
|---|---|---|---|
| backend | python:3.12-slim | FastAPI app with Uvicorn; SQLite on a named volume | Internal only (port 8000 on the compose network) |
| frontend | node:20-alpine (build stage) then nginx:1.27-alpine (runtime) | Serves the built React app; proxies /api/ to backend | Host port 8080 to container port 80 |

Named volume: `campusguard-data` mounted at `/data` in the backend container. `DATABASE_URL=sqlite:////data/campusguard.db`.

## 2. Files the agent creates

```
campusguard/
  docker-compose.yml
  .dockerignore                    (root and per service as needed)
  .env.example                     (documented variables, no real secrets)
  backend/Dockerfile
  backend/.dockerignore
  frontend/Dockerfile
  frontend/nginx.conf
  frontend/.dockerignore
  Makefile
  scripts/smoke.sh                 (curl checks against the running stack)
  scripts/offline_check.sh         (see section 6)
```

## 3. backend/Dockerfile (requirements)

- Base `python:3.12-slim`. Environment: `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`.
- Install from `requirements.txt` with pinned versions and `--no-cache-dir`.
- Copy `app/`, `alembic/`, `tests/`, `alembic.ini`.
- Create a non-root user (uid 10001) and a `/data` directory owned by that user.
- `USER 10001`.
- `EXPOSE 8000`.
- `HEALTHCHECK` runs a Python one-liner that GETs http://localhost:8000/health and exits non-zero on failure (no curl dependency).
- Start command: run migrations (`alembic upgrade head`) then `uvicorn app.main:app --host 0.0.0.0 --port 8000`. Use a small entrypoint script `entrypoint.sh` so the sequence is explicit.

## 4. frontend/Dockerfile (requirements)

- Stage 1 `node:20-alpine` as `build`: `npm ci`, then `npm run build` with `VITE_API_BASE_URL=/api`.
- Stage 2 `nginx:1.27-alpine`: copy `dist/` to `/usr/share/nginx/html`, copy `nginx.conf`.
- Run as the nginx user; expose 80.
- Healthcheck with `wget -qO- http://localhost/` (nginx alpine includes wget).

## 5. frontend/nginx.conf (requirements)

- `location /` serves the single-page app with `try_files $uri /index.html`.
- `location /api/` proxies to `http://backend:8000/` (strip the /api prefix), with `proxy_set_header Host $host` and `X-Forwarded-For`.
- Set `client_max_body_size 1m`, sensible timeouts, and security headers: `X-Content-Type-Options nosniff`, `Referrer-Policy no-referrer`, `X-Frame-Options DENY`.

## 6. docker-compose.yml (requirements)

- Version key omitted (Compose v2 format).
- `backend`: build from ./backend; `env_file: .env`; environment `DATABASE_URL`; volume `campusguard-data:/data`; healthcheck; `restart: unless-stopped`; no published ports.
- `frontend`: build from ./frontend; `depends_on: backend: condition: service_healthy`; `ports: ["8080:80"]`; healthcheck; `restart: unless-stopped`.
- Top-level `volumes: campusguard-data:`.
- `networks`: one default network. No service is attached to any other external network.
- Development seed is an explicit command, not automatic: `docker compose run --rm backend python -m app.seed`.

## 7. .env.example (variables the agent documents)

```
APP_ENV=development            # development | test | production
JWT_SECRET=change-me-locally   # required in production; generate a long random value
JWT_EXPIRY_MINUTES=60
DATABASE_URL=sqlite:////data/campusguard.db
SEED_PASSWORD=                 # if empty, a random password is generated and printed once (development only)
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:8080
```

The real `.env` is never committed (G9). The `.env.example` values are placeholders, and the README says so.

## 8. Makefile targets (requirements)

| Target | Command |
|---|---|
| up | `docker compose up --build -d` |
| down | `docker compose down` |
| logs | `docker compose logs -f` |
| seed | `docker compose run --rm backend python -m app.seed` (development only) |
| reset | `docker compose down -v` then `up`, then seed; refuses unless APP_ENV=development in .env |
| test | `docker compose run --rm backend pytest -q` and the frontend test run in its build image |
| lint | ruff for backend; eslint for frontend |
| guardrails | `bash scripts/check_guardrails.sh` |
| smoke | `bash scripts/smoke.sh` against http://localhost:8080 |

## 9. Verification steps (the agent runs these and records output)

1. `docker compose config` validates the compose file.
2. `docker compose up --build -d`, then `docker compose ps` shows both services healthy.
3. `bash scripts/smoke.sh`: /api/health returns ok; the index page returns 200; unauthenticated /api/alerts/active returns 401.
4. `docker compose run --rm backend pytest -q` passes.
5. `docker inspect` shows the backend and frontend run as non-root users.
6. Restart test: `docker compose restart` keeps the data (create a report, restart, report still present).
7. Production mode check: set APP_ENV=production in a test run; seed command refuses; start refuses without JWT_SECRET.

## 10. Offline check (AC-DOCKER-3)

After the images are built, run the backend and frontend containers with no outbound network (for example `docker network` with `internal: true` in a test-only override file, or a host firewall rule in the demo environment) and confirm the demo flow still works. scripts/offline_check.sh documents the exact commands. The agent records the method it used; if it cannot run this check on the machine, it says so in the phase report instead of claiming it passed.

## 11. If Docker is not available to the agent

The agent must not claim Docker tests passed. It runs the equivalent steps directly (uvicorn, npm run build, nginx config check if available), records that Docker was unavailable, and lists the Docker verification commands as PENDING in the project state. The team runs them on a Docker host before submission.

## 12. Security notes for the containers

- No secrets baked into images; secrets come from env at runtime.
- `.dockerignore` excludes `.git`, `.env`, `*.db`, `node_modules`, `__pycache__`, test caches.
- Non-root users; read-only root filesystem is a stretch goal (add only if tests stay green).
- No privileged mode, no host mounts beyond the named volume.
