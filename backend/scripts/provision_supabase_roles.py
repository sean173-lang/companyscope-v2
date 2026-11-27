"""Provision the two CompanyScope database roles on the explicitly confirmed Supabase project.

The default invocation is read-only. Applying changes requires --apply and a terminal
confirmation. Application schema objects are created only by the Alembic migration.
"""

from __future__ import annotations

import argparse
import getpass
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql

from app.core.database_env import write_database_env
from app.db.security import RUNTIME_ROLE_IS_SAFE_SQL

PROJECT_NAME = "companyscope-v2"
PROJECT_REF = "yyltvqmkupinvvbhgtsy"
RUNTIME_ROLE = "companyscope_app"
MIGRATION_ROLE = "companyscope_migrator"
APP_TABLES = (
    "workspaces",
    "workspace_members",
    "companies",
    "company_snapshots",
    "research_runs",
    "sources",
    "findings",
    "finding_sources",
    "reports",
    "report_findings",
    "corporate_changes",
    "watchlists",
    "watchlist_companies",
    "api_usage",
    "audit_logs",
)


@dataclass(frozen=True)
class Target:
    mode: str
    host: str
    port: int
    database: str
    admin_user: str
    ca_file: Path

    @property
    def runtime_login(self) -> str:
        return self._login_name(RUNTIME_ROLE)

    @property
    def migration_login(self) -> str:
        return self._login_name(MIGRATION_ROLE)

    def _login_name(self, role: str) -> str:
        if self.mode == "session-pooler":
            return f"{role}.{PROJECT_REF}"
        return role


@dataclass(frozen=True)
class Inspection:
    server_major: int
    current_database: str
    current_user: str
    admin_is_superuser: bool
    admin_can_create_roles: bool
    auth_uid_exists: bool
    public_create_is_public: bool
    application_tables: tuple[str, ...]
    existing_roles: dict[str, dict[str, Any]]

    @property
    def ready(self) -> bool:
        return (
            self.server_major == 17
            and self.current_database == "postgres"
            and not self.admin_is_superuser
            and self.admin_can_create_roles
            and self.auth_uid_exists
            and not self.public_create_is_public
            and not self.application_tables
            and self.current_user in {"postgres", f"postgres.{PROJECT_REF}"}
            and all(
                not role["rolsuper"] and not role["rolbypassrls"]
                for role in self.existing_roles.values()
            )
            and not self.existing_roles.get(RUNTIME_ROLE, {}).get("owns_public_table", False)
        )


