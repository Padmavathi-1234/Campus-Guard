"""Incidents table for P2 intake and verification queue.

Revision ID: 0003_incidents
Revises: 0002_identity
Create Date: 2026-12-11

The plan's "migration 0002" numbering predates P0's 0001_baseline; this revision
follows 0002_identity so `upgrade head` and `downgrade base` stay linear.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_incidents"
down_revision: str | None = "0002_identity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INCIDENT_TYPE = sa.Enum(
    "fire",
    "medical",
    "security",
    "flood",
    "power",
    "other",
    name="incident_type",
    native_enum=False,
    length=20,
)

SEVERITY = sa.Enum(
    "low",
    "medium",
    "high",
    "critical",
    name="severity",
    native_enum=False,
    length=20,
)

INCIDENT_STATUS = sa.Enum(
    "pending",
    "approved",
    "rejected",
    "duplicate",
    name="incident_status",
    native_enum=False,
    length=20,
)


def upgrade() -> None:
    op.create_table(
        "incidents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "reporter_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_incidents_reporter"),
            nullable=False,
        ),
        sa.Column("type", INCIDENT_TYPE, nullable=False),
        sa.Column(
            "zone_id",
            sa.Integer(),
            sa.ForeignKey("zones.id", ondelete="RESTRICT", name="fk_incidents_zone"),
            nullable=False,
        ),
        sa.Column("location_detail", sa.String(length=200), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("suggested_severity", SEVERITY, nullable=False),
        sa.Column(
            "status",
            INCIDENT_STATUS,
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column(
            "duplicate_of_id",
            sa.Integer(),
            sa.ForeignKey("incidents.id", ondelete="SET NULL", name="fk_incidents_duplicate_of"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_incidents_reporter_id", "incidents", ["reporter_id"])
    op.create_index("ix_incidents_zone_id", "incidents", ["zone_id"])
    op.create_index("ix_incidents_status", "incidents", ["status"])
    op.create_index("ix_incidents_duplicate_of_id", "incidents", ["duplicate_of_id"])


def downgrade() -> None:
    op.drop_index("ix_incidents_duplicate_of_id", table_name="incidents")
    op.drop_index("ix_incidents_status", table_name="incidents")
    op.drop_index("ix_incidents_zone_id", table_name="incidents")
    op.drop_index("ix_incidents_reporter_id", table_name="incidents")
    op.drop_table("incidents")
