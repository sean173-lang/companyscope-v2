"""Runtime database-role posture checks with no sensitive values in output."""

from sqlalchemy import Connection, text

RUNTIME_ROLE_IS_SAFE = text(
    """
    SELECT NOT (
        r.rolsuper
        OR r.rolbypassrls
        OR EXISTS (
            SELECT 1
            FROM pg_roles AS privileged
            WHERE privileged.oid <> r.oid
              AND (privileged.rolsuper OR privileged.rolbypassrls)
              AND pg_has_role(r.oid, privileged.oid, 'MEMBER')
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
)


def runtime_role_is_safe(connection: Connection) -> bool:
    """Return false unless the login and its role memberships are non-privileged."""
    return connection.execute(RUNTIME_ROLE_IS_SAFE).scalar_one_or_none() is True
