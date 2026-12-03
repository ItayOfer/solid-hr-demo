"""Gate G5: the warehouse holds exactly what the spec says (docs/phases/P2.md, "What the warehouse
must hold").

Usage:
  make check-warehouse   = warehouse.py schema
  make row-counts        = warehouse.py counts [--from data/out]

`schema` compares Snowflake's information schema for TEST_SANDBOX.ASSIGNMENT_ITAY with the 55
objects derived from spec/schema.yml (hr_datagen.spec.tables): kind, columns in order, types and
comments; and nothing else in the schema: no other table or view, stage, file format, sequence,
function or procedure. `counts` checks every object's row count against the
phase spec's rules. Each prints one line per object, `ok <name>` or a problem, and exits 1 on
any problem. Only table and column names are printed, never a connection setting.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hr_datagen.spec import Table, load, tables  # noqa: E402
from sfconn import ROOT, connect  # noqa: E402

DATABASE, SCHEMA = "TEST_SANDBOX", "ASSIGNMENT_ITAY"
KIND = {"raw": "BASE TABLE", "stg": "VIEW", "core": "BASE TABLE", "mart": "BASE TABLE"}
# Every other kind of object the information schema lists: none may be in the schema.
OTHER_KINDS = (
    ("stage", "stage"),
    ("file format", "file_format"),
    ("sequence", "sequence"),
    ("function", "function"),
    ("procedure", "procedure"),
)
NUMBER_PS = re.compile(r"^NUMBER\((\d+),\s*(\d+)\)$")
VARCHAR_N = re.compile(r"^VARCHAR\((\d+)\)$")
SAME_NAME = ("FLOAT", "BOOLEAN", "DATE", "TIME", "TIMESTAMP_NTZ")

# --- Types -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SnowflakeType:
    """A type as Snowflake's information schema reports it. None means any value is fine."""

    data_type: str
    precision: int | None = None
    scale: int | None = None
    length: int | None = None

    def __str__(self) -> str:
        if self.data_type == "NUMBER":
            return f"NUMBER({self.precision},{self.scale})"
        if self.data_type == "TEXT" and self.length is not None:
            return f"TEXT({self.length})"
        return self.data_type


def expected_type(spec_type: str) -> SnowflakeType:
    """How Snowflake reports a spec type (docs/phases/P2.md)."""
    text = spec_type.strip().upper()
    if text in ("INTEGER", "NUMBER"):
        return SnowflakeType("NUMBER", 38, 0)
    if match := NUMBER_PS.match(text):
        return SnowflakeType("NUMBER", int(match[1]), int(match[2]))
    if text == "VARCHAR":
        return SnowflakeType("TEXT")
    if match := VARCHAR_N.match(text):
        return SnowflakeType("TEXT", length=int(match[1]))
    if text in SAME_NAME:
        return SnowflakeType(text)
    raise ValueError(f"unknown spec type {spec_type}")


def actual_type(row: dict[str, Any]) -> SnowflakeType:
    data_type = str(row["data_type"]).upper()
    if data_type == "NUMBER":
        return SnowflakeType("NUMBER", row.get("numeric_precision"), row.get("numeric_scale"))
    if data_type == "TEXT":
        return SnowflakeType("TEXT", length=row.get("character_maximum_length"))
    return SnowflakeType(data_type)


def type_matches(spec_type: str, row: dict[str, Any]) -> bool:
    want, got = expected_type(spec_type), actual_type(row)
    if want.data_type != got.data_type:
        return False
    if want.data_type == "NUMBER":
        return (want.precision, want.scale) == (got.precision, got.scale)
    if want.data_type == "TEXT" and want.length is not None:
        return want.length == got.length
    return True


# --- The schema check -------------------------------------------------------------------------


def _table_problems(name: str, spec: Table, obj: dict[str, Any], columns: list[dict]) -> list[str]:
    problems = []
    kind = KIND[spec["layer"]]
    if obj.get("table_type") != kind:
        problems.append(f"is a {obj.get('table_type')}, expected a {kind}")
    if obj.get("comment") != spec.get("comment"):
        problems.append("table comment differs from the spec")
    want = [c["name"] for c in spec["columns"]]
    ordered = sorted(columns, key=lambda c: c["ordinal_position"])
    got = [str(c["column_name"]).lower() for c in ordered]
    if got != want:
        missing = [c for c in want if c not in got]
        extra = [c for c in got if c not in want]
        detail = []
        if missing:
            detail.append(f"missing {', '.join(missing)}")
        if extra:
            detail.append(f"extra {', '.join(extra)}")
        if not detail:
            detail.append("in another order")
        problems.append("columns " + "; ".join(detail))
    by_name = {str(c["column_name"]).lower(): c for c in columns}
    for column in spec["columns"]:
        row = by_name.get(column["name"])
        if row is None:
            continue
        if not type_matches(column["type"], row):
            problems.append(
                f"{column['name']} is {actual_type(row)}, expected {expected_type(column['type'])}"
            )
        if row.get("comment") != column.get("comment"):
            problems.append(f"{column['name']}'s comment differs from the spec")
    return problems


