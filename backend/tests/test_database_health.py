import stat
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.core.database_env import write_database_env
from app.db.health import DatabaseStatus, get_database_status
from app.db.session import psycopg_url
from scripts.provision_supabase_roles import (
    PROJECT_REF,
    RUNTIME_ROLE,
    Inspection,
    Target,
    make_parser,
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


def test_password_setup_uses_hidden_psql_input_and_private_passfile(tmp_path, monkeypatch) -> None:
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
    observed: dict[str, object] = {}

    def fake_run(command, **kwargs):
        observed["command"] = command
        observed["input"] = kwargs["input"]
        observed["env"] = kwargs["env"]
        observed["capture_output"] = kwargs["capture_output"]
        observed["passfile"] = Path(kwargs["env"]["PGPASSFILE"])
        observed["permissions"] = stat.S_IMODE(observed["passfile"].stat().st_mode)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr("scripts.provision_supabase_roles.subprocess.run", fake_run)
    assert set_passwords_with_psql(
        target,
        "admin-test-secret",
        "runtime-test-secret",
        "migration-test-secret",
        "/usr/bin/psql",
    )
    assert observed["capture_output"] is True
    assert "admin-test-secret" not in " ".join(observed["command"])
    assert "PGPASSWORD" not in observed["env"]
    assert observed["permissions"] == 0o600
    assert "runtime-test-secret" in observed["input"]
    assert "migration-test-secret" in observed["input"]
    assert not observed["passfile"].exists()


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
    )

    assert valid.ready
    assert not missing_auth.ready
