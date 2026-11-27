"""Optional SQLAlchemy engine and session lifecycle."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import URL, Engine, create_engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.security import runtime_role_is_safe


def psycopg_url(raw_url: str, *, sslmode: str, sslrootcert: str | None = None) -> URL:
    """Parse a Psycopg 3 URL and enforce configured TLS verification parameters."""
    url = make_url(raw_url)
    if url.drivername != "postgresql+psycopg":
        raise ValueError("Database URLs must use the postgresql+psycopg driver")
    query = dict(url.query)
    query["sslmode"] = sslmode
    if sslrootcert:
        query["sslrootcert"] = sslrootcert
    return url.set(query=query)


@lru_cache
def get_engine() -> Engine | None:
    """Build the engine lazily; no database is required to boot the API."""
    settings = get_settings()
    if not settings.database_url:
        return None
    return create_engine(
        psycopg_url(
            settings.database_url,
            sslmode=settings.database_sslmode,
            sslrootcert=settings.database_sslrootcert,
        ),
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
        if not runtime_role_is_safe(session.connection()):
            raise RuntimeError("Runtime database role does not meet least-privilege requirements")
        yield session


def dispose_engine() -> None:
    engine = get_engine()
    if engine is not None:
        engine.dispose()
    get_session_factory.cache_clear()
    get_engine.cache_clear()
