"""Shared readers for the P1 design-file tests in tests/spec/ (formats: spec/README.md, ADR-011).

Each reader opens its file when called, so a test whose file doesn't exist yet fails inside the
test (an expected failure until its task lands), never while pytest collects.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

from hr_datagen.spec import RAW_LOAD_COLUMNS, load, tables  # noqa: F401 (shared)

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


def marts(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {n: t for n, t in tables(schema).items() if t.get("layer") == "mart"}


def report(errors: list[str]) -> str:
    """The failure message: every problem found, one per line."""
    return f"{len(errors)} problem(s):\n" + "\n".join(f"- {e}" for e in errors)
