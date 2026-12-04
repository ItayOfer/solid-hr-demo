"""The reference SQL of the parity check: load it, render it for a state, and print a check's rows.

`tableau/parity/checks.yml` holds one portable SELECT per worksheet (docs/phases/P4.md, "Reference
SQL and parity"). `render` fills its four placeholders from a named state. `--print` runs one check
on Snowflake through the named connection, read-only, and prints its rows: the tableau-guide uses
it for the guide's "Check your work" table (P4-T2), and `tab.parity` (P4-T4) renders through
`render` too.

Usage: uv run python scripts/tab/reference.py --print <worksheet> --state <state>
"""

from __future__ import annotations

import argparse
import calendar
import datetime as dt
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
CHECKS = ROOT / "tableau" / "parity" / "checks.yml"


def load(path: Path = CHECKS) -> dict[str, Any]:
    """The checks file, as YAML."""
    return yaml.safe_load(path.read_text())


def _date(value: Any) -> dt.date:
    return value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))


def _literal(day: dt.date) -> str:
    return f"date '{day.isoformat()}'"


def placeholders(state: dict[str, Any]) -> dict[str, str]:
    """The four placeholder values for a state: {site}, {date_from}, {date_to}, {date_end}."""
    site = state["site"]
    start, last = _date(state["date_from"]), _date(state["date_to"])
    end = last.replace(day=calendar.monthrange(last.year, last.month)[1])
    return {
        "{site}": "null" if site is None else "'" + str(site).replace("'", "''") + "'",
        "{date_from}": _literal(start),
        "{date_to}": _literal(last),
        "{date_end}": _literal(end),
    }


def render(sql: str, state: str, checks: dict[str, Any] | None = None) -> str:
    """The SQL with its placeholders filled from the named state; KeyError for an unknown state."""
    states = (checks or load())["states"]
    result = sql
    for key, value in placeholders(states[state]).items():
        result = result.replace(key, value)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--print", dest="worksheet", required=True, help="the worksheet's check")
    parser.add_argument("--state", required=True, help="all, south or south_q1_2025")
    args = parser.parse_args(argv)
    checks = load()
    by_name = {c["worksheet"]: c for c in checks["checks"]}
    if args.worksheet not in by_name or args.state not in checks["states"]:
        print(f"unknown worksheet or state: {args.worksheet}, {args.state}")
        return 1
    check = by_name[args.worksheet]
    sql = render(check["sql"], args.state, checks)

    sys.path.insert(0, str(ROOT / "scripts" / "gates"))
    from sfconn import connect

    try:
        with connect() as conn:
            cur = conn.cursor()
            cur.execute("use schema TEST_SANDBOX.ASSIGNMENT_ITAY")
            cur.execute("alter session set WEEK_START = 1")
            rows = cur.execute(sql).fetchall()
    except Exception as exc:  # the message may name the account, so print only its type
        print(f"query failed: {type(exc).__name__}")
        return 1
    print(",".join(check["columns"]))
    for row in rows:
        print(",".join("" if v is None else str(v) for v in row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
