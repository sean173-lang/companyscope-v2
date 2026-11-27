"""Create, verify, and cascade-delete a synthetic profile on local *_test PostgreSQL only."""

from __future__ import annotations

import os
import uuid

from sqlalchemy import Engine, create_engine, delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import psycopg_url
from app.models import Company, CompanySnapshot, CorporateChange, Workspace
from app.schemas.persistence import SnapshotCreate
from app.services.snapshots import SnapshotService


def local_test_engine() -> Engine:
    if os.getenv("COMPANYSCOPE_ENV") != "development":
        raise SystemExit("Synthetic smoke test requires COMPANYSCOPE_ENV=development.")
    if os.getenv("COMPANYSCOPE_ALLOW_SYNTHETIC_SMOKE") != "true":
        raise SystemExit("Set COMPANYSCOPE_ALLOW_SYNTHETIC_SMOKE=true to opt in.")
    settings = get_settings()
    raw_url = settings.migration_database_url
    if not raw_url:
        raise SystemExit("Migration database URL is not configured; no data was created.")
    url = make_url(raw_url)
    if url.host not in {"localhost", "127.0.0.1", "::1"} or not (url.database or "").endswith(
        "_test"
    ):
        raise SystemExit("Smoke test is restricted to a local database ending in _test.")
    return create_engine(
        psycopg_url(
            raw_url,
            sslmode=settings.database_sslmode,
            sslrootcert=settings.database_sslrootcert,
        ),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


def main() -> None:
    engine = local_test_engine()
    workspace_id = uuid.uuid4()
    try:
        with Session(engine) as session, session.begin():
            session.add(
                Workspace(
                    id=workspace_id,
                    name="SYNTHETIC SMOKE TEST — NO REAL ENTITY",
                    slug=f"smoke-{workspace_id}",
                )
            )
            company = Company(
                workspace_id=workspace_id,
                jurisdiction="SYNTHETIC",
                register_id=f"SMOKE-{uuid.uuid4()}",
                name="SYNTHETIC SMOKE TEST COMPANY — NO REAL ENTITY",
                status="synthetic-test-only",
            )
            session.add(company)
            session.flush()
            company_id = company.id

        service = SnapshotService()
        for profile in ({"status": "synthetic-active"}, {"status": "synthetic-changed"}):
            with Session(engine) as session:
                service.save(
                    session,
                    workspace_id,
                    company_id,
                    SnapshotCreate(data=profile),
                )

        with Session(engine) as session:
            versions = session.scalars(
                select(CompanySnapshot.version)
                .where(CompanySnapshot.company_id == company_id)
                .order_by(CompanySnapshot.version)
            ).all()
            changes = session.scalar(
                select(CorporateChange.id).where(CorporateChange.company_id == company_id)
            )
            if versions != [1, 2] or changes is None:
                raise RuntimeError("Synthetic persistence and change detection check failed.")
    finally:
        try:
            with Session(engine) as session, session.begin():
                session.execute(delete(Workspace).where(Workspace.id == workspace_id))
        finally:
            engine.dispose()
    print("Synthetic PostgreSQL smoke test passed; cleanup completed.")


if __name__ == "__main__":
    main()
