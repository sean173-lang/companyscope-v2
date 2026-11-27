"""RLS and role assertions; run only on a disposable local Supabase-compatible DB."""

import uuid

import pytest
from sqlalchemy import Engine, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.security import runtime_role_is_safe
from app.models import Company, Workspace, WorkspaceMember
from tests.integration.conftest import _test_engine

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def runtime_engine() -> Engine:
    return _test_engine("COMPANYSCOPE_TEST_RUNTIME_DATABASE_URL")


@pytest.fixture(scope="module")
def anonymous_engine() -> Engine:
    return _test_engine("COMPANYSCOPE_TEST_ANON_DATABASE_URL")


def requires_supabase_auth(admin_engine) -> None:
    with admin_engine.connect() as connection:
        auth_uid_exists = connection.scalar(
            text("SELECT to_regprocedure('auth.uid()') IS NOT NULL")
        )
    if not auth_uid_exists:
        pytest.skip("RLS claim tests require a test PostgreSQL with Supabase auth.uid().")


def test_runtime_role_is_least_privilege(admin_engine, runtime_engine) -> None:
    requires_supabase_auth(admin_engine)
    with runtime_engine.connect() as connection:
        assert runtime_role_is_safe(connection)


def test_runtime_rls_cannot_read_another_workspace(admin_engine, runtime_engine, records) -> None:
    requires_supabase_auth(admin_engine)
    workspace_a_id, company_a_id = records
    workspace_b_id = uuid.uuid4()
    company_b_id = uuid.uuid4()
    user_id = uuid.uuid4()
    with Session(admin_engine) as session, session.begin():
        session.add(
            Workspace(
                id=workspace_b_id,
                name="SYNTHETIC ISOLATION TEST WORKSPACE",
                slug=f"rls-test-{workspace_b_id}",
            )
        )
        session.add(
            Company(
                id=company_b_id,
                workspace_id=workspace_b_id,
                jurisdiction="SYNTHETIC",
                register_id=f"RLS-{company_b_id}",
                name="SYNTHETIC ISOLATION TEST COMPANY",
            )
        )
        session.add(
            WorkspaceMember(workspace_id=workspace_a_id, auth_user_id=user_id, role="member")
        )
    try:
        with runtime_engine.connect() as connection, connection.begin():
            connection.execute(
                text("SELECT set_config('request.jwt.claim.sub', :user_id, true)"),
                {"user_id": str(user_id)},
            )
            rows = set(connection.scalars(select(Company.id)))
        assert company_a_id in rows
        assert company_b_id not in rows
    finally:
        with Session(admin_engine) as session, session.begin():
            session.delete(session.get(Workspace, workspace_b_id))


def test_anonymous_role_cannot_read_or_write_company_data(
    admin_engine, anonymous_engine, records
) -> None:
    requires_supabase_auth(admin_engine)
    workspace_id, company_id = records
    with anonymous_engine.connect() as connection, connection.begin():
        try:
            with connection.begin_nested():
                visible = set(connection.scalars(select(Company.id)))
        except SQLAlchemyError:
            visible = set()
        assert company_id not in visible

        with pytest.raises(SQLAlchemyError):
            with connection.begin_nested():
                connection.execute(
                    text(
                        """
                        INSERT INTO public.companies
                            (workspace_id, jurisdiction, register_id, name)
                        VALUES (:workspace_id, 'SYNTHETIC', :register_id, 'SYNTHETIC ANON TEST')
                        """
                    ),
                    {"workspace_id": workspace_id, "register_id": f"ANON-{uuid.uuid4()}"},
                )
