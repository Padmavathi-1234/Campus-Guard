"""P6 stretch tables: assistance_requests (#48) and safety_updates (#51).

Revision ID: 0006_p6_stretch
Revises: 0005_deliveries_acks_updates
Create Date: 2026-12-11
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_p6_stretch"
down_revision: str | None = "0005_deliveries_acks_updates"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ASSISTANCE_STATUS = sa.Enum(
    "open",
    "handled",
    name="assistance_request_status",
    native_enum=False,
    length=20,
)


def upgrade() -> None:
    op.create_table(
        "assistance_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "alert_id",
            sa.Integer(),
            sa.ForeignKey("alerts.id", ondelete="RESTRICT", name="fk_assistance_alert"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_assistance_user"),
            nullable=False,
        ),
        sa.Column("note", sa.String(length=300), nullable=False, server_default=sa.text("''")),
        sa.Column(
            "status",
            ASSISTANCE_STATUS,
            nullable=False,
            server_default=sa.text("'open'"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("handled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "handled_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL", name="fk_assistance_handler"),
            nullable=True,
        ),
    )
    op.create_index("ix_assistance_requests_alert_id", "assistance_requests", ["alert_id"])
    op.create_index("ix_assistance_requests_user_id", "assistance_requests", ["user_id"])
    op.create_index("ix_assistance_requests_status", "assistance_requests", ["status"])
    op.create_index(
        "uq_assistance_open_alert_user",
        "assistance_requests",
        ["alert_id", "user_id"],
        unique=True,
        sqlite_where=sa.text("status = 'open'"),
        postgresql_where=sa.text("status = 'open'"),
    )

    op.create_table(
        "safety_updates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("body", sa.String(length=1000), nullable=False),
        sa.Column(
            "zone_id",
            sa.Integer(),
            sa.ForeignKey("zones.id", ondelete="RESTRICT", name="fk_safety_updates_zone"),
            nullable=True,
        ),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_safety_updates_author"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_safety_updates_zone_id", "safety_updates", ["zone_id"])
    op.create_index("ix_safety_updates_created_by", "safety_updates", ["created_by"])


def downgrade() -> None:
    op.drop_index("ix_safety_updates_created_by", table_name="safety_updates")
    op.drop_index("ix_safety_updates_zone_id", table_name="safety_updates")
    op.drop_table("safety_updates")

    op.drop_index("uq_assistance_open_alert_user", table_name="assistance_requests")
    op.drop_index("ix_assistance_requests_status", table_name="assistance_requests")
    op.drop_index("ix_assistance_requests_user_id", table_name="assistance_requests")
    op.drop_index("ix_assistance_requests_alert_id", table_name="assistance_requests")
    op.drop_table("assistance_requests")
