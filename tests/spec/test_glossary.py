"""Gate G3, metric definitions (P1-T4): every metric in spec/glossary.yml is complete, its worked
example computes on the hand-made fixture, and the planted facts use its metrics.
Format: spec/README.md; worked examples run on DuckDB (ADR-011)."""

from __future__ import annotations

import csv
from decimal import Decimal
from typing import Any

import pytest
from spec_files import (
    AREAS,
    FIXTURES,
    GLOSSARY,
    SCENARIO,
    SCHEMA,
    SNAKE,
    UNITS,
    load,
    marts,
    number,
    report,
    text,
)

pytestmark = pytest.mark.xfail(strict=True, reason="P1-T4 writes spec/glossary.yml and its fixture")

FIELDS = (
    "id",
    "name",
    "area",
    "definition",
    "formula",
    "table",
    "grain",
    "filters",
    "unit",
    "worked_example",
)
EXAMPLE_FIELDS = ("question", "by_hand", "sql", "expected")


def metrics() -> list[dict[str, Any]]:
    data = load(GLOSSARY)
    items = data.get("metrics") if isinstance(data, dict) else None
    assert isinstance(items, list) and items, "spec/glossary.yml needs a non-empty metrics list"
    assert all(isinstance(m, dict) for m in items), "every metric must be a mapping"
    return items


def test_metrics_are_complete() -> None:
    the_marts = marts(load(SCHEMA))
    errors = []
    seen: set[str] = set()
    for n, metric in enumerate(metrics()):
        ident = metric.get("id", f"metrics[{n}]")
        missing = [key for key in FIELDS if key not in metric]
        if missing:
            errors.append(f"{ident}: missing {missing}")
        if not (isinstance(ident, str) and SNAKE.match(ident)):
            errors.append(f"{ident!r}: id is not snake_case")
        elif ident in seen:
            errors.append(f"{ident}: id used twice")
        seen.add(str(ident))
        for key in ("name", "definition", "formula", "grain"):
            if key in metric and not text(metric[key]):
                errors.append(f"{ident}: {key} is empty")
        if metric.get("area") not in AREAS:
            errors.append(f"{ident}: area {metric.get('area')!r} is not one of {AREAS}")
        if metric.get("unit") not in UNITS:
            errors.append(f"{ident}: unit {metric.get('unit')!r} is not one of {UNITS}")
        if metric.get("table") not in the_marts:
            errors.append(f"{ident}: table {metric.get('table')!r} is not a mart in the spec")
        filters = metric.get("filters")
        if not (isinstance(filters, list) and filters and all(text(f) for f in filters)):
            errors.append(f"{ident}: filters must be a non-empty list of sentences")
        example = metric.get("worked_example")
        if not isinstance(example, dict):
            errors.append(f"{ident}: worked_example is missing")
            continue
        for key in ("question", "by_hand", "sql"):
            if not text(example.get(key)):
                errors.append(f"{ident}: worked_example.{key} is empty")
        if not number(example.get("expected")):
            errors.append(f"{ident}: worked_example.expected must be a number")
    assert not errors, report(errors)


def numeric(value: Any) -> bool:
    """A number from DuckDB: int, float or Decimal, never text or a boolean."""
    return isinstance(value, int | float | Decimal) and not isinstance(value, bool)


def fixture_files() -> list[Any]:
    files = sorted(FIXTURES.glob("*.csv"))
    assert files, "no fixture: spec/fixtures/glossary/ needs at least one <mart>.csv"
    return files


def test_worked_examples_compute() -> None:
    import duckdb

    the_metrics = metrics()
    files = fixture_files()
    for path in files:
        assert SNAKE.match(path.stem), f"fixture name {path.name} is not a table name"

    def fixture_database() -> duckdb.DuckDBPyConnection:
        """A fresh in-memory database with every fixture loaded, so no example sees another's."""
        con = duckdb.connect()
        for path in files:
            quoted = str(path).replace("'", "''")
            con.execute(
                f"create table {path.stem} as select * from read_csv('{quoted}', header = true)"
            )
        return con

    errors = []
    for metric in the_metrics:
        ident = metric.get("id")
        example = metric.get("worked_example") or {}
        con = fixture_database()
        try:
            statements = con.extract_statements(str(example.get("sql")))
            if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
                errors.append(f"{ident}: the worked example's SQL must be exactly one SELECT")
                continue
            rows = con.execute(str(example.get("sql"))).fetchall()
        except duckdb.Error as exc:
            errors.append(f"{ident}: the worked example's SQL fails: {exc}")
            continue
        finally:
            con.close()
        if len(rows) != 1 or len(rows[0]) != 1 or not numeric(rows[0][0]):
            errors.append(f"{ident}: the worked example's SQL must return exactly one number")
            continue
        value = float(rows[0][0])
        expected = example.get("expected")
        if not number(expected) or round(value, 4) != round(float(expected), 4):
            errors.append(f"{ident}: SQL gives {value}, the worked example expects {expected}")
        if metric.get("unit") == "percent" and not 0 <= value <= 1:
            errors.append(f"{ident}: a percent is stored as a fraction from 0 to 1: {value}")
    assert not errors, report(errors)


def test_fixtures_match_spec() -> None:
    the_marts = marts(load(SCHEMA))
    errors = []
    for path in fixture_files():
        table = the_marts.get(path.stem)
        if table is None:
            errors.append(f"{path.name}: {path.stem} is not a mart in spec/schema.yml")
            continue
        with path.open(newline="", encoding="utf-8") as handle:
            header = next(csv.reader(handle), [])
        names = {c.get("name") for c in table.get("columns") or []}
        if len(header) != len(set(header)):
            errors.append(f"{path.name}: a column is listed twice")
        unknown = [h for h in header if h not in names]
        if not header or unknown:
            errors.append(f"{path.name}: columns not in {path.stem}: {unknown or 'no header'}")
    assert not errors, report(errors)


def test_planted_facts_use_glossary_metrics() -> None:
    by_id = {m.get("id"): m for m in metrics()}
    facts = (load(SCENARIO) or {}).get("planted_facts") or []
    assert facts, "spec/scenario.yml has no planted facts"
    errors = []
    for n, fact in enumerate(facts):
        ident = fact.get("id", f"planted_facts[{n}]")
        metric = by_id.get(fact.get("metric"))
        if metric is None:
            errors.append(f"{ident}: metric {fact.get('metric')!r} is not in the glossary")
            continue
        for key in ("table", "unit"):
            if fact.get(key) != metric.get(key):
                errors.append(
                    f"{ident}: {key} {fact.get(key)!r} differs from metric "
                    f"{metric.get('id')}'s {metric.get(key)!r}"
                )
    assert not errors, report(errors)


def test_two_metrics_per_area() -> None:
    the_metrics = metrics()
    short = [a for a in AREAS if sum(m.get("area") == a for m in the_metrics) < 2]
    assert not short, f"areas with fewer than two metrics: {short}"
