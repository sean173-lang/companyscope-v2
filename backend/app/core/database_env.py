"""Helpers for writing encoded database URLs to a private local env file."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from sqlalchemy.engine import URL

DATABASE_KEYS = (
    "COMPANYSCOPE_DATABASE_URL",
    "COMPANYSCOPE_MIGRATION_DATABASE_URL",
    "COMPANYSCOPE_DATABASE_SSLMODE",
    "COMPANYSCOPE_DATABASE_SSLROOTCERT",
)


def make_dsn(
    host: str,
    port: int,
    database: str,
    username: str,
    password: str,
) -> str:
    return URL.create(
        "postgresql+psycopg",
        username=username,
        password=password,
        host=host,
        port=port,
        database=database,
    ).render_as_string(hide_password=False)


def write_database_env(
    backend_dir: Path,
    *,
    host: str,
    port: int,
    database: str,
    runtime_username: str,
    runtime_password: str,
    migration_username: str,
    migration_password: str,
    sslrootcert: Path,
) -> Path:
    """Atomically update backend/.env while preserving unrelated settings."""
    if (
        not sslrootcert.is_file()
        or not sslrootcert.is_absolute()
        or not os.access(sslrootcert, os.R_OK)
    ):
        raise ValueError("A readable absolute CA certificate path is required")
    env_path = backend_dir / ".env"
    updates = {
        "COMPANYSCOPE_DATABASE_URL": make_dsn(
            host, port, database, runtime_username, runtime_password
        ),
        "COMPANYSCOPE_MIGRATION_DATABASE_URL": make_dsn(
            host, port, database, migration_username, migration_password
        ),
        "COMPANYSCOPE_DATABASE_SSLMODE": "verify-full",
        "COMPANYSCOPE_DATABASE_SSLROOTCERT": str(sslrootcert),
    }
    existing = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    key_prefixes = tuple(f"{key}=" for key in DATABASE_KEYS)
    preserved = [line for line in existing if not line.startswith(key_prefixes)]
    content = "\n".join([*preserved, *(f"{key}={value}" for key, value in updates.items()), ""])

    file_descriptor, temporary_name = tempfile.mkstemp(prefix=".env.", dir=backend_dir, text=True)
    try:
        os.fchmod(file_descriptor, 0o600)
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as temporary:
            temporary.write(content)
        os.replace(temporary_name, env_path)
        os.chmod(env_path, 0o600)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)
    return env_path
