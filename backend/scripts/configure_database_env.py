"""Interactively write local database DSNs without echoing passwords."""

from __future__ import annotations

import getpass
import os
from pathlib import Path

from app.core.database_env import write_database_env


def ask(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip() or (default or "")
    if "\n" in value or "\r" in value:
        raise SystemExit("Values must be a single line.")
    return value


def main() -> None:
    if not os.isatty(0):
        raise SystemExit("Run this setup helper in a private interactive terminal.")

    backend_dir = Path(__file__).resolve().parents[1]
    host = ask("Database host")
    port = int(ask("Database port", "5432"))
    database = ask("Database name", "postgres")
    sslrootcert = ask("Absolute path to database CA certificate")
    app_user = ask("Least-privilege runtime login", "companyscope_app")
    app_password = getpass.getpass("Runtime database password (hidden): ")
    migration_user = ask("Privileged migration login", "companyscope_migrator")
    migration_password = getpass.getpass("Migration database password (hidden): ")

    try:
        certificate_path = Path(sslrootcert).expanduser().resolve(strict=True)
        if not certificate_path.is_file():
            raise ValueError
        write_database_env(
            backend_dir,
            host=host,
            port=port,
            database=database,
            runtime_username=app_user,
            runtime_password=app_password,
            migration_username=migration_user,
            migration_password=migration_password,
            sslrootcert=certificate_path,
        )
    except Exception:
        raise SystemExit(
            "Could not securely update backend/.env; no settings were reported."
        ) from None
    print("Database settings saved to backend/.env with owner-only permissions.")


if __name__ == "__main__":
    main()
