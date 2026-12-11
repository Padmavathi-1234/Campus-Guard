from __future__ import annotations

from app.auth import INVALID_TOKEN_MESSAGE
from fastapi.testclient import TestClient


def test_unauthenticated_active_alerts_returns_401(client: TestClient) -> None:
    response = client.get("/alerts/active")

    assert response.status_code == 401
    body = response.json()
    assert body == {
        "status": 401,
        "code": "unauthorized",
        "message": INVALID_TOKEN_MESSAGE,
    }
