from logging.config import fileConfig

from alembic import context
from sqlalchemy import URL, create_engine, pool

import app.models  # noqa: F401 — register model metadata
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import psycopg_url

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def database_url() -> URL:
    settings = get_settings()
    url = settings.migration_database_url
    if not url:
        raise RuntimeError("COMPANYSCOPE_MIGRATION_DATABASE_URL is required to run migrations")
    return psycopg_url(
        url,
        sslmode=settings.database_sslmode,
        sslrootcert=settings.database_sslrootcert,
    )


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        version_table_schema="public",
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(
        database_url(),
        poolclass=pool.NullPool,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            version_table_schema="public",
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
