"""`make load`: load the source files into the raw_ tables of TEST_SANDBOX.ASSIGNMENT_ITAY.

Usage: uv run python scripts/sf/load_raw.py [--from PATH]   (default data/out)

A full reload (ADR-012). For each source in spec/schema.yml, in spec order, it recreates
raw_<name> (every declared column as VARCHAR, then the three load columns, with the spec's
comments), puts the file uncompressed into a temporary stage and copies it in. The stage and the
file format are temporary objects named zz_... and are dropped at the end (ADR-007).

It prints one line per table, `raw_<name>: <n> rows loaded, <m> in file`, and exits 1 if any n
differs from m, a file is missing or its header isn't the spec's, or any statement fails. It
refuses any target but TEST_SANDBOX.ASSIGNMENT_ITAY before connecting. It never prints a
statement, a path or a connection setting.

Run it with input closed (`make load < /dev/null`): a sign-in prompt then fails, never waits.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gates"))
import sfconn  # noqa: E402
from hr_datagen.spec import load, tables  # noqa: E402

ROOT = sfconn.ROOT
SPEC = ROOT / "spec" / "schema.yml"
DEFAULT_FOLDER = ROOT / "data" / "out"
DATABASE, SCHEMA = "TEST_SANDBOX", "ASSIGNMENT_ITAY"
STAGE = "zz_load_raw_stage"
FILE_FORMAT = "zz_load_raw_csv"


# --- Settings and connection -------------------------------------------------------------------


def _env_file_value(project: Path, key: str) -> str:
    env_file = project / ".env"
    if not env_file.exists():
        return ""
    for line in env_file.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.partition("=")
        if sep and name.strip() == key:
            return value.strip().strip("'\"")
    return ""


def target(project: Path = ROOT) -> tuple[str, str]:
    """The database and schema to load into: from .env, else the environment, else empty."""
    database, schema = (
        _env_file_value(project, key) or os.environ.get(key, "").strip()
        for key in ("SNOWFLAKE_DATABASE", "SNOWFLAKE_SCHEMA")
    )
    return database, schema


def connect() -> Any:
    """The project's named Snowflake connection (scripts/gates/sfconn.py)."""
    return sfconn.connect()


# --- The plan ----------------------------------------------------------------------------------


def quote(text: str) -> str:
    """A Snowflake string literal: backslashes and single quotes escaped."""
    return "'" + str(text).replace("\\", "\\\\").replace("'", "''") + "'"


def raw_tables(spec: dict[str, Any]) -> list[dict[str, Any]]:
    """The raw_ tables in spec order, as hr_datagen.spec derives them."""
    return [t for t in tables(spec).values() if t.get("layer") == "raw"]


def source_file(spec: dict[str, Any], name: str) -> str:
    """The file a source is delivered as, by the spec (`<name>.csv`)."""
    for source in spec.get("sources") or []:
        if source.get("name") == name:
            return source.get("file") or f"{name}.csv"
    raise KeyError(name)


def declared(table: dict[str, Any]) -> list[str]:
    """A raw_ table's declared columns: all but the three load columns."""
    return [c["name"] for c in table["columns"][:-3]]


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.UTC).replace(tzinfo=None)


def create_table(table: dict[str, Any]) -> str:
    columns = ",\n  ".join(
        f"{c['name']} {c['type']} comment {quote(c['comment'])}" for c in table["columns"]
    )
    return (
        f"create or replace table {table['name']} (\n  {columns}\n)"
        f" comment = {quote(table['comment'])}"
    )


def put(path: Path) -> str:
    return f"put 'file://{path}' @{STAGE} auto_compress = false overwrite = true"


def copy(table: dict[str, Any], file_name: str, started: dt.datetime) -> str:
    names = declared(table)
    targets = ", ".join(c["name"] for c in table["columns"])
    loaded_at = quote(started.strftime("%Y-%m-%d %H:%M:%S.%f"))
    # With skip_header = 1, METADATA$FILE_ROW_NUMBER is 1 on the first data row, and a quoted line
    # break doesn't start a new record: the first load gave source_row_number 1 to count(*) on all
    # 14 tables (#55).
    values = [f"${i}" for i in range(1, len(names) + 1)]
    values += [quote(file_name), "metadata$file_row_number", f"{loaded_at}::timestamp_ntz"]
    return (
        f"copy into {table['name']} ({targets})\n"
        f"from (select {', '.join(values)} from @{STAGE})\n"
        f"files = ({quote(file_name)})\n"
        f"file_format = (format_name = {quote(FILE_FORMAT)})\n"
        "on_error = abort_statement"
    )


def plan(spec: dict[str, Any], folder: Path, started: dt.datetime | None = None) -> list[str]:
    """Every statement of one load, in order. `started` is the run's start time in UTC (naive),
    written as loaded_at on every row; it defaults to now."""
    started = started or utc_now()
    folder = Path(folder).resolve()
    statements = [
        f"use schema {DATABASE}.{SCHEMA}",
        f"create or replace temporary stage {STAGE}",
        f"create or replace temporary file format {FILE_FORMAT} type = csv"
        " field_delimiter = ',' skip_header = 1 field_optionally_enclosed_by = '\"'"
        " escape = none escape_unenclosed_field = none empty_field_as_null = true"
        " null_if = () trim_space = false encoding = 'UTF8'"
        " error_on_column_count_mismatch = true",
    ]
    for table in raw_tables(spec):
        file_name = source_file(spec, table["source"])
        statements += [
            create_table(table),
            put(folder / file_name),
            copy(table, file_name, started),
        ]
    statements += [f"drop stage if exists {STAGE}", f"drop file format if exists {FILE_FORMAT}"]
    return statements