def compare(
    expected: dict[str, Table],
    objects: list[dict[str, Any]],
    columns: list[dict[str, Any]],
    others: list[tuple[str, str]] = (),
) -> list[str]:
    """One line per expected object (`ok`, `missing` or `mismatch`), then one per unexpected
    table or view, then one per other object in the schema (`others`: kind and name, such as a
    stage, a file format, a sequence, a function or a procedure). Row dictionaries use the
    information schema's column names in lower case."""
    found = {str(o["table_name"]).lower(): o for o in objects}
    columns_of: dict[str, list[dict[str, Any]]] = {}
    for column in columns:
        columns_of.setdefault(str(column["table_name"]).lower(), []).append(column)
    lines = []
    for name, spec in expected.items():
        if name not in found:
            lines.append(f"missing {name}")
            continue
        problems = _table_problems(name, spec, found[name], columns_of.get(name, []))
        lines.append(f"mismatch {name}: {'; '.join(problems)}" if problems else f"ok {name}")
    lines += [f"unexpected {name}" for name in sorted(set(found) - set(expected))]
    lines += [f"unexpected {kind} {str(name).lower()}" for kind, name in sorted(others)]
    return lines


# --- Row counts -------------------------------------------------------------------------------

CORE_FROM = {
    "core_sites": "stg_hr_sites",
    "core_departments": "stg_hr_departments",
    "core_jobs": "stg_hr_jobs",
    "core_employees": "stg_hr_employees",
    "core_assignments": "stg_hr_assignments",
    "core_compensation": "stg_hr_compensation",
    "core_lifecycle_events": "stg_hr_lifecycle_events",
    "core_public_holidays": "stg_hr_public_holidays",
    "core_clock_punches": "stg_time_clock_punches",
    "core_scheduled_shifts": "stg_operations_shifts",
    "core_leave_types": "stg_leave_types",
    "core_leave_requests": "stg_leave_requests",
    "core_department_budgets": "stg_finance_department_budgets",
    "core_company_events": "stg_operations_company_events",
}
SAME_AS = {
    "mart_dim_job": "core_jobs",
    "mart_dim_employee": "core_employees",
    "mart_fct_lifecycle_event": "core_lifecycle_events",
}
FIXED = {
    "raw_hr_sites": 4,
    "mart_dim_site": 4,
    "raw_hr_departments": 14,
    "mart_dim_department": 14,
    "raw_leave_types": 3,
    "mart_dim_leave_type": 3,
    "raw_operations_company_events": 7,
    "mart_dim_company_event": 7,
    "mart_dim_date": 6178,
    "mart_dim_month": 203,
}
RANGES = {
    "raw_hr_jobs": (20, 120),
    "raw_hr_employees": (2_200, 3_000),
    "raw_hr_assignments": (2_500, 15_000),
    "raw_hr_compensation": (3_000, 40_000),
    "raw_hr_lifecycle_events": (6_000, 30_000),
    "raw_hr_public_holidays": (150, 200),
    "raw_time_clock_punches": (900_000, 2_000_000),
    "raw_operations_shifts": (450_000, 1_000_000),
    "raw_leave_requests": (8_000, 50_000),
    "raw_finance_department_budgets": (600, 660),
    "mart_fct_department_month": (600, 660),
    "mart_fct_employee_month": (38_000, 47_000),
    "mart_fct_employee_day": (550_000, 1_000_000),
    "mart_fct_leave_day": (30_000, 100_000),
}


def rules(name: str, spec: Table) -> list[str]:
    """The phase spec's rules for one object, as text (every rule applies)."""
    result = []
    if spec.get("layer") == "raw":
        result.append(f"file {spec['source']}.csv")
    if spec.get("layer") == "stg":
        result.append(f"same as raw_{spec['source']}")
    if name in CORE_FROM:
        result.append(f"same as {CORE_FROM[name]}")
    if name in SAME_AS:
        result.append(f"same as {SAME_AS[name]}")
    if name in FIXED:
        result.append(f"exactly {FIXED[name]}")
    if name in RANGES:
        low, high = RANGES[name]
        result.append(f"{low} to {high}")
    return result


