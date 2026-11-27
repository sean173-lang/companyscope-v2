from unittest.mock import MagicMock

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.db.health import DatabaseStatus, get_database_status
from app.db.session import psycopg_url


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
