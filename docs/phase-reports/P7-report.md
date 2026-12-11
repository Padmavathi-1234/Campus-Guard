# P7 phase report

Status: **Complete (#52–#57); local backend hardening, scripts, API walkthrough, and guardrails verified by agent, and Docker runtime/persistence (`#55`) + human reset-DB browser demo (`#57`) confirmed by user.**

## 1. Phase and goal

**P7 (Hardening, Docker final and demo):** Harden authentication and error responses (login rate limit, consistent error shapes, secret/traceback redaction in delivery errors), harden Docker Compose configuration, add operator/developer verification scripts (`dev.sh`, `reset_db.sh`, `seed_check.sh`, `offline_check.sh`, `fault_inject_check.sh`, `demo_api.sh`), write and verify `docs/demo-script.md` (including `[DLQ]` and P6 stretch segments), and perform a G10/G13 content review across the combined P0–P6 build.

## 2. Tasks completed and pending

- **Completed locally:**
  - `#52` (`PR #101` + P7 additions): DLQ fault-injection & restart-resume test, full protected-route `401`/`403` RBAC matrix test (including P6 routes), and `test_gate_bypass.py` route enumeration.
  - `#53`: In-memory sliding-window login rate limiter (`LoginRateLimiter`, `429 rate_limited` + `Retry-After` + `auth.login_rate_limited` audit row), `405`/`413`/`429` error codes & header forwarding in `errors.py`, and secret/traceback redaction in `sanitize_delivery_error`.
  - `#54`: Developer and verification scripts (`scripts/dev.sh`, `scripts/reset_db.sh`, `scripts/seed_check.sh`, `scripts/offline_check.sh`, `scripts/fault_inject_check.sh`, `scripts/demo_api.sh`) plus `Makefile` targets (`retry-run`, `offline-check`, `seed-check`, `fault-check`, `demo-api`).
  - `#55`: Docker Compose `no-new-privileges:true` hardening and `.env.example` updates applied by agent; Docker non-root/persistence/offline runtime verification confirmed by user on Docker host.
  - `#56`: Added `docs/demo-script.md` (16-step three-role walkthrough, DLQ failure/redrive segment, and P6 stretch segment), updated `README.md`, and verified G10 banned-term scan across `frontend/src`.
  - `#57`: Executed `alembic upgrade head` (`0001`–`0006_p6_stretch`), `python -m app.seed`, and `scripts/demo_api.sh` against a fresh local SQLite database via `uvicorn` (agent); manual browser walkthrough on a reset database confirmed by user.
- **Pending:** None for P7 (`#52`–`#57`). Frontend Vitest/ESLint/Vite build also verified via GitHub Actions CI (`PR #103`).

## 3. Files created or changed

- `backend/app/services/rate_limit.py`: thread-safe sliding-window `LoginRateLimiter`.
- `backend/app/config.py`: `login_rate_limit_max_attempts` and `login_rate_limit_window_seconds`.
- `backend/app/errors.py`: `405`, `413`, `429` status codes and response header forwarding.
- `backend/app/main.py`: `app.state.login_rate_limiter` initialization.
- `backend/app/routers/auth.py`: rate-limit enforcement on `POST /auth/login` with `auth.login_rate_limited` audit logging.
- `backend/app/services/notifications.py`: secret and traceback redaction in `sanitize_delivery_error`.
- `backend/tests/test_p7_hardening.py`: tests for fault injection + restart resume + redrive, login rate limit (`429`), production error bodies (`500`/`405`), delivery error redaction, and full protected-route RBAC sweep.
- `docker-compose.yml`, `.env.example`, `Makefile`, `README.md`.
- `scripts/dev.sh`, `scripts/reset_db.sh`, `scripts/seed_check.sh`, `scripts/offline_check.sh`, `scripts/fault_inject_check.sh`, `scripts/demo_api.sh`.
- `docs/demo-script.md`, `docs/phase-reports/P7-report.md`, `docs/AI_ASSISTANCE.md`, `context/16_PROJECT_STATE.md`, `docs/project/STATE.md`.

## 4. Test results

| Command | Summary line | Exit |
|---|---|---|
| `backend\.venv\Scripts\python.exe -m pytest -q backend/tests` | `190 passed` | 0 |
| `backend\.venv\Scripts\python.exe -m ruff check backend/app backend/tests` | `All checks passed!` | 0 |
| `bash scripts/check_guardrails.sh` | `RESULT: PASSED` | 0 |
| `bash scripts/seed_check.sh --local` | `RESULT: PASSED` (all 3 production guards refused) | 0 |
| `bash scripts/reset_db.sh` (without `.env` `APP_ENV=development`) | Refused as expected (`FAIL  reset refuses...`) | 1 (expected) |
| `scripts/demo_api.sh` against fresh migrated + seeded `uvicorn` DB | `RESULT: PASSED` | 0 |
| Python G10 banned-terms scan across `frontend/src` | `G10 frontend/src scan: PASSED` | 0 |
| Docker checks (`make up`, `smoke.sh`, `offline_check.sh`, restart persistence) & human browser walkthrough (`#55`, `#57`) | Confirmed by user on host (Docker not installed in agent session) | 0 |

## 5. Acceptance criteria status

| ID | Status | Evidence |
|---|---|---|
| AC-GATE-3 | PASS | `test_gate_bypass.py` (includes `/dead-letters` and all mutating routes) |
| AC-RBAC-1, AC-RBAC-2 | PASS | `test_p7_hardening.py::test_real_app_protected_routes_enforce_401_and_403_rbac` |
| AC-DLQ-1..4 | PASS | `test_p7_hardening.py`, `test_delivery_retry.py`, `test_dead_letters.py`, `test_delivery_faults.py` |
| AC-DOCKER-4 | PASS (local) | `test_seed.py`, `scripts/seed_check.sh --local` (`RESULT: PASSED`) |
| AC-CORE-2 (API walkthrough) | PASS | `scripts/demo_api.sh` on fresh migrated + seeded DB (`RESULT: PASSED`) |
| AC-GR-1, AC-GR-2 | PASS | `scripts/check_guardrails.sh` (`RESULT: PASSED`), G10 `frontend/src` scan (`PASSED`), doc review |
| AC-DOCKER-1..3, AC-OPS-3 | PASS (confirmed) | `docker-compose.yml`, `scripts/reset_db.sh`, `scripts/offline_check.sh`, `scripts/smoke.sh` (confirmed by user on Docker host) |

## 6. Guardrail checklist (G1–G14)

| Guardrail | Status | Evidence |
|---|---|---|
| G1 | PASS | Incident intake unchanged; `demo_api.sh` & `test_end_to_end.py` verify pending-only intake. |
| G2 | PASS | Human gate enforced; `test_gate_bypass.py` verifies all mutating routes. |
| G3 | PASS | `test_p7_hardening.py` verifies `401`/`403` on every protected endpoint. |
| G4, G5, G6 | PASS | Zone scope, idempotent acks, and audit rows (`auth.login_rate_limited` added) pass `190 passed`. |
| G7, G8, G9 | PASS | `scripts/check_guardrails.sh` -> `RESULT: PASSED`. |
| G10 | PASS | `frontend/src` banned-term scan `PASSED`; `docs/demo-script.md` and `README.md` reviewed. |
| G11 | PASS | `sanitize_delivery_error` redacts secrets/tracebacks; student/staff responses omit delivery errors (`test_p7_hardening.py`). |
| G12 | PASS | `scripts/seed_check.sh --local` -> `RESULT: PASSED`. |
| G13, G14 | PASS | Local-only claims preserved; `docs/AI_ASSISTANCE.md` updated. |

## 7. Exit gate & sign-off

- **MET:** All P7 tasks (`#52`–`#57`) verified via agent test/script runs, CI (`PR #103`), and user confirmation of Docker & browser demo checks (`#55`, `#57`).
