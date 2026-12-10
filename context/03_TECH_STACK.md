# 03. Tech stack

Versions are the target. At phase P0 the agent verifies the latest stable patch release of each and pins exact versions in lockfiles. Changing any item requires a decision in `13_DECISIONS.md` (ADR-001 is the stack decision).

## 1. Summary

| Layer | Technology | Purpose | Why this choice |
|---|---|---|---|
| Frontend | React.js (18 or the current stable 19) with Vite | Student, staff and operator screens | Matches the deck; fast dev server and build |
| Styling | Tailwind CSS (v3 or v4, pinned) | Interface styling | Matches the deck; consistent utility classes |
| Frontend tests | Vitest and React Testing Library | Component and guard tests | Fast, standard with Vite |
| Backend | Python 3.12 with FastAPI | REST API and business rules | Matches the deck; typed, fast to build, auto docs |
| ASGI server | Uvicorn | Runs FastAPI | Standard pairing |
| Data access | SQLAlchemy 2.x | ORM and queries | Mature; maps to DynamoDB design later |
| Migrations | Alembic | Schema versioning | Standard with SQLAlchemy |
| Validation | Pydantic v2 and pydantic-settings | Request schemas and config | Built into FastAPI |
| Password hashing | passlib with bcrypt | Stores password hashes | Standard, safe default |
| Tokens | PyJWT (HS256) | Access tokens with role and zone claims | Simple, local, replaced by Cognito in the proposed AWS design |
| Backend tests | pytest and httpx (TestClient) | Unit and API tests | Standard |
| Database (MVP) | SQLite | Local persistence | Matches the deck; zero setup |
| Containers | Docker, Docker Compose v2 | One-command local run | Reproducible; no cloud needed |
| Web server in container | nginx (alpine) | Serves built frontend, proxies /api to backend | Standard static hosting pattern |
| Lint and format (backend) | ruff | Lint and formatting | Fast single tool |
| Lint and format (frontend) | ESLint and Prettier | Lint and formatting | Standard |
| Secret scan | scripts/check_guardrails.sh (grep based) plus optional gitleaks | Guardrail G9 | No secrets committed |

## 2. Not in the stack (and why)

- **No AWS SDK in the runtime** (boto3, botocore). G8. AWS is documented only.
- **No SMS, email or push provider SDKs** (Twilio, SendGrid, Firebase, pywebpush). G7.
- **No external databases** (PostgreSQL, Redis, Kafka). SQLite is the MVP database; extra services add setup risk with no judging benefit.
- **No ORM beyond SQLAlchemy, no frontend state library beyond React built-ins** unless a decision is logged. Keep the stack small.
- **No external font, image or script CDNs in the frontend build.** The demo must run offline.

## 3. Runtime versions and ports (target)

| Item | Target |
|---|---|
| Python | 3.12 (slim image) |
| Node.js | 20 LTS (build stage only) |
| Backend port | 8000 (inside the container; not published to the host by default) |
| Frontend port | 80 inside the container, published on host port 8080 |
| Database file | `/data/campusguard.db` inside the backend container, on a named Docker volume |
| API base path | `/api` from the browser (nginx proxies to backend) |

## 4. Repository-level tooling

- `Makefile` targets: `up`, `down`, `test`, `lint`, `reset`, `seed`, `guardrails`, `logs`.
- `.env.example` documents every variable; the real `.env` is never committed.
- `.dockerignore` excludes `node_modules`, `__pycache__`, `.env`, `*.db`, `.git`.

## 5. Dependency rule

The agent may add a dependency only if all three hold: (a) it is needed by an acceptance criterion or a task, (b) it is in the stack or a logged decision approves it, (c) it does not call AWS or a messaging provider. Each addition is recorded in `13_DECISIONS.md` with the reason.
