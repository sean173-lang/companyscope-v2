import stat
import termios
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.core.database_env import write_database_env
from app.db.health import DatabaseStatus, get_database_status
from app.db.session import psycopg_url
from scripts.provision_supabase_roles import (
    MIGRATION_ROLE,
    PROJECT_REF,
    RUNTIME_ROLE,
    Inspection,
    Target,
    make_parser,
    provision_roles,
    set_passwords_with_psql,
)


def test_database_status_is_not_configured_without_an_engine(monkeypatch) -> None:
    monkeypatch.setattr("app.db.health.get_engine", lambda: None)

    assert get_database_status() is DatabaseStatus.NOT_CONFIGURED


def test_database_status_is_connected_for_safe_runtime_role(monkeypatch) -> None:
    connection = MagicMock()
    connection.execute.return_value.scalar_one_or_none.return_value = True
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = connection
    monkeypatch.setattr("app.db.health.get_engine", lambda: engine)

    assert get_database_status() is DatabaseStatus.CONNECTED
    connection.execute.assert_called_once()


def test_database_status_is_unavailable_for_unsafe_runtime_role(monkeypatch) -> None:
    connection = MagicMock()
    connection.execute.return_value.scalar_one_or_none.return_value = False
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = connection
    monkeypatch.setattr("app.db.health.get_engine", lambda: engine)

    assert get_database_status() is DatabaseStatus.UNAVAILABLE


def test_database_status_hides_connection_exception(monkeypatch) -> None:
    engine = MagicMock()
    engine.connect.side_effect = SQLAlchemyError("password=do-not-return")
    monkeypatch.setattr("app.db.health.get_engine", lambda: engine)

    assert get_database_status() is DatabaseStatus.UNAVAILABLE


def test_psycopg_url_encodes_reserved_password_characters_and_enforces_tls() -> None:
    url = psycopg_url(
        "postgresql+psycopg://app:p%40ss%3Aword@db.example.test:5432/companyscope",
        sslmode="verify-full",
        sslrootcert="/tmp/supabase-ca.crt",
    )

    assert url.drivername == "postgresql+psycopg"
    assert url.password == "p@ss:word"
    assert url.query["sslmode"] == "verify-full"
    assert url.query["sslrootcert"] == "/tmp/supabase-ca.crt"
    assert "p%40ss%3Aword" in url.render_as_string(hide_password=False)


def test_psycopg_url_rejects_other_drivers() -> None:
    import pytest

    with pytest.raises(ValueError, match=r"postgresql\+psycopg"):
        psycopg_url("postgresql://user:password@localhost/db", sslmode="verify-full")


def test_database_credentials_are_excluded_from_settings_output() -> None:
    runtime_dsn = "postgresql+psycopg://runtime:runtime-secret@localhost/companyscope"
    migration_dsn = "postgresql+psycopg://migrator:migration-secret@localhost/companyscope"
    settings = Settings(
        database_url=runtime_dsn,
        migration_database_url=migration_dsn,
        _env_file=None,
    )

    assert runtime_dsn not in repr(settings)
    assert migration_dsn not in repr(settings)
    assert runtime_dsn not in str(settings.model_dump())
    assert migration_dsn not in str(settings.model_dump())


def test_tls_mode_is_limited_to_libpq_supported_values() -> None:
    import pytest

    with pytest.raises(ValidationError):
        Settings(database_sslmode="unsafe", _env_file=None)


def test_database_env_writer_encodes_passwords_and_sets_private_permissions(tmp_path) -> None:
    backend_dir = tmp_path / "backend"
    backend_dir.mkdir()
    certificate = tmp_path / "supabase-ca.crt"
    certificate.write_text("test CA certificate", encoding="utf-8")
    (backend_dir / ".env").write_text("COMPANYSCOPE_OPENAI_API_KEY=replace-me\n", encoding="utf-8")

    env_path = write_database_env(
        backend_dir,
        host="db.example.supabase.co",
        port=5432,
        database="postgres",
        runtime_username="companyscope_app",
        runtime_password="runtime@secret",
        migration_username="companyscope_migrator",
        migration_password="migration:secret",
        sslrootcert=certificate,
    )

    contents = env_path.read_text(encoding="utf-8")
    assert "COMPANYSCOPE_OPENAI_API_KEY=replace-me" in contents
    assert "runtime%40secret" in contents
    assert "migration%3Asecret" in contents
    assert "COMPANYSCOPE_DATABASE_SSLMODE=verify-full" in contents
    assert stat.S_IMODE(env_path.stat().st_mode) == 0o600


