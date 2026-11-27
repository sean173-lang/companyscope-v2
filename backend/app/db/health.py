"""Sanitized database connectivity probe."""

from enum import StrEnum

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import get_engine


class DatabaseStatus(StrEnum):
    NOT_CONFIGURED = "not_configured"
    CONNECTED = "connected"
    UNAVAILABLE = "unavailable"


def get_database_status() -> DatabaseStatus:
    try:
        engine = get_engine()
        if engine is None:
            return DatabaseStatus.NOT_CONFIGURED
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return DatabaseStatus.UNAVAILABLE
    return DatabaseStatus.CONNECTED
