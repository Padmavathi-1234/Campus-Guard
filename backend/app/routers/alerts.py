"""Placeholder protected route.

P0 needs a real 401 on an unauthenticated protected path so `make smoke` can verify
the proxy and the error shape before authentication exists. P1/P2 replace this with
the authenticated alerts router; until then every request is refused.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/active")
def list_active_alerts() -> list[dict]:
    raise HTTPException(status_code=401, detail="Authentication required.")
