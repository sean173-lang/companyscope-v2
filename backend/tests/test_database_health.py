from unittest.mock import MagicMock

from sqlalchemy.exc import SQLAlchemyError

from app.db.health import DatabaseStatus, get_database_status


def test_database_status_is_not_configured_without_an_engine(monkeypatch) -> None:
    monkeypatch.setattr("app.db.health.get_engine", lambda: None)

    assert get_database_status() is DatabaseStatus.NOT_CONFIGURED


def test_database_status_is_connected_after_select_one(monkeypatch) -> None:
    connection = MagicMock()
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = connection
    monkeypatch.setattr("app.db.health.get_engine", lambda: engine)

    assert get_database_status() is DatabaseStatus.CONNECTED
    connection.execute.assert_called_once()


def test_database_status_hides_connection_exception(monkeypatch) -> None:
    engine = MagicMock()
    engine.connect.side_effect = SQLAlchemyError("password=do-not-return")
    monkeypatch.setattr("app.db.health.get_engine", lambda: engine)

    assert get_database_status() is DatabaseStatus.UNAVAILABLE
