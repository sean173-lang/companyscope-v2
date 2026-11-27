"""Optional SQLAlchemy engine and session lifecycle."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine | None:
    """Build the engine lazily; no database is required to boot the API."""
    database_url = get_settings().database_url
    if not database_url:
        return None
    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        connect_args={"connect_timeout": 3},
    )


@lru_cache
def get_session_factory() -> sessionmaker[Session] | None:
    engine = get_engine()
    if engine is None:
        return None
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    factory = get_session_factory()
    if factory is None:
        raise RuntimeError("Database is not configured")
    with factory() as session:
        yield session


def dispose_engine() -> None:
    engine = get_engine()
    if engine is not None:
        engine.dispose()
    get_session_factory.cache_clear()
    get_engine.cache_clear()