def _fake_psql_process(monkeypatch, target, tmp_path, prompt_failure_at=None):
    import scripts.provision_supabase_roles as provisioner

    observed: dict[str, object] = {"writes": [], "prompts": [], "transcript": bytearray()}

    class FakePsql:
        returncode = None

        def __init__(self, command, **kwargs):
            observed["command"] = command
            observed["popen_kwargs"] = kwargs
            observed["passfile"] = Path(kwargs["env"]["PGPASSFILE"])
            observed["passfile_permissions"] = stat.S_IMODE(observed["passfile"].stat().st_mode)
            observed["echo_enabled"] = bool(termios.tcgetattr(kwargs["stdin"])[3] & termios.ECHO)

        def poll(self):
            return self.returncode

        def wait(self, timeout=None):
            self.returncode = 0
            return self.returncode

        def terminate(self):
            self.returncode = -15

        def kill(self):
            self.returncode = -9

    def fake_wait(master_fd, process, prompt, transcript, *, timeout=20):
        observed["prompts"].append(prompt)
        if len(observed["prompts"]) == prompt_failure_at:
            transcript.extend(
                b"psql: error: prompt input exhausted\n"
                b"ERROR: permission denied to alter role\n"
            )
            observed["transcript"].extend(transcript)
            process.returncode = 3
            return False
        transcript.extend(prompt + b" ")
        observed["transcript"].extend(prompt + b" ")
        return True

    monkeypatch.setattr(provisioner.subprocess, "Popen", FakePsql)
    monkeypatch.setattr(provisioner, "_wait_for_psql_prompt", fake_wait)
    monkeypatch.setattr(
        provisioner.os,
        "write",
        lambda _fd, value: observed["writes"].append(value) or len(value),
    )
    return observed


def test_password_setup_uses_tty_prompt_handshake_without_password_pipe(
    tmp_path, monkeypatch
) -> None:
    certificate = tmp_path / "ca.crt"
    certificate.write_text("test CA", encoding="utf-8")
    target = Target(
        mode="direct",
        host="db.example.supabase.co",
        port=5432,
        database="postgres",
        admin_user="postgres",
        ca_file=certificate,
    )
    observed = _fake_psql_process(monkeypatch, target, tmp_path)

    outcome = set_passwords_with_psql(
        target,
        "admin-test-secret",
        "runtime-test-secret",
        "migration-test-secret",
        "/usr/bin/psql",
    )
    kwargs = observed["popen_kwargs"]
    assert outcome.succeeded
    assert kwargs["stdin"] == kwargs["stdout"] == kwargs["stderr"]
    assert "input" not in kwargs
    assert "PGPASSWORD" not in kwargs["env"]
    assert kwargs["env"]["PGSSLMODE"] == "verify-full"
    assert observed["passfile_permissions"] == 0o600
    assert observed["echo_enabled"] is False
    sent = b"".join(observed["writes"])
    assert sent.count(b"runtime-test-secret") == 2
    assert sent.count(b"migration-test-secret") == 2
    assert b"admin-test-secret" not in sent
    assert b"runtime-test-secret" not in observed["transcript"]
    assert b"migration-test-secret" not in observed["transcript"]
    assert observed["prompts"] == [
        f'Enter new password for user "{RUNTIME_ROLE}":'.encode(),
        b"Enter it again:",
        f'Enter new password for user "{MIGRATION_ROLE}":'.encode(),
        b"Enter it again:",
    ]
    assert not observed["passfile"].exists()