def ask(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip() or (default or "")
    if "\n" in value or "\r" in value:
        raise SystemExit("Values must be a single line.")
    return value


def collect_target() -> Target:
    entered_ref = ask("Supabase project reference", PROJECT_REF)
    if entered_ref != PROJECT_REF:
        raise SystemExit("This provisioning helper is restricted to the configured project.")

    mode = ask("Connection mode: direct or session-pooler", "direct").lower()
    if mode not in {"direct", "session-pooler"}:
        raise SystemExit(
            "Choose direct or session-pooler; transaction pooling is not supported here."
        )

    host = ask("Database host copied from the Supabase Connect panel").lower().rstrip(".")
    if mode == "direct" and host != f"db.{PROJECT_REF}.supabase.co":
        raise SystemExit("The direct endpoint does not match the configured Supabase project.")
    if mode == "session-pooler" and not host.endswith(".pooler.supabase.com"):
        raise SystemExit("Use the shared session-pooler host copied from Supabase Connect.")

    try:
        port = int(ask("Database port", "5432"))
    except ValueError:
        raise SystemExit("Database port must be a number.") from None
    if not 1 <= port <= 65535:
        raise SystemExit("Database port is outside the valid range.")

    database = ask("Database name", "postgres")
    if database != "postgres":
        raise SystemExit("The Supabase project database must be postgres.")
    admin_user = "postgres" if mode == "direct" else f"postgres.{PROJECT_REF}"

    ca_value = ask("Absolute path to the Supabase project CA certificate")
    try:
        ca_file = Path(ca_value).expanduser().resolve(strict=True)
    except (OSError, RuntimeError):
        raise SystemExit(
            "CA certificate file could not be opened; no remote changes were made."
        ) from None
    if not ca_file.is_file() or not os.access(ca_file, os.R_OK):
        raise SystemExit("CA certificate file is not readable; no remote changes were made.")
    repository_root = Path(__file__).resolve().parents[2]
    if ca_file.is_relative_to(repository_root):
        raise SystemExit(
            "Store the CA certificate outside the repository; no remote changes were made."
        )
    return Target(mode, host, port, database, admin_user, ca_file)


def connect_kwargs(target: Target, password: str, *, user: str | None = None) -> dict[str, Any]:
    return {
        "host": target.host,
        "port": target.port,
        "dbname": target.database,
        "user": user or target.admin_user,
        "password": password,
        "sslmode": "verify-full",
        "sslrootcert": str(target.ca_file),
        "connect_timeout": 8,
        "application_name": "companyscope-role-provisioner",
    }


def inspect_target(connection: psycopg.Connection) -> Inspection:
    server = connection.execute(
        """
        SELECT current_database(), current_user,
               current_setting('server_version_num')::integer / 10000,
               r.rolsuper, r.rolcreaterole,
               to_regprocedure('auth.uid()') IS NOT NULL
        FROM pg_roles AS r
        WHERE r.rolname = current_user
        """
    ).fetchone()
    if server is None:
        raise RuntimeError("Could not identify the administrative database role")

    app_tables = connection.execute(
        """
        SELECT tablename FROM pg_tables
        WHERE schemaname = 'public' AND tablename = ANY(%s)
        ORDER BY tablename
        """,
        (list((*APP_TABLES, "alembic_version")),),
    ).fetchall()
    public_create_is_public = connection.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM pg_namespace AS namespace
            CROSS JOIN LATERAL aclexplode(
                COALESCE(namespace.nspacl, acldefault('n', namespace.nspowner))
            ) AS acl_item
            WHERE namespace.nspname = 'public'
              AND acl_item.grantee = 0
              AND acl_item.privilege_type = 'CREATE'
        )
        """
    ).fetchone()[0]

    existing_roles: dict[str, dict[str, Any]] = {}
    for role_name in (RUNTIME_ROLE, MIGRATION_ROLE):
        row = connection.execute(
            """
            SELECT rolsuper, rolbypassrls, rolcreatedb, rolcreaterole, rolinherit,
                   rolcanlogin,
                   EXISTS (
                       SELECT 1 FROM pg_class AS rel
                       JOIN pg_namespace AS nsp ON nsp.oid = rel.relnamespace
                       WHERE nsp.nspname = 'public'
                         AND rel.relkind IN ('r', 'p')
                         AND rel.relowner = r.oid
                   ) AS owns_public_table,
                   ARRAY(
                       SELECT granted.rolname
                       FROM pg_auth_members AS membership
                       JOIN pg_roles AS granted ON granted.oid = membership.roleid
                       WHERE membership.member = r.oid
                   ) AS memberships
            FROM pg_roles AS r
            WHERE r.rolname = %s
            """,
            (role_name,),
        ).fetchone()
        if row is not None:
            existing_roles[role_name] = {
                "rolsuper": row[0],
                "rolbypassrls": row[1],
                "rolcreatedb": row[2],
                "rolcreaterole": row[3],
                "rolinherit": row[4],
                "rolcanlogin": row[5],
                "owns_public_table": row[6],
                "memberships": tuple(row[7] or ()),
            }

    return Inspection(
        current_database=server[0],
        current_user=server[1],
        server_major=server[2],
        admin_is_superuser=server[3],
        admin_can_create_roles=server[4],
        auth_uid_exists=server[5],
        public_create_is_public=public_create_is_public,
        application_tables=tuple(row[0] for row in app_tables),
        existing_roles=existing_roles,
    )


def show_plan(target: Target, state: Inspection) -> None:
    print("\nSupabase target (no credentials shown)")
    print(f"  Project: {PROJECT_NAME} ({PROJECT_REF})")
    print(f"  Endpoint: {target.host}:{target.port} / {target.database}")
    print(f"  Mode: {target.mode}; TLS: verify-full")
    print(f"  Administrative login: {target.admin_user}")
    print("\nRole plan")
    print(f"  {MIGRATION_ROLE}: LOGIN, NOINHERIT, no elevated flags; public USAGE + CREATE")
    print(f"  {RUNTIME_ROLE}: LOGIN, NOINHERIT, no elevated flags; public USAGE only")
    print("  Both roles: CONNECT on postgres; remove inherited role memberships.")
    print("  Runtime: no CREATE, table ownership, superuser, or BYPASSRLS privileges.")
    print("\nApplication table grants, RLS policies, and schema objects remain Alembic-managed.")
    print(f"PostgreSQL major version: {state.server_major}")
    admin_can_create_roles = "yes" if state.admin_can_create_roles else "no"
    print(f"Administrative login can create roles: {admin_can_create_roles}")
    print(f"Administrative login is superuser: {'yes' if state.admin_is_superuser else 'no'}")
    print(f"Supabase Auth auth.uid(): {'present' if state.auth_uid_exists else 'missing'}")
    print(f"CompanyScope tables already present: {len(state.application_tables)}")
    print(
        "Public schema grants CREATE to PUBLIC: "
        f"{'yes' if state.public_create_is_public else 'no'}"
    )
    for role_name in (RUNTIME_ROLE, MIGRATION_ROLE):
        state_text = "exists" if role_name in state.existing_roles else "will be created"
        print(f"  {role_name}: {state_text}")


def provision_roles(connection: psycopg.Connection, state: Inspection) -> None:
    for role_name in (MIGRATION_ROLE, RUNTIME_ROLE):
        identifier = sql.Identifier(role_name)
        if role_name not in state.existing_roles:
            connection.execute(
                sql.SQL(
                    "CREATE ROLE {} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB "
                    "NOCREATEROLE NOBYPASSRLS NOREPLICATION"
                ).format(identifier)
            )
        else:
            connection.execute(
                sql.SQL(
                    "ALTER ROLE {} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB "
                    "NOCREATEROLE NOBYPASSRLS NOREPLICATION"
                ).format(identifier)
            )

        memberships = connection.execute(
            """
            SELECT granted.rolname
            FROM pg_auth_members AS membership
            JOIN pg_roles AS member ON member.oid = membership.member
            JOIN pg_roles AS granted ON granted.oid = membership.roleid
            WHERE member.rolname = %s
            """,
            (role_name,),
        ).fetchall()
        for (granted_role,) in memberships:
            connection.execute(
                sql.SQL("REVOKE {} FROM {}").format(
                    sql.Identifier(granted_role), identifier
                )
            )

    connection.execute(
        sql.SQL("GRANT CONNECT ON DATABASE {} TO {}, {}").format(
            sql.Identifier("postgres"),
            sql.Identifier(MIGRATION_ROLE),
            sql.Identifier(RUNTIME_ROLE),
        )
    )
    connection.execute(
        sql.SQL("GRANT USAGE, CREATE ON SCHEMA public TO {}").format(
            sql.Identifier(MIGRATION_ROLE)
        )
    )
    connection.execute(
        sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(RUNTIME_ROLE))
    )
    connection.execute(
        sql.SQL("REVOKE CREATE ON SCHEMA public FROM {}").format(sql.Identifier(RUNTIME_ROLE))
    )


def _pgpass_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:")


def set_passwords_with_psql(
    target: Target,
    admin_password: str,
    runtime_password: str,
    migration_password: str,
    psql_path: str,
) -> bool:
    descriptor, passfile_name = tempfile.mkstemp(prefix="companyscope-pgpass-")
    passfile = Path(passfile_name)
    completed = False
    try:
        os.fchmod(descriptor, 0o600)
        passfile_content = ":".join(
            _pgpass_escape(value)
            for value in (
                target.host,
                str(target.port),
                target.database,
                target.admin_user,
                admin_password,
            )
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as private_file:
            private_file.write(passfile_content + "\n")

        psql_environment = os.environ.copy()
        for key in tuple(psql_environment):
            if key.startswith("PG"):
                psql_environment.pop(key, None)
        psql_environment.update(
            {
                "PGHOST": target.host,
                "PGPORT": str(target.port),
                "PGDATABASE": target.database,
                "PGUSER": target.admin_user,
                "PGSSLMODE": "verify-full",
                "PGSSLROOTCERT": str(target.ca_file),
                "PGPASSFILE": str(passfile),
                "PGCONNECT_TIMEOUT": "8",
            }
        )
        private_input = (
            f"\\password {RUNTIME_ROLE}\n"
            f"{runtime_password}\n{runtime_password}\n"
            f"\\password {MIGRATION_ROLE}\n"
            f"{migration_password}\n{migration_password}\n"
        )
        try:
            result = subprocess.run(
                [psql_path, "-X", "-q", "-w", "-v", "ON_ERROR_STOP=1"],
                input=private_input,
                capture_output=True,
                text=True,
                env=psql_environment,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        completed = result.returncode == 0
    finally:
        try:
            passfile.unlink(missing_ok=True)
        except OSError:
            completed = False
    return completed


def verify_runtime_login(target: Target, password: str) -> bool:
    try:
        with psycopg.connect(**connect_kwargs(target, password, user=target.runtime_login)) as conn:
            safe = conn.execute(RUNTIME_ROLE_IS_SAFE_SQL).fetchone()
            return safe is not None and safe[0] is True
    except psycopg.Error:
        return False


def verify_migration_login(target: Target, password: str) -> bool:
    try:
        with psycopg.connect(
            **connect_kwargs(target, password, user=target.migration_login)
        ) as conn:
            row = conn.execute(
                """
                SELECT current_user = %s,
                       has_schema_privilege(current_user, 'public', 'USAGE'),
                       has_schema_privilege(current_user, 'public', 'CREATE'),
                       NOT (SELECT rolsuper OR rolbypassrls OR rolcreatedb
                                   OR rolcreaterole OR rolreplication OR rolinherit
                            FROM pg_roles WHERE rolname = current_user)
                       AND NOT EXISTS (
                           SELECT 1 FROM pg_auth_members AS membership
                           JOIN pg_roles AS member_role ON member_role.oid = membership.member
                           WHERE member_role.rolname = current_user
                       )
                """,
                (MIGRATION_ROLE,),
            ).fetchone()
            return row is not None and all(row)
    except psycopg.Error:
        return False


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="inspect and print the plan only")
    mode.add_argument("--apply", action="store_true", help="apply the confirmed role setup")
    return parser


def main() -> int:
    args = make_parser().parse_args()
    dry_run = not args.apply
    if not sys.stdin.isatty():
        raise SystemExit("Run this helper in a private interactive terminal.")
    if args.apply and not shutil.which("psql"):
        raise SystemExit("The PostgreSQL psql client is required; no remote changes were made.")

    target = collect_target()
    admin_password = getpass.getpass("Supabase administrative database password (hidden): ")
    try:
        connection = psycopg.connect(**connect_kwargs(target, admin_password))
    except psycopg.Error:
        raise SystemExit(
            "Supabase connection failed; connection details were suppressed."
        ) from None

    with connection:
        try:
            state = inspect_target(connection)
        except psycopg.Error:
            raise SystemExit(
                "Supabase preflight failed; database details were suppressed."
            ) from None

        show_plan(target, state)
        if not state.ready:
            raise SystemExit(
                "Preflight requirements did not pass; no role changes were made. "
                "Review target, PostgreSQL 17, auth.uid(), privileges, and empty schema."
            )
        if dry_run:
            print("\nDry run complete. No remote or local changes were made.")
            return 0

        print(
            "\nApply will create or normalize only the two roles and their database/schema grants, "
            "set separate passwords, and update backend/.env. "
            "It will not create tables or run Alembic."
        )
        confirmation = input(f"Type APPLY {PROJECT_REF} to continue: ").strip()
        if confirmation != f"APPLY {PROJECT_REF}":
            print("Confirmation did not match. No changes were made.")
            return 2

        runtime_password = secrets.token_urlsafe(32)
        migration_password = secrets.token_urlsafe(32)
        if runtime_password == migration_password:
            raise SystemExit("Password generation failed; no role changes were made.")
        try:
            connection.commit()
            with connection.transaction():
                provision_roles(connection, state)
        except psycopg.Error:
            raise SystemExit(
                "Role provisioning failed and the database transaction was rolled back."
            ) from None

    psql_path = shutil.which("psql")
    if psql_path is None or not set_passwords_with_psql(
        target,
        admin_password,
        runtime_password,
        migration_password,
        psql_path,
    ):
        raise SystemExit(
            "Password setup failed. No credentials were written locally; "
            "rerun after checking psql access."
        )
    if not verify_runtime_login(target, runtime_password):
        raise SystemExit(
            "Runtime login verification failed. No connection settings were written locally."
        )
    if not verify_migration_login(target, migration_password):
        raise SystemExit(
            "Migration login verification failed. No connection settings were written locally."
        )

    backend_dir = Path(__file__).resolve().parents[1]
    try:
        write_database_env(
            backend_dir,
            host=target.host,
            port=target.port,
            database=target.database,
            runtime_username=target.runtime_login,
            runtime_password=runtime_password,
            migration_username=target.migration_login,
            migration_password=migration_password,
            sslrootcert=target.ca_file,
        )
    except Exception:
        raise SystemExit(
            "Role setup completed but local environment writing failed. "
            "Rerun this helper to rotate passwords and save the connection settings."
        ) from None

    print("\nRole provisioning and TLS connection checks passed. backend/.env was secured (0600).")
    print("No application tables were created and no Alembic migration was run.")
    print("Next: run the documented Alembic migration and runtime permission checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
