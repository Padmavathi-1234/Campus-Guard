"""Baseline: no tables yet.

The first real schema lands in P1 with the identity tables. This revision exists so
`alembic upgrade head` works from an empty database and the container entrypoint can
always migrate before it serves.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-10
"""

from __future__ import annotations

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