def test_partial_password_failure_can_resume_with_existing_roles_and_safe_diagnostics(
    tmp_path, monkeypatch
) -> None:
    certificate = tmp_path / "ca.crt"
    certificate.write_text("test CA", encoding="utf-8")
    target = Target("direct", "db.example.supabase.co", 5432, "postgres", "postgres", certificate)
    roles = {
        role_name: {
            "rolsuper": False,
            "rolbypassrls": False,
            "rolcreatedb": False,
            "rolcreaterole": False,
            "rolreplication": False,
            "rolinherit": False,
            "rolcanlogin": True,
            "owns_public_table": False,
            "memberships": (),
        }
        for role_name in (RUNTIME_ROLE, MIGRATION_ROLE)
    }
    inspection = Inspection(
        server_major=17,
        current_database="postgres",
        current_user="postgres",
        admin_is_superuser=False,
        admin_can_create_roles=True,
        auth_uid_exists=True,
        public_create_is_public=False,
        application_tables=(),
        existing_roles=roles,
        role_privileges={
            RUNTIME_ROLE: (True, True, False),
            MIGRATION_ROLE: (True, True, True),
        },
    )
    assert inspection.ready
    assert inspection.configuration_complete

    observed = _fake_psql_process(monkeypatch, target, tmp_path, prompt_failure_at=3)
    outcome = set_passwords_with_psql(
        target,
        "admin-test-secret",
        "runtime-test-secret",
        "migration-test-secret",
        "/usr/bin/psql",
    )

    assert not outcome.succeeded
    assert "permission denied to alter role" in (outcome.diagnostic or "")
    assert "admin-test-secret" not in (outcome.diagnostic or "")
    assert "runtime-test-secret" not in (outcome.diagnostic or "")
    assert "migration-test-secret" not in (outcome.diagnostic or "")
    assert b"runtime-test-secret" not in observed["transcript"]
    assert observed["passfile"].exists() is False

    class FakeResult:
        @staticmethod
        def fetchall():
            return []

    class FakeConnection:
        def __init__(self):
            self.queries = []

        def execute(self, query, *args):
            self.queries.append(repr(query))
            return FakeResult()

    connection = FakeConnection()
    provision_roles(connection, inspection)
    assert connection.queries == []

    unsafe_state = replace(
        inspection,
        role_privileges={**inspection.role_privileges, RUNTIME_ROLE: (True, True, True)},
    )
    assert not unsafe_state.ready
    import pytest

    with pytest.raises(RuntimeError, match="unsafe"):
        provision_roles(connection, unsafe_state)


def test_supabase_provisioner_defaults_to_dry_run_and_uses_pooler_login_format(tmp_path) -> None:
    assert make_parser().parse_args([]).apply is False
    target = Target(
        mode="session-pooler",
        host="aws-0-eu-west-1.pooler.supabase.com",
        port=5432,
        database="postgres",
        admin_user=f"postgres.{PROJECT_REF}",
        ca_file=tmp_path / "ca.crt",
    )

    assert target.runtime_login == f"{RUNTIME_ROLE}.{PROJECT_REF}"
    assert target.migration_login == f"companyscope_migrator.{PROJECT_REF}"


def test_provisioner_preflight_requires_auth_empty_schema_and_role_creation() -> None:
    valid = Inspection(
        server_major=17,
        current_database="postgres",
        current_user="postgres",
        admin_is_superuser=False,
        admin_can_create_roles=True,
        auth_uid_exists=True,
        public_create_is_public=False,
        application_tables=(),
        existing_roles={},
        role_privileges={},
    )
    missing_auth = Inspection(
        server_major=17,
        current_database="postgres",
        current_user="postgres",
        admin_is_superuser=False,
        admin_can_create_roles=True,
        auth_uid_exists=False,
        public_create_is_public=False,
        application_tables=(),
        existing_roles={},
        role_privileges={},
    )

    assert valid.ready
    assert not missing_auth.ready
