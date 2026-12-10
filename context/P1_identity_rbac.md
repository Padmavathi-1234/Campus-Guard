# P1: Identity and RBAC

Goal: users, zones, login, JWT with role and zone claims, server-side role and zone checks, audit log, dev-only seed.
Read 04 (sections 4, 5, 7), 06 (AC-RBAC-1 to 5, AC-DOCKER-4), 07 (G2, G3, G6, G9, G11, G12), 13 (ADR-010).
Exit gate: all P1 tests green; a student token and an operator token behave differently on a protected test route; seed refuses in production.

## Tasks

- [ ] P1-T01 Models: User (id, name, email unique, role enum student|staff|operator, zone_id FK, password_hash, is_active), Zone (id, name unique, is_active), AuditLog (id, actor_id nullable, action, entity, entity_id, meta_json, created_at). SQLAlchemy 2.x.
- [ ] P1-T02 Alembic migration 0001 for these tables. Verify `alembic upgrade head` on empty DB and `alembic downgrade base`.
- [ ] P1-T03 db.py: engine and session from DATABASE_URL; dependency get_db.
- [ ] P1-T04 services/audit.py: record(action, actor_id, entity, entity_id, meta). Append-only; no update or delete functions exist.
  - Test: test_audit.py (record persists; module exposes no update/delete).
- [ ] P1-T05 auth.py: hash_password, verify_password (passlib bcrypt); issue_token(user) with sub, role, zone_id, exp; verify_token returns claims or raises 401.
  - Test: test_auth_rbac.py (expired token 401; tampered token 401).
- [ ] P1-T06 rbac.py: current_user dependency loads the user from the DB on each request and rejects inactive users (401); require_roles(*roles) factory (403 otherwise); scope_zone(user, requested_zone_id) (403 if a non-operator asks for another zone).
  - Tests: test_rbac_matrix.py (parametrised over roles on a protected test route); forged zone claim ignored (DB zone used); deactivated user 401.
- [ ] P1-T07 routers/auth.py: POST /auth/login (email, password). Success returns token and user summary; failure returns 401 with a generic message; both paths write an audit row (failure without password; email omitted or hashed). Response never includes password_hash.
  - Test: login success, wrong password 401, response excludes hash, audit rows written.
- [ ] P1-T08 routers/users.py: GET /me. routers/zones.py: GET /zones (any authenticated user).
  - Test: unauthenticated 401; authenticated 200.
- [ ] P1-T09 seed.py (python -m app.seed): refuses unless APP_ENV=development (G12). Creates zones (Hostel A, Academic Block, Library, Canteen, Sports Ground, commented as illustrative), one student (Hostel A), one staff (Hostel A), one operator (zone null or Academic Block). Passwords from SEED_PASSWORD or a generated value printed once. No literal password in code.
  - Test: test_seed.py (refuses in production and test; creates expected rows in development; idempotent on second run).
- [ ] P1-T10 main.py registers routers; error handlers return consistent JSON bodies without stack traces outside development.
  - Test: an unhandled error in test mode returns a generic 500 body without traceback text.
- [ ] P1-T11 Frontend: api/client.js login call; auth/AuthContext with token in sessionStorage; LoginPage with labels and error display.
  - Test: Vitest login form shows error on 401.
- [ ] P1-T12 Phase report P1 and AC-RBAC status in 16_PROJECT_STATE.md.

## Phase tests to pass
- test_auth_rbac.py, test_rbac_matrix.py (initial routes), test_audit.py, test_seed.py, test_config_guard.py (production seed guard), frontend login test.
