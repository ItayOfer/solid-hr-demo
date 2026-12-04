"""Warehouse access: a Snowflake session with fixed settings, or DuckDB over CSV files.

- `connect(connection_name, database, schema)` opens Snowflake through a named connection in the
  user's own connections file (never read here), with the session settings in
  `SESSION_PARAMETERS`, and refuses a session that lands anywhere else.
- `DuckDB(dirs)` loads every CSV in each folder as a table named after the file, for tests and CI.
- `execute(backend, sql, limit, timeout)` runs one statement and returns `(columns, rows)`.

Nothing here checks the SQL: the caller runs `guard.check` first. Nothing here prints a setting
or a credential, and anything the connector prints while signing in goes to stderr, because the
server speaks MCP on stdout.
"""

from __future__ import annotations

import contextlib
import os
import sys
import threading
import warnings
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

STATEMENT_TIMEOUT_SECONDS = 60
DEFAULT_LIMIT = 1000

SESSION_PARAMETERS: dict[str, Any] = {
    "QUERY_TAG": "semantic_mcp",
    "WEEK_START": 1,
    "STATEMENT_TIMEOUT_IN_SECONDS": STATEMENT_TIMEOUT_SECONDS,
    "MULTI_STATEMENT_COUNT": 1,
}

# Error numbers from 250000 up come from the connector itself (network, retries, sign-in), and
# their text can name the account's host.
CLIENT_ERRNO_START = 250000
ERROR_TEXT_MAX = 300

# Snowflake error numbers for a statement stopped by its timeout or cancelled.
TIMEOUT_ERRNOS = frozenset({604, 630})


class WarehouseError(Exception):
    """The warehouse could not be reached, or refused or failed a statement."""


class TooManyRows(WarehouseError):
    """The result has more rows than the limit allows."""


class Timeout(WarehouseError):
    """The statement ran past its timeout and was stopped."""


class Snowflake:
    """A checked Snowflake session. Use `execute(backend, …)`; call `close()` when done."""

    def __init__(self, connection: Any) -> None:
        self.connection = connection

    def close(self) -> None:
        with contextlib.suppress(Exception):
            self.connection.close()


class DuckDB:
    """An in-memory DuckDB with every CSV in each folder as a table named after its file."""

    def __init__(self, dirs: Iterable[str | Path]) -> None:
        import duckdb

        self.connection = duckdb.connect()
        for folder in dirs:
            folder = Path(folder)
            if not folder.is_dir():
                raise WarehouseError(f"not a folder: {folder}")
            for path in sorted(folder.glob("*.csv")):
                name = '"' + path.stem.replace('"', '""') + '"'
                literal = "'" + str(path).replace("'", "''") + "'"
                self.connection.execute(
                    f"create table {name} as select * from read_csv({literal}, header = true)"
                )

    def close(self) -> None:
        with contextlib.suppress(Exception):
            self.connection.close()


@contextlib.contextmanager
def _stdout_to_stderr() -> Iterator[None]:
    """Send everything written to stdout, by Python or by native code, to stderr meanwhile.

    The caller must not write MCP messages to stdout while this is open.
    """
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.flush()
    try:
        saved = os.dup(1)
        os.dup2(2, 1)
    except OSError:
        saved = None
    try:
        with contextlib.redirect_stdout(sys.stderr):
            yield
    finally:
        with contextlib.suppress(Exception):
            sys.stderr.flush()
        if saved is not None:
            os.dup2(saved, 1)
            os.close(saved)


def connect(connection_name: str, database: str, schema: str) -> Snowflake:
    """A Snowflake session through the named connection, in `database`.`schema`.

    Sets `SESSION_PARAMETERS`, then runs `select current_database(), current_schema()` and
    refuses (closing the session) if they differ from the ones asked for.
    """
    import snowflake.connector

    try:
        with _stdout_to_stderr(), warnings.catch_warnings():
            # The connector's FutureWarnings print local file paths.
            warnings.simplefilter("ignore", FutureWarning)
            connection = snowflake.connector.connect(
                connection_name=connection_name,
                database=database,
                schema=schema,
                session_parameters=dict(SESSION_PARAMETERS),
            )
    except Exception as error:
        # The connector's own message can name the account; keep only its type and number.
        errno = getattr(error, "errno", None)
        detail = type(error).__name__ + (f" {errno}" if isinstance(errno, int) else "")
        raise WarehouseError(
            f"could not open the Snowflake connection {connection_name!r} ({detail})"
        ) from None

    try:
        cursor = connection.cursor()
        try:
            cursor.execute("select current_database(), current_schema()")
            row = cursor.fetchone()
        finally:
            with contextlib.suppress(Exception):
                cursor.close()
        where = tuple(str(v).upper() for v in row) if row else ()
        wanted = (database.upper(), schema.upper())
        if where != wanted:
            got = ".".join(where) if where else "no database or schema"
            raise WarehouseError(
                f"the session opened in {got}, not {wanted[0]}.{wanted[1]}; refused"
            )
    except BaseException:
        with contextlib.suppress(Exception):
            connection.close()
        raise
    return Snowflake(connection)


