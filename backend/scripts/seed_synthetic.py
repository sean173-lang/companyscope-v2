"""Opt-in, obviously synthetic workspace data for local UI/database development."""

import os

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_engine
from app.models import Company, Workspace

SYNTHETIC_NOTICE = "SYNTHETIC TEST RECORD — NOT A REAL COMPANY OR RESEARCH RESULT"


def main() -> None:
    if os.getenv("COMPANYSCOPE_ALLOW_SYNTHETIC_SEED") != "true":
        raise SystemExit(
            "Set COMPANYSCOPE_ALLOW_SYNTHETIC_SEED=true to create clearly labelled demo data."
        )
    engine = get_engine()
    if engine is None:
        raise SystemExit("COMPANYSCOPE_DATABASE_URL is required; no data was created.")
    settings = get_settings()
    database_host = make_url(settings.database_url).host
    if settings.env != "development" or database_host not in {"localhost", "127.0.0.1", "::1"}:
        raise SystemExit(
            "Synthetic seed is restricted to a local development database; no data was created."
        )

    with Session(engine) as session, session.begin():
        workspace = session.scalar(select(Workspace).where(Workspace.slug == "synthetic-demo"))
        if workspace is None:
            workspace = Workspace(name="Synthetic Demo Workspace", slug="synthetic-demo")
            session.add(workspace)
            session.flush()
        company = session.scalar(
            select(Company).where(
                Company.workspace_id == workspace.id,
                Company.jurisdiction == "SYNTHETIC",
                Company.register_id == "SYNTHETIC-000001",
            )
        )
        if company is None:
            session.add(
                Company(
                    workspace_id=workspace.id,
                    jurisdiction="SYNTHETIC",
                    register_id="SYNTHETIC-000001",
                    name=SYNTHETIC_NOTICE,
                    status="synthetic-only",
                )
            )
    print("Created or verified clearly labelled synthetic demo data.")


if __name__ == "__main__":
    main()
