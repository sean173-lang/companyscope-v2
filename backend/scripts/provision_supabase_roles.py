"""Provision the two CompanyScope database roles on the explicitly confirmed Supabase project.

The default invocation is read-only. Applying changes requires --apply and a terminal
confirmation. Application schema objects are created only by the Alembic migration.
"""

from __future__ import annotations

import argparse
import getpass
import os
import pty
import re
import secrets
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import time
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
    role_privileges: dict[str, tuple[bool, bool, bool]]

    @property
    def role_attributes_match(self) -> bool:
        expected_safe_flags = (
            "rolsuper",
            "rolbypassrls",
            "rolcreatedb",
            "rolcreaterole",
            "rolreplication",
        )
        for role in self.existing_roles.values():
            if (
                any(role.get(flag, True) for flag in expected_safe_flags)
                or not role.get("rolcanlogin", False)
                or role.get("rolinherit", True)
                or role.get("memberships", ())
                or role.get("owns_public_table", False)
            ):
                return False
        return True

    @property
    def permissions_match(self) -> bool:
        return all(
            self.role_privileges.get(role) == expected
            for role, expected in (
                (RUNTIME_ROLE, (True, True, False)),
                (MIGRATION_ROLE, (True, True, True)),
            )
            if role in self.existing_roles
        )

    @property
    def permissions_safe(self) -> bool:
        return not self.role_privileges.get(RUNTIME_ROLE, (False, False, False))[2]

    @property
    def configuration_complete(self) -> bool:
        return (
            set(self.existing_roles) == {RUNTIME_ROLE, MIGRATION_ROLE}
            and self.role_attributes_match
            and self.permissions_safe
            and self.permissions_match
        )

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
            and self.role_attributes_match
            and self.permissions_safe
        )


@dataclass(frozen=True)
class ProcessOutcome:
    succeeded: bool
    diagnostic: str | None = None
    exit_code: int | None = None

    def __bool__(self) -> bool:
        return self.succeeded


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
                   ) AS memberships,
                   rolreplication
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
                "rolreplication": row[8],
                "owns_public_table": row[6],
                "memberships": tuple(row[7] or ()),
            }

    role_privileges = {
        role_name: tuple(
            connection.execute(
                """
                SELECT has_database_privilege(%s, current_database(), 'CONNECT'),
                       has_schema_privilege(%s, 'public', 'USAGE'),
                       has_schema_privilege(%s, 'public', 'CREATE')
                """,
                (role_name, role_name, role_name),
            ).fetchone()
        )
        for role_name in existing_roles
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
        role_privileges=role_privileges,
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
    if not state.role_attributes_match or not state.permissions_safe:
        raise RuntimeError("Existing role attributes or privileges are unsafe; refusing DDL")

    for role_name in (MIGRATION_ROLE, RUNTIME_ROLE):
        identifier = sql.Identifier(role_name)
        if role_name not in state.existing_roles:
            connection.execute(
                sql.SQL(
                    "CREATE ROLE {} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB "
                    "NOCREATEROLE NOBYPASSRLS NOREPLICATION"
                ).format(identifier)
            )

    if state.configuration_complete:
        return

    for role_name in (MIGRATION_ROLE, RUNTIME_ROLE):
        if role_name not in state.existing_roles or not state.role_privileges.get(
            role_name, (False, False, False)
        )[0]:
            connection.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                    sql.Identifier("postgres"), sql.Identifier(role_name)
                )
            )

        privileges = state.role_privileges.get(role_name, (False, False, False))
        if role_name not in state.existing_roles or not privileges[1]:
            connection.execute(
                sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(role_name))
            )
        if role_name == MIGRATION_ROLE and (
            role_name not in state.existing_roles or not privileges[2]
        ):
            connection.execute(
                sql.SQL("GRANT CREATE ON SCHEMA public TO {}").format(sql.Identifier(role_name))
            )
        if role_name == RUNTIME_ROLE and privileges[2]:
            connection.execute(
                sql.SQL("REVOKE CREATE ON SCHEMA public FROM {}").format(
                    sql.Identifier(role_name)
                )
            )


def _pgpass_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:")