# --- Files -------------------------------------------------------------------------------------


def read_file(path: Path) -> tuple[list[str], int, int]:
    """A file's header, its number of data rows, and how many of them have a different number of
    fields from the header. Parsed as CSV: a quoted field may hold a line break, so lines are not
    rows."""
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, [])
        rows = wrong = 0
        for row in reader:
            rows += 1
            wrong += len(row) != len(header)
        return header, rows, wrong


def check_files(spec: dict[str, Any], folder: Path) -> tuple[dict[str, int], list[str]]:
    """Data rows per raw_ table, and the problems found: a missing file, a header that isn't the
    source's declared columns in spec order, or a row with a different number of fields from the
    header (the COPY selects fields by position, so Snowflake wouldn't refuse it)."""
    counts: dict[str, int] = {}
    problems: list[str] = []
    for table in raw_tables(spec):
        path = Path(folder) / source_file(spec, table["source"])
        if not path.is_file():
            problems.append(f"{table['name']}: no source file")
            continue
        try:
            header, rows, wrong = read_file(path)
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            problems.append(f"{table['name']}: source file unreadable ({type(exc).__name__})")
            continue
        if header != declared(table):
            problems.append(f"{table['name']}: the file's header is not the spec's columns")
            continue
        if wrong:
            problems.append(f"{table['name']}: a row has the wrong number of fields")
            continue
        counts[table["name"]] = rows
    return counts, problems


# --- Running -----------------------------------------------------------------------------------


def describe(exc: Exception) -> str:
    """An error without its message (which may hold a path or a name): type, code, state."""
    parts = [type(exc).__name__]
    if getattr(exc, "errno", None):
        parts.append(f"error {exc.errno}")
    if getattr(exc, "sqlstate", None):
        parts.append(f"state {exc.sqlstate}")
    return ", ".join(parts)


def rows_loaded(cur: Any) -> int:
    """The rows a COPY loaded, from its result (no result columns when no file was loaded)."""
    names = [d[0].lower() for d in cur.description or []]
    if "rows_loaded" not in names:
        return 0
    index = names.index("rows_loaded")
    return sum(int(row[index] or 0) for row in cur.fetchall())


def step_name(statement: str) -> tuple[str, str | None]:
    """What a statement does, for a failure line, and the raw_ table a copy fills."""
    words = statement.lower().split()
    if words[:2] == ["copy", "into"]:
        return f"{words[2]}: copy", words[2]
    if words[:4] == ["create", "or", "replace", "table"]:
        return f"{words[4]}: create table", None
    for kind in ("use schema", "put", "temporary stage", "temporary file format"):
        if kind in " ".join(words[:5]):
            return kind.removeprefix("temporary "), None
    if words[:2] == ["drop", "stage"]:
        return "drop stage", None
    if words[:3] == ["drop", "file", "format"]:
        return "drop file format", None
    return "statement", None


def run(cur: Any, statements: list[str]) -> tuple[dict[str, int], str | None]:
    """Run the statements in order; on a failure, skip to the final two drops. Returns the rows
    each copy loaded and the first failure, described without the statement."""
    loaded: dict[str, int] = {}
    failure = None
    body, drops = statements[:-2], statements[-2:]
    for statement in body:
        name, table = step_name(statement)
        try:
            cur.execute(statement)
            if table:
                loaded[table] = rows_loaded(cur)
        except Exception as exc:
            failure = f"{name} failed ({describe(exc)})"
            break
    for statement in drops:
        try:
            cur.execute(statement)
        except Exception as exc:
            failure = failure or f"{step_name(statement)[0]} failed ({describe(exc)})"
    return loaded, failure


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load the source files into the raw_ tables.")
    parser.add_argument("--from", dest="folder", type=Path, default=DEFAULT_FOLDER)
    args = parser.parse_args(argv)

    database, schema = target()
    if (database.upper(), schema.upper()) != (DATABASE, SCHEMA):
        print(f"refused: the loader writes only to {DATABASE}.{SCHEMA}; check .env")
        return 1

    spec = load(SPEC)
    in_file, problems = check_files(spec, args.folder)
    if problems:
        print("\n".join(problems))
        return 1

    statements = plan(spec, args.folder, utc_now())
    try:
        conn = connect()
    except Exception as exc:
        print(f"sign-in failed ({describe(exc)})")
        return 1
    with conn:
        loaded, failure = run(conn.cursor(), statements)

    ok = failure is None
    for name, m in in_file.items():
        if name not in loaded:
            continue
        n = loaded[name]
        ok = ok and n == m
        print(f"{name}: {n} rows loaded, {m} in file")
    if failure:
        print(failure)
    if len(loaded) != len(in_file):
        ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
