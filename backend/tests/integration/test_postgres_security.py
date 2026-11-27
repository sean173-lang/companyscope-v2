"""RLS and role assertions; run only on a disposable local Supabase-compatible DB."""

import uuid
from datetime import UTC, datetime, timedelta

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


def requires_workspace_policies(admin_engine) -> None:
    with admin_engine.connect() as connection:
        policies = set(
            connection.execute(
                text(
                    """
                    SELECT tablename, policyname FROM pg_policies
                    WHERE schemaname = 'public'
                    """
                )
            ).tuples()
        )
        function_is_security_definer = connection.scalar(
            text(
                """
                SELECT prosecdef FROM pg_proc
                WHERE oid = 'public.companyscope_has_workspace_access(uuid)'::regprocedure
                """
            )
        )
    assert ("companies", "companyscope_workspace_access") in policies
    assert ("workspaces", "companyscope_workspace_access") in policies
    assert ("workspace_members", "companyscope_member_self_read") in policies
    assert function_is_security_definer is False


def test_runtime_role_is_least_privilege(admin_engine, runtime_engine) -> None:
    requires_workspace_policies(admin_engine)
    with runtime_engine.connect() as connection:
        assert runtime_role_is_safe(connection)


def test_runtime_rls_cannot_read_another_workspace(admin_engine, runtime_engine, records) -> None:
    requires_workspace_policies(admin_engine)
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
                text("SELECT set_config('companyscope.user_id', :user_id, true)"),
                {"user_id": str(user_id)},
            )
            rows = set(connection.scalars(select(Company.id)))
        assert company_a_id in rows
        assert company_b_id not in rows
    finally:
        with Session(admin_engine) as session, session.begin():
            session.delete(session.get(Workspace, workspace_b_id))


def test_runtime_rls_denies_missing_and_invalid_user_context(runtime_engine, records) -> None:
    _workspace_id, company_id = records
    with runtime_engine.connect() as connection, connection.begin():
        assert company_id not in set(connection.scalars(select(Company.id)))

        connection.execute(
            text("SELECT set_config('companyscope.user_id', :invalid_user_id, true)"),
            {"invalid_user_id": "not-a-user-uuid"},
        )
        assert company_id not in set(connection.scalars(select(Company.id)))


def test_anonymous_role_cannot_read_or_write_company_data(
    admin_engine, anonymous_engine, records
) -> None:
    requires_workspace_policies(admin_engine)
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


def test_execution_grant_insert_is_workspace_scoped_and_single_use(
    admin_engine, runtime_engine, records
) -> None:
    workspace_id, _company_id = records
    user_id = uuid.uuid4()
    token_hash = uuid.uuid4().hex * 2
    other_workspace_id = uuid.uuid4()
    with Session(admin_engine) as session, session.begin():
        session.add(WorkspaceMember(workspace_id=workspace_id, auth_user_id=user_id, role="member"))
        session.add(
            Workspace(
                id=other_workspace_id,
                name="SYNTHETIC GRANT ISOLATION WORKSPACE",
                slug=f"grant-isolation-{other_workspace_id}",
            )
        )

    try:
        with runtime_engine.connect() as connection, connection.begin():
            connection.execute(
                text("SELECT set_config('companyscope.user_id', :user_id, true)"),
                {"user_id": str(user_id)},
            )
            connection.execute(
                text("""
                    INSERT INTO public.research_execution_grants
                        (workspace_id, auth_user_id, token_sha256, company_name,
                         jurisdiction, expires_at)
                    VALUES (:workspace_id, :user_id, :token_hash, 'Synthetic Ltd', 'GB',
                            :expires_at)
                """),
                {
                    "workspace_id": workspace_id,
                    "user_id": user_id,
                    "token_hash": token_hash,
                    "expires_at": datetime.now(UTC) + timedelta(minutes=2),
                },
            )
            claimed = (
                connection.execute(
                    text("SELECT * FROM public.companyscope_consume_research_grant(:token_hash)"),
                    {"token_hash": token_hash},
                )
                .mappings()
                .first()
            )
            assert str(claimed["workspace_id"]) == str(workspace_id)
            assert str(claimed["auth_user_id"]) == str(user_id)
            replay = (
                connection.execute(
                    text("SELECT * FROM public.companyscope_consume_research_grant(:token_hash)"),
                    {"token_hash": token_hash},
                )
                .mappings()
                .first()
            )
            assert replay is None

            with pytest.raises(SQLAlchemyError):
                with connection.begin_nested():
                    connection.execute(
                        text("SELECT token_sha256 FROM public.research_execution_grants")
                    )

            with pytest.raises(SQLAlchemyError):
                with connection.begin_nested():
                    connection.execute(
                        text("""
                            INSERT INTO public.research_execution_grants
                                (workspace_id, auth_user_id, token_sha256, company_name,
                                 jurisdiction, expires_at)
                            VALUES (:workspace_id, :user_id, :token_hash,
                                    'Synthetic Ltd', 'GB', :expires_at)
                        """),
                        {
                            "workspace_id": other_workspace_id,
                            "user_id": user_id,
                            "token_hash": uuid.uuid4().hex * 2,
                            "expires_at": datetime.now(UTC) + timedelta(minutes=2),
                        },
                    )
    finally:
        with Session(admin_engine) as session, session.begin():
            session.delete(session.get(Workspace, other_workspace_id))
