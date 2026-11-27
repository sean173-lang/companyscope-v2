"""Interactively write local database DSNs without echoing passwords."""

from __future__ import annotations

import getpass
import os
import tempfile
from pathlib import Path

from sqlalchemy.engine import URL


def ask(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip() or (default or "")
    if "\n" in value or "\r" in value:
        raise SystemExit("Values must be a single line.")
    return value


def make_dsn(host: str, port: int, database: str, username: str, password: str) -> str:
    return URL.create(
        "postgresql+psycopg",
        username=username,
        password=password,
        host=host,
        port=port,
        database=database,
    ).render_as_string(hide_password=False)


def main() -> None:
    if not os.isatty(0):
        raise SystemExit("Run this setup helper in a private interactive terminal.")

    backend_dir = Path(__file__).resolve().parents[1]
    env_path = backend_dir / ".env"
    host = ask("Database host")
    port = int(ask("Database port", "5432"))
    database = ask("Database name", "postgres")
    sslmode = ask("PostgreSQL sslmode", "verify-full")
    sslrootcert = ask("Absolute path to database CA certificate (optional)")
    app_user = ask("Least-privilege runtime login", "companyscope_app")
    app_password = getpass.getpass("Runtime database password (hidden): ")
    migration_user = ask("Privileged migration login", "companyscope_migrator")
    migration_password = getpass.getpass("Migration database password (hidden): ")

    updates = {
        "COMPANYSCOPE_DATABASE_URL": make_dsn(host, port, database, app_user, app_password),
        "COMPANYSCOPE_MIGRATION_DATABASE_URL": make_dsn(
            host, port, database, migration_user, migration_password
        ),
        "COMPANYSCOPE_DATABASE_SSLMODE": sslmode,
        "COMPANYSCOPE_DATABASE_SSLROOTCERT": sslrootcert,
    }
    existing = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    keys = set(updates)
    preserved = [line for line in existing if not any(line.startswith(f"{key}=") for key in keys)]
    content = "\n".join([*preserved, *(f"{key}={value}" for key, value in updates.items()), ""])

    fd, temporary_name = tempfile.mkstemp(prefix=".env.", dir=backend_dir, text=True)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as temporary:
            temporary.write(content)
        os.replace(temporary_name, env_path)
        os.chmod(env_path, 0o600)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)
    print("Database settings saved to backend/.env with owner-only permissions.")


if __name__ == "__main__":
    main()
