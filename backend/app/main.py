"""FastAPI application factory.

Business rules never live here: routers stay thin and services hold the rules.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import __version__
from app.config import Settings
from app.errors import (
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.logging_setup import configure_logging
from app.routers import alerts, audit, auth, health, incidents, users, zones


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_logging(settings.log_level)

    docs_url = None if settings.app_env == "production" else "/docs"
    app = FastAPI(
        title="CAMPUSGUARD API",
        version=__version__,
        docs_url=docs_url,
        redoc_url=None,
    )
    app.state.settings = settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(zones.router)
    app.include_router(incidents.router)
    app.include_router(alerts.router)
    app.include_router(audit.router)
    return app


app = create_app()