def check_counts(
    expected: dict[str, Table], counts: dict[str, int | None], file_rows: dict[str, int | None]
) -> list[str]:
    """One line per expected object: `ok <name>: <rows> rows` or `fail <name>: …`."""
    lines = []
    for name, spec in expected.items():
        rows = counts.get(name)
        if rows is None:
            lines.append(f"fail {name}: not counted: the table is missing or unreadable")
            continue
        problems = []
        if spec.get("layer") == "raw":
            in_file = file_rows.get(spec["source"])
            if in_file is None:
                problems.append(f"no file {spec['source']}.csv")
            elif rows != in_file:
                problems.append(f"{in_file} rows in its file")
        others = []
        if spec.get("layer") == "stg":
            others.append(f"raw_{spec['source']}")
        others += [t for t in (CORE_FROM.get(name), SAME_AS.get(name)) if t]
        for other in others:
            if counts.get(other) != rows:
                problems.append(f"{other} has {counts.get(other)}")
        if name in FIXED and rows != FIXED[name]:
            problems.append(f"expected exactly {FIXED[name]}")
        if name in RANGES and not RANGES[name][0] <= rows <= RANGES[name][1]:
            problems.append(f"expected {RANGES[name][0]} to {RANGES[name][1]}")
        if not rules(name, spec):
            problems.append("no rule in the phase spec")
        if problems:
            lines.append(f"fail {name}: {rows} rows; {'; '.join(problems)}")
        else:
            lines.append(f"ok {name}: {rows} rows")
    return lines


def file_rows(folder: Path, schema: dict[str, Any]) -> dict[str, int | None]:
    """Data rows per source file, counted by parsing the CSV: a quoted field may hold a line
    break, so lines are not rows."""
    result: dict[str, int | None] = {}
    for source in schema["sources"]:
        path = folder / f"{source['name']}.csv"
        if not path.exists():
            result[source["name"]] = None
            continue
        with path.open(encoding="utf-8", newline="") as handle:
            result[source["name"]] = max(sum(1 for _ in csv.reader(handle)) - 1, 0)
    return result


# --- Snowflake --------------------------------------------------------------------------------


def _rows(cursor: Any, sql: str) -> list[dict[str, Any]]:
    cursor.execute(sql)
    names = [d[0].lower() for d in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def run_schema(conn: Any, expected: dict[str, Table]) -> list[str]:
    cursor = conn.cursor()
    objects = _rows(
        cursor,
        f"select table_name, table_type, comment from {DATABASE}.information_schema.tables"
        f" where table_schema = '{SCHEMA}'",
    )
    columns = _rows(
        cursor,
        "select table_name, column_name, ordinal_position, data_type, numeric_precision,"
        " numeric_scale, character_maximum_length, comment"
        f" from {DATABASE}.information_schema.columns where table_schema = '{SCHEMA}'",
    )
    others = []
    for kind, view in OTHER_KINDS:
        cursor.execute(
            f"select {view}_name from {DATABASE}.information_schema.{view}s"
            f" where {view}_schema = '{SCHEMA}'"
        )
        others += [(kind, row[0]) for row in cursor.fetchall()]
    return compare(expected, objects, columns, others)


def run_counts(conn: Any, expected: dict[str, Table], folder: Path, schema: dict) -> list[str]:
    cursor = conn.cursor()
    counts: dict[str, int | None] = {}
    for name in expected:
        try:
            cursor.execute(f"select count(*) from {DATABASE}.{SCHEMA}.{name}")
            counts[name] = int(cursor.fetchone()[0])
        except Exception:  # a missing table is reported by its line, not raised
            counts[name] = None
    return check_counts(expected, counts, file_rows(folder, schema))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("check", choices=("schema", "counts"))
    parser.add_argument("--from", dest="folder", type=Path, default=ROOT / "data" / "out")
    args = parser.parse_args(argv)
    schema = load(ROOT / "spec" / "schema.yml")
    expected = tables(schema)
    try:
        conn = connect()
    except Exception as exc:
        print(f"fail: could not connect to Snowflake ({type(exc).__name__})")
        return 1
    try:
        if args.check == "schema":
            lines = run_schema(conn, expected)
        else:
            lines = run_counts(conn, expected, args.folder, schema)
    finally:
        conn.close()
    for line in lines:
        print(line)
    good = sum(line.startswith("ok ") for line in lines)
    print(f"{good} of {len(expected)} objects match; {len(lines) - good} problem line(s)")
    return 0 if good == len(expected) and len(lines) == len(expected) else 1


if __name__ == "__main__":
    sys.exit(main())
