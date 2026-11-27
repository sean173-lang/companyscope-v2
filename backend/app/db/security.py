"""Runtime database-role posture checks with no sensitive values in output."""

from sqlalchemy import Connection, text

RUNTIME_ROLE_IS_SAFE_SQL = """
    SELECT NOT (
        r.rolsuper
        OR r.rolbypassrls
        OR r.rolcreatedb
        OR r.rolcreaterole
        OR r.rolreplication
        OR r.rolinherit
        OR has_schema_privilege(r.oid, 'public', 'CREATE')
        OR EXISTS (
            SELECT 1 FROM pg_auth_members AS membership WHERE membership.member = r.oid
        )
        OR EXISTS (
            SELECT 1
            FROM pg_class AS rel
            JOIN pg_namespace AS ns ON ns.oid = rel.relnamespace
            WHERE ns.nspname = 'public'
              AND rel.relkind IN ('r', 'p')
              AND pg_has_role(r.oid, rel.relowner, 'MEMBER')
        )
    )
    FROM pg_roles AS r
    WHERE r.rolname = current_user
    """
RUNTIME_ROLE_IS_SAFE = text(RUNTIME_ROLE_IS_SAFE_SQL)


def runtime_role_is_safe(connection: Connection) -> bool:
    """Return false unless the login and its role memberships are non-privileged."""
    return connection.execute(RUNTIME_ROLE_IS_SAFE).scalar_one_or_none() is True
