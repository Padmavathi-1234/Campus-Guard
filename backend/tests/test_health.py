from __future__ import annotations

from fastapi.testclient import TestClient

FORBIDDEN_KEY_PARTS = ("secret", "password", "token", "key")


def _walk_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key)
            yield from _walk_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_keys(child)


def test_health_returns_ok_and_environment(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["environment"] == "test"
    assert body["version"] == "0.1.0"


def test_health_exposes_no_secret_fields(client: TestClient) -> None:
    body = client.get("/health").json()
    keys = [key.lower() for key in _walk_keys(body)]

    leaked = [key for key in keys if any(part in key for part in FORBIDDEN_KEY_PARTS)]
    assert leaked == []


def test_health_is_not_authenticated(client: TestClient) -> None:
    assert client.get("/health").status_code == 200