def execute(
    backend: Snowflake | DuckDB,
    sql: str,
    limit: int = DEFAULT_LIMIT,
    timeout: int = STATEMENT_TIMEOUT_SECONDS,
) -> tuple[list[str], list[tuple]]:
    """Run one statement and return `(columns, rows)`.

    Fetches at most `limit + 1` rows and raises `TooManyRows` if there are more than `limit`.
    Raises `Timeout` when the statement runs past `timeout` seconds. The timeout can only shorten
    the session's 60 seconds, never extend it.
    """
    if limit < 0:
        raise ValueError("limit must not be negative")
    seconds = max(1, min(int(timeout), STATEMENT_TIMEOUT_SECONDS))
    if isinstance(backend, DuckDB):
        columns, rows = _execute_duckdb(backend, sql, limit, seconds)
    elif isinstance(backend, Snowflake):
        columns, rows = _execute_snowflake(backend, sql, limit, seconds)
    else:
        raise TypeError(f"not a warehouse backend: {type(backend).__name__}")
    if len(rows) > limit:
        raise TooManyRows(f"the result has more than {limit} rows")
    return columns, rows


def _execute_snowflake(
    backend: Snowflake, sql: str, limit: int, seconds: int
) -> tuple[list[str], list[tuple]]:
    from snowflake.connector.errors import Error as SnowflakeError

    cursor = backend.connection.cursor()
    try:
        try:
            # A statement-level timeout: shorter than the session's when asked, sent with this
            # statement only, so the session keeps its own settings.
            cursor.execute(sql, _statement_params={"STATEMENT_TIMEOUT_IN_SECONDS": seconds})
            columns = [str(d[0]) for d in cursor.description or []]
            rows = [tuple(r) for r in cursor.fetchmany(limit + 1)]
        except SnowflakeError as error:
            if getattr(error, "errno", None) in TIMEOUT_ERRNOS:
                raise Timeout(f"the statement ran past {seconds} seconds and was stopped") from None
            raise WarehouseError(_error_text(error)) from None
        except TimeoutError:
            raise Timeout(f"the statement ran past {seconds} seconds and was stopped") from None
    finally:
        with contextlib.suppress(Exception):
            cursor.close()
    return columns, rows


def _error_text(error: Exception) -> str:
    """The warehouse's message for a failed statement, so the agent sees the reason: its number
    and its lines joined by single spaces, at most `ERROR_TEXT_MAX` characters. A connector
    error (or one without a number) keeps only its type and number."""
    errno = getattr(error, "errno", None)
    if not isinstance(errno, int) or not 0 <= errno < CLIENT_ERRNO_START:
        number = f" {errno}" if isinstance(errno, int) and errno >= 0 else ""
        return f"{type(error).__name__}{number}"
    text = " ".join(str(getattr(error, "msg", None) or error).split())
    code = f"{errno:06d}"  # the connector's own format, which its message may already carry
    if not text.startswith(code):
        text = f"{code}: {text}" if text else code
    return text[:ERROR_TEXT_MAX]


def _execute_duckdb(
    backend: DuckDB, sql: str, limit: int, seconds: int
) -> tuple[list[str], list[tuple]]:
    import duckdb

    timer = threading.Timer(seconds, backend.connection.interrupt)
    timer.start()
    try:
        cursor = backend.connection.execute(sql)
        columns = [str(d[0]) for d in cursor.description or []]
        rows = [tuple(r) for r in cursor.fetchmany(limit + 1)]
    except duckdb.InterruptException:
        raise Timeout(f"the statement ran past {seconds} seconds and was stopped") from None
    except duckdb.Error as error:
        raise WarehouseError(str(error).strip().splitlines()[0]) from None
    finally:
        timer.cancel()
    return columns, rows
