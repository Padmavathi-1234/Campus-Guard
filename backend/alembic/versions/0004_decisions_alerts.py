"""Decisions and alerts tables for P3 human gate and alert creation.

Revision ID: 0004_decisions_alerts
Revises: 0003_incidents
Create Date: 2026-12-11

The plan's "migration 0003" numbering predates P0's 0001_baseline; this revision
follows 0003_incidents so `upgrade head` and `downgrade base` stay linear.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_decisions_alerts"
down_revision: str | None = "0003_incidents"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DECISION_OUTCOME = sa.Enum(
    "approved",
    "rejected",
    name="decision_outcome",
    native_enum=False,
    length=20,
)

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

ALERT_STATUS = sa.Enum(
    "active",
    "resolved",
    name="alert_status",
    native_enum=False,
    length=20,
)


def upgrade() -> None:
    op.create_table(
        "decisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "incident_id",
            sa.Integer(),
            sa.ForeignKey("incidents.id", ondelete="RESTRICT", name="fk_decisions_incident"),
            nullable=False,
        ),
        sa.Column(
            "operator_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_decisions_operator"),
            nullable=False,
        ),
        sa.Column("decision", DECISION_OUTCOME, nullable=False),
        sa.Column("note", sa.String(length=500), nullable=False, server_default=sa.text("''")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("incident_id", name="uq_decisions_incident_id"),
    )
    op.create_index("ix_decisions_operator_id", "decisions", ["operator_id"])

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "incident_id",
            sa.Integer(),
            sa.ForeignKey("incidents.id", ondelete="RESTRICT", name="fk_alerts_incident"),
            nullable=False,
        ),
        sa.Column("type", INCIDENT_TYPE, nullable=False),
        sa.Column("severity", SEVERITY, nullable=False),
        sa.Column("instructions", sa.String(length=1000), nullable=False),
        sa.Column(
            "zone_id",
            sa.Integer(),
            sa.ForeignKey("zones.id", ondelete="RESTRICT", name="fk_alerts_zone"),
            nullable=True,
        ),
        sa.Column(
            "status",
            ALERT_STATUS,
            nullable=False,
            server_default=sa.text("'active'"),
        ),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_alerts_created_by"),
            nullable=False,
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
        sa.UniqueConstraint("incident_id", name="uq_alerts_incident_id"),
    )
    op.create_index("ix_alerts_zone_id", "alerts", ["zone_id"])
    op.create_index("ix_alerts_status", "alerts", ["status"])
    op.create_index("ix_alerts_created_by", "alerts", ["created_by"])


def downgrade() -> None:
    op.drop_index("ix_alerts_created_by", table_name="alerts")
    op.drop_index("ix_alerts_status", table_name="alerts")
    op.drop_index("ix_alerts_zone_id", table_name="alerts")
    op.drop_table("alerts")
    op.drop_index("ix_decisions_operator_id", table_name="decisions")
    op.drop_table("decisions")
