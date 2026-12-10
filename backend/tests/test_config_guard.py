from __future__ import annotations

import logging

import pytest
from app.config import DEV_FALLBACK_SECRET, Settings
from pydantic import ValidationError


def _settings(**overrides) -> Settings:
    values = {"_env_file": None, **overrides}
    return Settings(**values)


def test_production_without_secret_refuses_to_start() -> None:
    with pytest.raises(ValidationError) as excinfo:
        _settings(app_env="production", jwt_secret="")

    assert "JWT_SECRET" in str(excinfo.value)


def test_production_with_development_fallback_refuses_to_start() -> None:
    with pytest.raises(ValidationError):
        _settings(app_env="production", jwt_secret=DEV_FALLBACK_SECRET)


def test_production_with_real_secret_starts() -> None:
    settings = _settings(app_env="production", jwt_secret="a-real-production-secret")
    assert settings.jwt_secret == "a-real-production-secret"


def test_development_without_secret_uses_fallback_and_warns(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING):
        settings = _settings(app_env="development", jwt_secret="")

    assert settings.jwt_secret == DEV_FALLBACK_SECRET
    assert any("development-only fallback" in message for message in caplog.messages)


def test_production_reads_secret_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET", "from-the-environment")
    settings = Settings(_env_file=None)

    assert settings.app_env == "production"
    assert settings.jwt_secret == "from-the-environment"


def test_production_with_empty_environment_secret_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("JWT_SECRET", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
