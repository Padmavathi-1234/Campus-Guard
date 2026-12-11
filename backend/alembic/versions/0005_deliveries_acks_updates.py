"""Deliveries, acknowledgements, alert updates, and dead letters for P4/P4b.

Revision ID: 0005_deliveries_acks_updates
Revises: 0004_decisions_alerts
Create Date: 2026-12-11
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_deliveries_acks_updates"
down_revision: str | None = "0004_decisions_alerts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DELIVERY_CHANNEL = sa.Enum(
    "in_app",
    name="delivery_channel",
    native_enum=False,
    length=20,
)

DELIVERY_STATUS = sa.Enum(
    "pending",
    "delivered",
    "failed",
    "dead",
    "cancelled",
    name="delivery_status",
    native_enum=False,
    length=20,
)


def upgrade() -> None:
    op.create_table(
        "deliveries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "alert_id",
            sa.Integer(),
            sa.ForeignKey("alerts.id", ondelete="RESTRICT", name="fk_deliveries_alert"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_deliveries_user"),
            nullable=False,
        ),
        sa.Column(
            "channel",
            DELIVERY_CHANNEL,
            nullable=False,
            server_default=sa.text("'in_app'"),
        ),
        sa.Column(
            "status",
            DELIVERY_STATUS,
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column(
            "attempt_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("last_error", sa.String(length=500), nullable=True),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "alert_id",
            "user_id",
            "channel",
            name="uq_deliveries_alert_user_channel",
        ),
    )
    op.create_index("ix_deliveries_alert_id", "deliveries", ["alert_id"])
    op.create_index("ix_deliveries_user_id", "deliveries", ["user_id"])
    op.create_index("ix_deliveries_status", "deliveries", ["status"])
    op.create_index("ix_deliveries_next_attempt_at", "deliveries", ["next_attempt_at"])

    op.create_table(
        "acknowledgements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "alert_id",
            sa.Integer(),
            sa.ForeignKey("alerts.id", ondelete="RESTRICT", name="fk_acknowledgements_alert"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_acknowledgements_user"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "alert_id",
            "user_id",
            name="uq_acknowledgements_alert_user",
        ),
    )
    op.create_index("ix_acknowledgements_alert_id", "acknowledgements", ["alert_id"])
    op.create_index("ix_acknowledgements_user_id", "acknowledgements", ["user_id"])

    op.create_table(
        "alert_updates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "alert_id",
            sa.Integer(),
            sa.ForeignKey("alerts.id", ondelete="RESTRICT", name="fk_alert_updates_alert"),
            nullable=False,
        ),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_alert_updates_created_by"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_alert_updates_alert_id", "alert_updates", ["alert_id"])
    op.create_index("ix_alert_updates_created_by", "alert_updates", ["created_by"])

    op.create_table(
        "dead_letters",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "delivery_id",
            sa.Integer(),
            sa.ForeignKey("deliveries.id", ondelete="RESTRICT", name="fk_dead_letters_delivery"),
            nullable=False,
        ),
        sa.Column(
            "alert_id",
            sa.Integer(),
            sa.ForeignKey("alerts.id", ondelete="RESTRICT", name="fk_dead_letters_alert"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT", name="fk_dead_letters_user"),
            nullable=False,
        ),
        sa.Column("channel", DELIVERY_CHANNEL, nullable=False),
        sa.Column("final_error", sa.String(length=500), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("redriven_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("delivery_id", name="uq_dead_letters_delivery_id"),
    )
    op.create_index("ix_dead_letters_alert_id", "dead_letters", ["alert_id"])
    op.create_index("ix_dead_letters_user_id", "dead_letters", ["user_id"])
    op.create_index("ix_dead_letters_redriven_at", "dead_letters", ["redriven_at"])


def downgrade() -> None:
    op.drop_index("ix_dead_letters_redriven_at", table_name="dead_letters")
    op.drop_index("ix_dead_letters_user_id", table_name="dead_letters")
    op.drop_index("ix_dead_letters_alert_id", table_name="dead_letters")
    op.drop_table("dead_letters")

    op.drop_index("ix_alert_updates_created_by", table_name="alert_updates")
    op.drop_index("ix_alert_updates_alert_id", table_name="alert_updates")
    op.drop_table("alert_updates")

    op.drop_index("ix_acknowledgements_user_id", table_name="acknowledgements")
    op.drop_index("ix_acknowledgements_alert_id", table_name="acknowledgements")
    op.drop_table("acknowledgements")

    op.drop_index("ix_deliveries_next_attempt_at", table_name="deliveries")
    op.drop_index("ix_deliveries_status", table_name="deliveries")
    op.drop_index("ix_deliveries_user_id", table_name="deliveries")
    op.drop_index("ix_deliveries_alert_id", table_name="deliveries")
    op.drop_table("deliveries")
