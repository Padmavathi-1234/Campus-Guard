"""Zone list for authenticated users."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, Zone
from app.rbac import current_user
from app.schemas import ZoneSummary

router = APIRouter(tags=["zones"])


@router.get("/zones", response_model=list[ZoneSummary])
def list_zones(
    _: User = Depends(current_user), db: Session = Depends(get_db)
) -> list[Zone]:
    statement = select(Zone).where(Zone.is_active.is_(True)).order_by(Zone.name)
    return list(db.scalars(statement))
