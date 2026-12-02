"""`make sf-ping`: sign in to Snowflake through the named connection and say who and where we are.

Prints six lines to the terminal: user, role, warehouse, database, schema and the sign-in method
(`programmatic access token`, `key pair`, `mfa passcode`, or the connector's own name for anything
else). Run it with input closed (`make sf-ping < /dev/null`), so a sign-in prompt fails instead of
waiting. It never prints a secret; committed reports replace user, role and warehouse with `<set>`.

The method comes from the connection's `authenticator` setting, read through the connector's own
config reader; no other setting is read or printed.
"""

from __future__ import annotations

import re
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gates"))
from sfconn import connect, connection_name  # noqa: E402

METHODS = {
    "PROGRAMMATIC_ACCESS_TOKEN": "programmatic access token",
    "SNOWFLAKE_JWT": "key pair",
    "USERNAME_PASSWORD_MFA": "mfa passcode",
}
HOST = re.compile(r"[A-Za-z0-9_.-]+\.snowflakecomputing\.(com|cn)", re.IGNORECASE)


def method(name: str) -> str:
    from snowflake.connector.config_manager import CONFIG_MANAGER

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = str(CONFIG_MANAGER["connections"][name].get("authenticator", "snowflake"))
    return METHODS.get(raw.upper(), raw.lower())


def masked(exc: Exception) -> str:
    """The error type and message, with the account host, URL query strings (which carry the
    role and warehouse) and quoted names (Snowflake quotes role and object names) masked."""
    text = HOST.sub("<account>", str(exc).replace("\n", " "))
    text = re.sub(r"\?\S*", "?<masked>", text)
    text = re.sub(r"'[^']*'", "'<masked>'", text)
    return f"{type(exc).__name__}: {text[:300]}"


def main() -> int:
    name = connection_name()
    try:  # sign-in, the query and closing all print a masked line on failure, never a traceback
        with connect() as conn:
            user, role, warehouse, database, schema = (
                conn.cursor()
                .execute(
                    "select current_user(), current_role(), current_warehouse(), "
                    "current_database(), current_schema()"
                )
                .fetchone()
            )
    except Exception as exc:
        print(f"sign-in failed: {masked(exc)}")
        return 1
    print(f"user: {user}")
    print(f"role: {role}")
    print(f"warehouse: {warehouse}")
    print(f"database: {database}")
    print(f"schema: {schema}")
    print(f"method: {method(name)}")
    return 0 if database and schema and warehouse else 1


if __name__ == "__main__":
    sys.exit(main())