def _wait_for_psql_prompt(
    master_fd: int,
    process: subprocess.Popen,
    prompt: bytes,
    transcript: bytearray,
    *,
    timeout: float = 20,
) -> bool:
    start = len(transcript)
    deadline = time.monotonic() + timeout
    while prompt not in transcript[start:]:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        ready, _, _ = select.select([master_fd], [], [], min(0.25, remaining))
        if not ready:
            if process.poll() is not None:
                return False
            continue
        try:
            chunk = os.read(master_fd, 4096)
        except OSError:
            return False
        if not chunk:
            return False
        transcript.extend(chunk)
        if len(transcript) > 32_768:
            trim = len(transcript) - 32_768
            del transcript[:trim]
            start = max(0, start - trim)
    return True


def _psql_diagnostic(output: bytes, secret_values: tuple[str, ...]) -> str:
    text = output.decode("utf-8", errors="replace")
    for secret in secret_values:
        if secret:
            text = text.replace(secret, "[redacted]")
    text = re.sub(r"(?i)(password\s*(?:=|:)\s*)[^\s,;]+", r"\1[redacted]", text)
    text = re.sub(r"(?i)(bearer\s+)[^\s]+", r"\1[redacted]", text)
    text = re.sub(r"postgres(?:ql)?(?:\+\w+)?://[^\s]+", "[database-url]", text)
    diagnostic_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("psql:", "ERROR:", "FATAL:", "WARNING:", "DETAIL:", "HINT:")):
            diagnostic_lines.append(stripped[:400])
    if diagnostic_lines:
        return "; ".join(diagnostic_lines[-4:])
    return "psql did not complete both interactive password prompts"


def _safe_pg_diagnostic(error: psycopg.Error, secret_values: tuple[str, ...]) -> str:
    diagnostic = str(error)
    for secret in secret_values:
        if secret:
            diagnostic = diagnostic.replace(secret, "[redacted]")
    diagnostic = re.sub(r"(?i)(password\s*(?:=|:)\s*)[^\s,;]+", r"\1[redacted]", diagnostic)
    diagnostic = re.sub(r"(?i)(bearer\s+)[^\s]+", r"\1[redacted]", diagnostic)
    diagnostic = re.sub(r"postgres(?:ql)?(?:\+\w+)?://[^\s]+", "[database-url]", diagnostic)
    diagnostic = diagnostic.replace("\n", " ").replace("\r", " ")
    sqlstate = getattr(error, "sqlstate", None)
    prefix = f"SQLSTATE {sqlstate}: " if sqlstate else f"{type(error).__name__}: "
    return f"{prefix}{diagnostic[:300]}"


