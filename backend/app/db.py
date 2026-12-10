"""Database engine, session factory and the FastAPI session dependency."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings


def make_engine(database_url: str) -> Engine:
    """Build an engine and enable SQLite foreign keys.

    SQLite does not enforce foreign keys unless the pragma is set per connection, so
    tests and the runtime get the same behaviour here.
    """

    is_sqlite = database_url.startswith("sqlite")
    is_in_memory = database_url in {"sqlite://", "sqlite:///:memory:"}
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False} if is_sqlite else {},
        # An in-memory database lives in one connection. A StaticPool shares that
        # connection across threads, so tests and TestClient see the same tables.
        poolclass=StaticPool if is_in_memory else None,
        pool_pre_ping=True,
        future=True,
    )

    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record) -> None:  # noqa: ANN001
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = make_engine(Settings().database_url)
SessionLocal = sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False, class_=Session
)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed."""

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
