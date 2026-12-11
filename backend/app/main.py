"""FastAPI application factory.

Business rules never live here: routers stay thin and services hold the rules.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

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
from app.routers import (
    alerts,
    audit,
    auth,
    dead_letters,
    health,
    incidents,
    safety_updates,
    users,
    zones,
)
from app.services.rate_limit import LoginRateLimiter
from app.services.retry import run_once

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        worker_task: asyncio.Task[None] | None = None
        if settings.retry_worker_enabled:
            async def _retry_loop() -> None:
                while True:
                    try:
                        await asyncio.to_thread(run_once, settings)
                    except Exception:
                        logger.exception("Retry worker loop tick failed")
                    await asyncio.sleep(settings.retry_worker_interval_seconds)

            worker_task = asyncio.create_task(_retry_loop())
        try:
            yield
        finally:
            if worker_task is not None:
                worker_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await worker_task

    docs_url = None if settings.app_env == "production" else "/docs"
    app = FastAPI(
        title="CAMPUSGUARD API",
        version=__version__,
        docs_url=docs_url,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.login_rate_limiter = LoginRateLimiter(
        max_attempts=settings.login_rate_limit_max_attempts,
        window_seconds=settings.login_rate_limit_window_seconds,
    )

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
    app.include_router(dead_letters.router)
    app.include_router(safety_updates.router)
    return app


app = create_app()
