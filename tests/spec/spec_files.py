"""Shared readers for the P1 design-file tests in tests/spec/ (formats: spec/README.md, ADR-011).

Each reader opens its file when called, so a test whose file doesn't exist yet fails inside the
test (an expected failure until its task lands), never while pytest collects.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "spec" / "scenario.yml"
SCHEMA = ROOT / "spec" / "schema.yml"
GLOSSARY = ROOT / "spec" / "glossary.yml"
FIXTURES = ROOT / "spec" / "fixtures" / "glossary"
SKETCHES = ROOT / "tableau" / "sketches"
ERD = ROOT / "docs" / "erd.md"

SNAKE = re.compile(r"^[a-z][a-z0-9_]*$")
AREAS = ("R1", "R2", "R3", "R4", "R5")
UNITS = ("count", "percent", "hours", "days", "usd")

# Added to every raw_ table by rule (ADR-011): where each row came from and when it was loaded.
RAW_LOAD_COLUMNS = (
    {"name": "source_file_name", "type": "VARCHAR", "comment": "File the row was loaded from."},
    {"name": "source_row_number", "type": "INTEGER", "comment": "Row number in that file."},
    {"name": "loaded_at", "type": "TIMESTAMP_NTZ", "comment": "When the row was loaded (UTC)."},
)


def load(path: Path) -> Any:
    """Parse one YAML file. A missing file raises FileNotFoundError."""
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def text(value: Any) -> bool:
    """A non-empty string."""
    return isinstance(value, str) and bool(value.strip())


def number(value: Any) -> bool:
    """An int or a float, but not a boolean (YAML's true is an int in Python)."""
    return isinstance(value, int | float) and not isinstance(value, bool)


def as_date(value: Any) -> dt.date | None:
    """A YAML date, or an ISO date string; None for anything else."""
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        try:
            return dt.date.fromisoformat(value)
        except ValueError:
            return None
    return None


def column_names(table: dict[str, Any]) -> list[str]:
    return [c.get("name") for c in table.get("columns") or [] if isinstance(c, dict)]


def tables(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Every table the warehouse will hold, by name.

    Each source becomes raw_<name> (every column as text, plus the load columns) and stg_<name>
    (the declared columns and types, plus the flags as booleans); then the core and mart tables
    as declared. When two tables share a name, the later one wins: the lint tests check names.
    """
    result: dict[str, dict[str, Any]] = {}
    for source in schema.get("sources") or []:
        name = source.get("name")
        declared = [c for c in source.get("columns") or [] if isinstance(c, dict)]
        flags = [{"type": "BOOLEAN", **f} for f in source.get("flags") or [] if isinstance(f, dict)]
        shared = {
            "comment": source.get("comment"),
            "grain": source.get("grain"),
            "primary_key": source.get("primary_key"),
            "source": name,
        }
        result[f"raw_{name}"] = {
            **shared,
            "name": f"raw_{name}",
            "layer": "raw",
            "columns": [{**c, "type": "VARCHAR"} for c in declared] + list(RAW_LOAD_COLUMNS),
        }
        result[f"stg_{name}"] = {
            **shared,
            "name": f"stg_{name}",
            "layer": "stg",
            "columns": declared + flags,
        }
    for table in schema.get("tables") or []:
        result[table.get("name")] = table
    return result


def marts(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {n: t for n, t in tables(schema).items() if t.get("layer") == "mart"}


def report(errors: list[str]) -> str:
    """The failure message: every problem found, one per line."""
    return f"{len(errors)} problem(s):\n" + "\n".join(f"- {e}" for e in errors)
