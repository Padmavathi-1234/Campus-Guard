"""Operator response summary service (AC-OPS-1, AC-DLQ-4)."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Acknowledgement,
    Alert,
    AlertUpdate,
    AssistanceRequest,
    AssistanceRequestStatus,
    Delivery,
    DeliveryStatus,
    User,
    UserRole,
)
from app.schemas import (
    AlertResponseSummary,
    AlertUpdateSummary,
    AssistanceRequestSummary,
    DeliveryStatusCounts,
)


def get_responses(db: Session, operator: User, alert_id: int) -> AlertResponseSummary:
    """Return delivery counts by status, acknowledgement count, and updates for operators."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")

    grouped = db.execute(
        select(Delivery.status, func.count(Delivery.id))
        .where(Delivery.alert_id == alert.id)
        .group_by(Delivery.status)
    ).all()

    counts = {status.value: 0 for status in DeliveryStatus}
    total_deliveries = 0
    for status, count in grouped:
        key = status.value if isinstance(status, DeliveryStatus) else str(status)
        counts[key] = int(count)
        total_deliveries += int(count)

    acknowledgement_count = int(
        db.scalar(
            select(func.count(Acknowledgement.id)).where(
                Acknowledgement.alert_id == alert.id
            )
        )
        or 0
    )

    updates = list(
        db.scalars(
            select(AlertUpdate)
            .where(AlertUpdate.alert_id == alert.id)
            .order_by(AlertUpdate.created_at.asc(), AlertUpdate.id.asc())
        )
    )

    open_first = case(
        (AssistanceRequest.status == AssistanceRequestStatus.OPEN, 0),
        else_=1,
    )
    assist_rows = list(
        db.scalars(
            select(AssistanceRequest)
            .options(joinedload(AssistanceRequest.user))
            .where(AssistanceRequest.alert_id == alert.id)
            .order_by(
                open_first,
                AssistanceRequest.created_at.desc(),
                AssistanceRequest.id.desc(),
            )
        )
    )
    open_assistance_count = sum(
        1 for row in assist_rows if row.status is AssistanceRequestStatus.OPEN
    )
    assistance_requests = [
        AssistanceRequestSummary(
            id=row.id,
            alert_id=row.alert_id,
            user_id=row.user_id,
            user_name=row.user.name if row.user is not None else None,
            note=row.note,
            status=row.status,
            created_at=row.created_at,
            handled_at=row.handled_at,
        )
        for row in assist_rows
    ]

    return AlertResponseSummary(
        alert_id=alert.id,
        status=alert.status,
        delivery_counts=DeliveryStatusCounts(**counts),
        total_deliveries=total_deliveries,
        acknowledgement_count=acknowledgement_count,
        updates=[AlertUpdateSummary.model_validate(item) for item in updates],
        open_assistance_count=open_assistance_count,
        assistance_requests=assistance_requests,
    )
