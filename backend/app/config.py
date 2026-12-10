"""Application settings with a production startup guard (G12 adjacent)."""

from __future__ import annotations

import logging
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

DEV_FALLBACK_SECRET = "dev-only-insecure-fallback-change-me"


class Settings(BaseSettings):
    """Environment-driven configuration.

    Reads ``APP_ENV``, ``DATABASE_URL``, ``JWT_SECRET``, ``JWT_EXPIRY_MINUTES``,
    ``SEED_PASSWORD``, ``LOG_LEVEL`` and ``CORS_ORIGINS`` from the environment or
    a local ``.env`` file.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///./campusguard.db"
    jwt_secret: str = ""
    jwt_expiry_minutes: int = 60
    seed_password: str = ""
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:8080"

    @model_validator(mode="after")
    def _guard_production_secret(self) -> Settings:
        if self.app_env == "production":
            if not self.jwt_secret or self.jwt_secret == DEV_FALLBACK_SECRET:
                raise ValueError(
                    "JWT_SECRET must be set to a real value when APP_ENV=production. "
                    "Refusing to start."
                )
        elif not self.jwt_secret:
            self.jwt_secret = DEV_FALLBACK_SECRET
            logger.warning(
                "JWT_SECRET is not set; using the development-only fallback. "
                "Never use this outside development."
            )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
