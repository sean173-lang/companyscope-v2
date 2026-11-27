"""Guarded fixtures for a pre-migrated, dedicated local PostgreSQL database."""

import os
import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.db.session import psycopg_url
from app.models import Company, Workspace


def _test_engine(env_name: str) -> Engine:
    raw_url = os.getenv(env_name)
    if not raw_url:
        pytest.skip(f"Set {env_name} to run PostgreSQL integration tests.")
    url = make_url(raw_url)
    if url.drivername != "postgresql+psycopg":
        pytest.fail(f"{env_name} must use postgresql+psycopg.")
    if url.host not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail("Integration tests are restricted to local PostgreSQL; no remote DB was used.")
    if not (url.database or "").endswith("_test"):
        pytest.fail("Integration tests require a dedicated database whose name ends in _test.")
    sslmode = os.getenv("COMPANYSCOPE_TEST_DATABASE_SSLMODE", "prefer")
    rootcert = os.getenv("COMPANYSCOPE_TEST_DATABASE_SSLROOTCERT")
    return create_engine(
        psycopg_url(raw_url, sslmode=sslmode, sslrootcert=rootcert),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


@pytest.fixture(scope="session")
def admin_engine() -> Iterator[Engine]:
    engine = _test_engine("COMPANYSCOPE_TEST_DATABASE_URL")
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1 FROM public.alembic_version")
    except Exception:
        engine.dispose()
        pytest.fail("Test PostgreSQL must already have the reviewed Alembic migration applied.")
    yield engine
    engine.dispose()


@pytest.fixture
def records(admin_engine: Engine) -> Iterator[tuple[uuid.UUID, uuid.UUID]]:
    """Create committed unique synthetic rows and cascade-delete their workspace afterward."""
    workspace_id = uuid.uuid4()
    company_id = uuid.uuid4()
    with Session(admin_engine) as session:
        workspace = Workspace(
            id=workspace_id,
            name="SYNTHETIC INTEGRATION TEST — DO NOT TREAT AS REAL",
            slug=f"integration-{workspace_id}",
        )
        session.add(workspace)
        session.add(
            Company(
                id=company_id,
                workspace_id=workspace_id,
                jurisdiction="SYNTHETIC",
                register_id=f"TEST-{company_id}",
                name="SYNTHETIC TEST COMPANY — NO REAL ENTITY",
                status="synthetic-test-only",
            )
        )
        session.commit()
    try:
        yield workspace_id, company_id
    finally:
        with Session(admin_engine) as session, session.begin():
            session.execute(delete(Workspace).where(Workspace.id == workspace_id))
