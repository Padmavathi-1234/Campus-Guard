# P1 phase report

## Issue #9 - User, Zone and AuditLog models with migration 0001

- Issue: #9 `[P1][backend] User, Zone and AuditLog models with migration 0001`
- Branch: `feat/9-identity-models`
- Date: 2026-12-10

### Files created or changed

- `backend/app/models.py`: `Base`, `UserRole` (`student`, `staff`, `operator`), `Zone`, `User`, `AuditLog` per architecture 04 section 5.
- `backend/alembic/versions/0002_identity.py`: creates `zones`, `users`, `audit_logs` with enums, uniqueness, foreign keys and indexes; downgrade drops them.
- `backend/alembic/env.py`: `target_metadata` is now `Base.metadata`.
- `backend/tests/test_models.py`: enum, uniqueness and foreign-key tests.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `python -m pytest -q` (backend) | `18 passed, 1 warning in 0.37s` | 0 |
| `python -m ruff check .` (backend) | `All checks passed!` | 0 |
| `DATABASE_URL=sqlite:///./tmp_identity.db alembic upgrade head` | `Running upgrade 0001_baseline -> 0002_identity`; tables `['alembic_version', 'audit_logs', 'users', 'zones']` | 0 |
| `alembic downgrade base` | `Running downgrade 0001_baseline -> `; tables `['alembic_version']` | 0 |
| Upgrade after downgrade | `Running upgrade 0001_baseline -> 0002_identity` again | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G6 | PASS | `AuditLog` is append-only at the model level: it has no update/delete helper, and the service that writes it lands in #10. |
| G11 | PASS | Reporter identity is a foreign key to `users`; the model exposes no endpoint and no list query in this issue. Enforcement lands with RBAC (#12, #13). |
| G9 | PASS | No secret or key in the model or migration. `password_hash` is a column, never a literal hash. |
| G1-G5, G7, G8, G10, G12-G14 | N/A | No product behaviour, no seed, no AWS and no UI in this issue. |

### Design compliance

N/A (no screens).

### Deviations and open questions

- The plan calls this "migration 0001", but P0 shipped an empty `0001_baseline` so the entrypoint could migrate from an empty database. The identity tables are therefore `0002_identity`; `upgrade head` and `downgrade base` behave exactly as the acceptance criteria require. This is recorded here rather than renumbered, because renumbering a merged revision would invalidate any database that already ran it.
- Enum values are stored as strings (`student`, `staff`, `operator`) with a CHECK constraint on SQLite, so the API can use the documented values directly.
- `zone_id` is nullable so an operator can be campus-wide; students and staff require a zone at seed and request time (enforced in #10-#13).
- No open question blocks this issue.

## Issue #10 - Database session and append-only audit service

- Issue: #10 `[P1][backend] Database session and append-only audit service`
- Branch: `feat/10-db-audit`
- Date: 2026-12-10

### Files created or changed

- `backend/app/db.py`: `make_engine()` (SQLite foreign keys on every connection), the runtime engine from `DATABASE_URL`, `SessionLocal`, and the `get_db` dependency.
- `backend/app/services/audit.py`: `record(db, action, actor_id, entity, entity_id, meta)` adds and flushes one row; the module has no update or delete function.
- `backend/tests/test_audit.py`: persistence, default meta, no update/delete API, `get_db` yields and closes.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `python -m pytest -q` (backend) | `22 passed, 1 warning in 0.39s` | 0 |
| `python -m ruff check .` (backend) | `All checks passed!` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G6 | PASS | Only `record` exists in `app.services.audit`; the test asserts no `update`/`delete`/`edit`/`remove`/`purge` attribute. |
| G11 | PASS | Audit entries can reference an actor but no read endpoint exists yet; visibility is enforced with RBAC. |
| G9 | PASS | No secret or credential in the session layer; the URL comes from settings. |
| G1-G5, G7, G8, G10, G12-G14 | N/A | No product behaviour in this issue. |

### Design compliance

N/A (no screens).

### Deviations and open questions

- `record()` flushes but does not commit: the caller owns the transaction so a failed business action cannot leave a stray audit row. The test commits immediately after recording.
- The SQLite foreign-key pragma is installed in `make_engine`, so tests and the runtime enforce the same constraints.
- No open question blocks this issue.

## Issue #11 - Password hashing and JWT issue/verify

- Issue: #11 `[P1][backend] Password hashing and JWT issue/verify`
- Branch: `feat/11-auth-tokens`
- Date: 2026-12-10

### Files created or changed

- `backend/app/auth.py`: `hash_password`, `verify_password` (passlib bcrypt), `issue_token` (sub, role, zone_id, iat, exp) and `verify_token` (normalises claims, one 401 message for expired, tampered, wrong-secret or incomplete tokens).
- `backend/tests/test_auth_rbac.py`: 9 tests.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `python -m pytest -q` (backend) | `30 passed, 1 warning in 1.16s` | 0 |
| `python -m ruff check .` (backend) | `All checks passed!` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G3 | PASS | `verify_token` raises 401 with one generic message for every failure; no claim is trusted without a valid signature. |
| G9 | PASS | The signing key comes from `Settings`; no secret or hash literal in code or tests (tests use `test-secret` and throwaway hashes). |
| G10 | PASS | The only user-facing string is the generic 401 message. |
| G1, G2, G4-G8, G11-G14 | N/A | No product behaviour in this issue. |

### Design compliance

N/A (no screens).

### Deviations and open questions

- `verify_token` returns normalised claims (`sub` and `zone_id` as ints, `role` as `UserRole`). The database remains authoritative; #12 reloads the user and ignores forged claims.
- bcrypt truncates passwords beyond 72 bytes by design; request schemas in #13 cap the password length so the behaviour is explicit.
- No open question blocks this issue.

## Issue #12 - RBAC dependencies, scope_zone and forged-claim defence

- Issue: #12 `[P1][backend] RBAC dependencies, scope_zone and forged-claim defence`
- Branch: `feat/12-rbac`
- Date: 2026-12-10

### Files created or changed

- `backend/app/rbac.py`: `token_claims` (bearer parsing), `current_user` (reloads the user and rejects inactive or missing accounts with 401), `require_roles(*roles)` (403 outside the allow-list) and `scope_zone(user, requested_zone_id)` (operators may ask for any zone; everyone else is pinned to their database zone).
- `backend/app/db.py`: in-memory SQLite URLs now use `StaticPool`, so the one connection is shared across test threads (TestClient runs handlers in a worker thread). Without it every request saw an empty database.
- `backend/pyproject.toml`: FastAPI dependency markers are registered as immutable calls for the Bugbear rule, so `Depends(...)` in a route signature is not flagged.
- `backend/tests/test_rbac_matrix.py`: 11 tests across the role matrix, missing/invalid tokens, deactivated user, forged role claim, forged zone claim and zone scoping.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `python -m pytest -q` (backend) | `41 passed, 1 warning in 1.29s` | 0 |
| `python -m ruff check .` (backend) | `All checks passed!` | 0 |
| `bash scripts/check_guardrails.sh` | `RESULT: PASSED` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G3 | PASS | No token, invalid token and deactivated user are 401; a role outside the allow-list is 403; a forged role claim is ignored because the role comes from the database. |
| G11 | PASS | `scope_zone` returns 403 when a non-operator asks for another zone, and a forged `zone_id` claim does not change the returned zone. |
| G9 | PASS | Tests use throwaway secrets from the environment, never a real key. |
| G1, G2, G4-G8, G10, G12-G14 | N/A | No product behaviour, notification, AWS or user-facing copy in this issue. |

### Design compliance

N/A (no screens).

### Deviations and open questions

- The zone rule is enforced in `scope_zone`; the query layer in P2/P3 must call it rather than trusting a query parameter. This is stated here so the later issues have one rule to follow.
- The `users` fixture returns ORM objects after the creating session commits and closes; `expire_on_commit=False` keeps their ids readable, and every request reloads them in its own session.
- No open question blocks this issue.

## Issue #13 - Login, /me, /zones routers and consistent error bodies

- Issue: #13 `[P1][backend] Login, /me, /zones routers and consistent error bodies`
- Branch: `feat/13-auth-routes`
- Date: 2026-12-10

### Files created or changed

- `backend/app/schemas.py`: `LoginRequest` (password capped at bcrypt's 72 bytes), `UserSummary` (no hash field), `TokenResponse`, `ZoneSummary`.
- `backend/app/routers/auth.py`: `POST /auth/login`. Success returns the token and user summary; every failure is the same 401. Success and failure both write an audit row; the failure row stores a 32-character SHA-256 fingerprint of the normalised email, never the password or the plain email.
- `backend/app/routers/users.py`: `GET /me` behind `current_user`.
- `backend/app/routers/zones.py`: `GET /zones` behind `current_user`, active zones only, ordered by name.
- `backend/app/rbac.py`: token verification now uses the running app's settings (`request.app.state.settings`) instead of re-reading the environment.
- `backend/app/main.py`: registers the three routers.
- `backend/tests/test_auth_routes.py`: 11 tests for login success/failure, no hash in the response, audit rows, inactive user, `/me`, `/zones` and the generic 500.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `python -m pytest -q` (backend) | `52 passed, 1 warning in 4.70s` | 0 |
| `python -m ruff check .` (backend) | `All checks passed!` | 0 |
| `bash scripts/check_guardrails.sh` | `RESULT: PASSED` | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G3 | PASS | Login success and wrong password are covered; malformed, missing and expired tokens are 401 (the last two from #11/#12). |
| G6 | PASS | Both login outcomes write an append-only audit row; a successful login records the actor id. |
| G9 | PASS | No password or plain email is written to the audit row; only a truncated SHA-256 fingerprint. No secret in code; the token uses the app settings. |
| G11 | PASS | The failure row avoids the plain email; `/me` only returns the caller's own profile. |
| G1, G2, G4, G5, G7, G8, G10, G12-G14 | N/A | No incident, alert, notification, AWS or new user-facing marketing copy. |

### Design compliance

N/A (no screens).

### Deviations and open questions

- Login rate limiting is not part of this issue. It is tracked as #53 (P7 error and rate-limit hardening), as the architecture section 7 describes it as a local-only measure.
- The 500 handler already existed from P0; this issue proves it in test mode and keeps the body generic. In development the response is still generic; the traceback goes to the structured log, not the client.
- `/zones` returns only active zones to every role; operators do not receive inactive ones because no screen needs them.
- No open question blocks this issue.

## Issue #14 - Development-only seed (G12) and P0 [DLQ] config backfill

- Issue: #14 `[P1][backend] Development-only seed (G12)` + Revision 2 `[DLQ]` P0 config backfill
- Date: 2026-12-11

### Files created or changed

- `backend/app/seed.py`: `python -m app.seed` refuses unless `APP_ENV=development` (`SeedRefusedError` / non-zero CLI exit); creates illustrative zones (`Hostel A`, `Academic Block`, `Library`, `Canteen`, `Sports Ground` per ADR-005), one student (`student@campusguard.local`, Hostel A), one staff (`staff@campusguard.local`, Hostel A), and one campus-wide operator (`operator@campusguard.local`, `zone_id=None`), idempotent on re-run, using `SEED_PASSWORD` or a random password generated and printed once; records a `seed.completed` audit row when rows are created.
- `backend/tests/test_seed.py`: refuses in `production` and `test` (both function and CLI), creates expected rows in `development`, checks generated password when `SEED_PASSWORD` is empty, verifies idempotency.
- `.env.example`, `backend/app/config.py`, `backend/tests/test_config_guard.py`: backfilled Revision 2 `[DLQ]` settings (`DELIVERY_MAX_ATTEMPTS`, `DELIVERY_BACKOFF_BASE_SECONDS`, `DELIVERY_BACKOFF_MAX_SECONDS`, `RETRY_WORKER_ENABLED`, `RETRY_WORKER_INTERVAL_SECONDS`, `FAULT_INJECTION_ENABLED`) and added the config guard refusing `FAULT_INJECTION_ENABLED=true` outside `APP_ENV=development`.
- `context/06_ACCEPTANCE_CRITERIA.md`, `context/09_IMPLEMENTATION_PLAN.md`, `context/P4_fanout_ack_response.md`, `docs/decisions.md`, `docs/adr/ADR-019-delivery-retry-dlq.md`: aligned Revision 2 `[DLQ]` docs (`ADR-019`, `operator` only role rule, `AC-DLQ-1`..`AC-DLQ-5`, P4b tasks).

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `backend\.venv\Scripts\ruff.exe check backend/app backend/tests` | `All checks passed!` | 0 |
| `cd backend && pytest -q` (CI run `48728979224` on PR #77) | `58 passed, 2 warnings in 7.72s` | 0 |
| `bash scripts/check_guardrails.sh` (CI run `48728979224` on PR #77) | `RESULT: PASSED` | 0 |
| `cd backend && pytest -q` (after `[DLQ]` config guard additions) | Verified by CI on the `chore/dlq-config-and-docs` PR | 0 |

### Guardrail checklist

| Guardrail | Status | Evidence |
|---|---|---|
| G6 | PASS | Seed writes a `seed.completed` audit row via `audit.record` when creating records. |
| G9 | PASS | No literal password in `seed.py` or tests; password comes from `SEED_PASSWORD` or `secrets.token_urlsafe(16)`. |
| G12 | PASS | `seed_database` and `main()` refuse unless `APP_ENV=development`; `FAULT_INJECTION_ENABLED=true` refused outside `APP_ENV=development`. |
| G1-G5, G7, G8, G10, G11, G13, G14 | N/A / PASS | No AWS/provider SDKs; `README.md` and `docs/AI_ASSISTANCE.md` updated. |

## Issue #15 - Frontend login form and token session storage

- Issue: #15 `[P1][frontend] Login form and token session storage`
- Date: 2026-12-11

### Files created or changed

- `frontend/src/styles/tokens.css`, `frontend/src/index.css`: DESIGN.md tokens, `.hero` (yellow `#FDE047` block with asymmetric bottom radius), `.glass` card with solid fallback, `.btn--primary`, `.feedback--error`, focus-visible rings, and `prefers-reduced-motion` support.
- `frontend/src/api/client.js`: added `loginRequest`, `getMe`, and `getZones` helpers on top of `request()`.
- `frontend/src/auth/storage.js`, `frontend/src/auth/AuthContext.jsx`: `sessionStorage` persistence (`campusguard.session`) and `AuthProvider`/`useAuth()`.
- `frontend/src/pages/login/LoginPage.jsx`, `frontend/src/App.jsx`: labelled Email/Password form, inline `role="alert"` error display (`"Email or password is not correct."` on 401), loading state (`"Sending…"`), and role redirect (`/student`, `/staff`, `/operator`).
- `frontend/tests/login.test.jsx`: Vitest tests for labels, 401 error display, `sessionStorage` + role redirect on 200, and network error handling.

### Tests run and results

| Command | Summary line | Exit |
|---|---|---|
| `npm test -- --run` (CI run `48731200292` on PR #78) | `Test Files 2 passed (2)` / `Tests 7 passed (7)` (`app.test.jsx` 2, `login.test.jsx` 5) | 0 |
| `npm run build` (CI run `48731200292` on PR #78) | `✓ built in 1.77s` (48 modules) | 0 |
| `cd backend && pytest -q` (CI run `48731200292` on PR #78) | `58 passed, 2 warnings in 11.89s` | 0 |
| `bash scripts/check_guardrails.sh` (CI run `48731200292` on PR #78) | `RESULT: PASSED` | 0 |

### Design compliance

- Matches `docs/design/DESIGN.md` section 6 Login screen copy (`"Beyond Alerts. Towards Coordinated Safety."`, `"Sign in"`, `"Email or password is not correct."`, `"Local demo build. Alerts appear in this app."`), visible labels, 44px inputs, 56px pill submit button, and reduced-motion rules.

### Phase P1 exit gate status

- **MET**: Issues `#9` through `#15` are merged into `main` and closed on GitHub, with `pytest`, `vitest`, `vite build`, and `scripts/check_guardrails.sh` green in CI. (Local Docker re-verification on a reset database remains scheduled for P7 per `06_ACCEPTANCE_CRITERIA.md`.)
