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