def set_passwords_with_psql(
    target: Target,
    admin_password: str,
    runtime_password: str,
    migration_password: str,
    psql_path: str,
) -> ProcessOutcome:
    master_fd: int | None = None
    slave_fd: int | None = None
    process: subprocess.Popen | None = None
    passfile: Path | None = None
    transcript = bytearray()
    try:
        descriptor, passfile_name = tempfile.mkstemp(prefix="companyscope-pgpass-")
        passfile = Path(passfile_name)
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
                "LC_ALL": "C",
                "LANG": "C",
            }
        )
        master_fd, slave_fd = pty.openpty()
        terminal_state = termios.tcgetattr(slave_fd)
        terminal_state[3] &= ~termios.ECHO
        termios.tcsetattr(slave_fd, termios.TCSANOW, terminal_state)
        process = subprocess.Popen(
            [psql_path, "-X", "-q", "-w", "-v", "ON_ERROR_STOP=1"],
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            env=psql_environment,
            close_fds=True,
        )
        os.close(slave_fd)
        slave_fd = None

        new_password_prompt = f'Enter new password for user "{RUNTIME_ROLE}":'.encode()
        confirm_prompt = b"Enter it again:"
        os.write(master_fd, f"\\password {RUNTIME_ROLE}\n".encode())
        if not _wait_for_psql_prompt(master_fd, process, new_password_prompt, transcript):
            raise TimeoutError("runtime password prompt did not appear")
        os.write(master_fd, runtime_password.encode("utf-8") + b"\n")
        if not _wait_for_psql_prompt(master_fd, process, confirm_prompt, transcript):
            raise TimeoutError("runtime password confirmation prompt did not appear")
        os.write(master_fd, runtime_password.encode("utf-8") + b"\n")

        migration_prompt = f'Enter new password for user "{MIGRATION_ROLE}":'.encode()
        os.write(master_fd, f"\\password {MIGRATION_ROLE}\n".encode())
        if not _wait_for_psql_prompt(master_fd, process, migration_prompt, transcript):
            raise TimeoutError("migration password prompt did not appear")
        os.write(master_fd, migration_password.encode("utf-8") + b"\n")
        if not _wait_for_psql_prompt(master_fd, process, confirm_prompt, transcript):
            raise TimeoutError("migration password confirmation prompt did not appear")
        os.write(master_fd, migration_password.encode("utf-8") + b"\n")
        os.write(master_fd, b"\\q\n")
        exit_code = process.wait(timeout=15)
        if exit_code != 0:
            return ProcessOutcome(
                False,
                _psql_diagnostic(
                    bytes(transcript), (admin_password, runtime_password, migration_password)
                ),
                exit_code,
            )
        return ProcessOutcome(True, exit_code=exit_code)
    except (OSError, subprocess.SubprocessError, TimeoutError) as exc:
        diagnostic = _psql_diagnostic(
            bytes(transcript), (admin_password, runtime_password, migration_password)
        )
        if isinstance(exc, TimeoutError):
            diagnostic = f"password prompt timed out; {diagnostic}"
        elif not transcript:
            diagnostic = f"could not start psql ({type(exc).__name__})"
        return ProcessOutcome(False, diagnostic, process.poll() if process else None)
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
        for descriptor in (master_fd, slave_fd):
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
        if passfile is not None:
            try:
                passfile.unlink(missing_ok=True)
            except OSError:
                pass


def verify_runtime_login(target: Target, password: str) -> tuple[bool, str | None]:
    try:
        with psycopg.connect(**connect_kwargs(target, password, user=target.runtime_login)) as conn:
            safe = conn.execute(RUNTIME_ROLE_IS_SAFE_SQL).fetchone()
            if safe is not None and safe[0] is True:
                return True, None
            return False, "connection succeeded but runtime least-privilege checks failed"
    except psycopg.Error as exc:
        return False, _safe_pg_diagnostic(exc, (password,))


def verify_migration_login(target: Target, password: str) -> tuple[bool, str | None]:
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
            if row is not None and all(row):
                return True, None
            return False, "connection succeeded but migration schema privileges failed verification"
    except psycopg.Error as exc:
        return False, _safe_pg_diagnostic(exc, (password,))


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
    except psycopg.Error as exc:
        raise SystemExit(
            f"Supabase connection failed: {_safe_pg_diagnostic(exc, (admin_password,))}"
        ) from None

    with connection:
        try:
            state = inspect_target(connection)
        except psycopg.Error as exc:
            raise SystemExit(
                f"Supabase preflight failed: {_safe_pg_diagnostic(exc, (admin_password,))}"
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
        except psycopg.Error as exc:
            raise SystemExit(
                "Role provisioning failed and the transaction was rolled back: "
                f"{_safe_pg_diagnostic(exc, (admin_password,))}"
            ) from None

    psql_path = shutil.which("psql")
    password_result = (
        ProcessOutcome(False, "psql is not available")
        if psql_path is None
        else set_passwords_with_psql(
            target,
            admin_password,
            runtime_password,
            migration_password,
            psql_path,
        )
    )
    if not password_result:
        diagnostic = password_result.diagnostic or "psql did not complete successfully"
        raise SystemExit(
            f"Password setup failed: {diagnostic}. "
            "No new credentials were written locally; rerun to resume safely."
        )
    runtime_verified, runtime_diagnostic = verify_runtime_login(target, runtime_password)
    if not runtime_verified:
        raise SystemExit(
            "Runtime login verification failed: "
            f"{runtime_diagnostic or 'unspecified failure'}. "
            "No connection settings were written locally."
        )
    migration_verified, migration_diagnostic = verify_migration_login(target, migration_password)
    if not migration_verified:
        raise SystemExit(
            "Migration login verification failed: "
            f"{migration_diagnostic or 'unspecified failure'}. "
            "No connection settings were written locally."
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
