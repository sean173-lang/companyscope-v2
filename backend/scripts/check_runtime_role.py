"""Check the configured runtime login's least-privilege PostgreSQL posture."""

from sqlalchemy.exc import SQLAlchemyError

from app.db.security import runtime_role_is_safe
from app.db.session import get_engine


def main() -> None:
    engine = get_engine()
    if engine is None:
        raise SystemExit("Runtime database is not configured.")
    try:
        with engine.connect() as connection:
            is_safe = runtime_role_is_safe(connection)
    except SQLAlchemyError:
        raise SystemExit("Runtime role check failed; connection details were suppressed.") from None
    if not is_safe:
        raise SystemExit(
            "Runtime role is unsafe: no superuser, RLS bypass, or application table ownership."
        )
    print("Runtime role check passed: non-superuser, no privileged memberships or table ownership.")


if __name__ == "__main__":
    main()
