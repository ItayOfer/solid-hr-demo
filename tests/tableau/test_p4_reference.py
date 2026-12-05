"""P4-T1 acceptance: the reference SQL of the parity check (docs/phases/P4.md, tableau/README.md).

These pass in T1. They read `tableau/parity/checks.yml` and run each query in DuckDB on every
mart, created with its `spec/schema.yml` columns and filled from the G3 fixture
(`spec/fixtures/glossary/`) and P3's dimension fixture (`tests/semantic/fixtures/dims/`), missing
columns as nulls. The numbers on real data are compared with Tableau's views by
`make tableau-parity` (P4-T4)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import duckdb
import pytest
import sqlglot
import yaml
from sqlglot import exp

ROOT = Path(__file__).resolve().parents[2]
CHECKS = ROOT / "tableau" / "parity" / "checks.yml"
SKETCHES = ROOT / "tableau" / "sketches"
GLOSSARY = ROOT / "spec" / "glossary.yml"
SCHEMA = ROOT / "spec" / "schema.yml"
FIXTURES = (
    ROOT / "spec" / "fixtures" / "glossary",
    ROOT / "tests" / "semantic" / "fixtures" / "dims",
)
STATES = {
    "all": {"site": None, "date_from": "2023-01-01", "date_to": "2026-11-01"},
    "south": {"site": "south", "date_from": "2023-01-01", "date_to": "2026-11-01"},
    "south_q1_2025": {"site": "south", "date_from": "2025-01-01", "date_to": "2025-03-01"},
}
EXTRA = {"absence_sparkline": "absence_tile", "data_as_of": None}  # worksheets with no sketch id
DUCK_TYPES = {
    "INTEGER": "BIGINT",
    "FLOAT": "DOUBLE",
    "BOOLEAN": "BOOLEAN",
    "DATE": "DATE",
    "TIME": "TIME",
    "TIMESTAMP_NTZ": "TIMESTAMP",
}

RENDER_SQL = (
    "select 1 from mart_x where ({site} is null or site_id = {site}) "
    "and d between {date_from} and {date_end} and m <= {date_to} and t = 'b'"
)

# Tile states whose result is the metric's worked example on the G3 fixture (spec/glossary.yml).
WORKED_EXAMPLES = {
    ("late_tile", "all"): 0.1034,
    ("missing_tile", "south"): 0.1053,
    ("absence_tile", "all"): 0.3333,
    ("budget_tile", "all"): 0.9575,
    ("headcount_tile", "all"): 7,
    ("hires_tile", "all"): 1,
    ("exits_tile", "all"): 2,
}


def load(path: Path) -> Any:
    assert path.exists(), f"{path.relative_to(ROOT)} does not exist"
    return yaml.safe_load(path.read_text())


def checks() -> dict[str, dict[str, Any]]:
    data = load(CHECKS)
    assert data.get("version") == 1
    states = {
        name: {key: None if value is None else str(value) for key, value in state.items()}
        for name, state in (data.get("states") or {}).items()
    }
    assert states == STATES
    items = data.get("checks") or []
    assert items, "no checks"
    by_name = {c["worksheet"]: c for c in items}
    assert len(by_name) == len(items), "a worksheet has two checks"
    return by_name


def sketch_elements() -> dict[str, dict[str, Any]]:
    """Every tile and chart of the two sketches, by id."""
    elements: dict[str, dict[str, Any]] = {}
    files = sorted(p for p in SKETCHES.glob("*.yml") if p.name != "palette.yml")
    assert len(files) == 2
    for path in files:
        sketch = load(path)
        items = [*sketch["kpi_tiles"], sketch["main_chart"], *sketch["supporting_charts"]]
        for item in items:
            metric = item.get("metric") or item["metrics"][0]
            elements[item["id"]] = {"metric": metric}
    return elements


def render(sql: str, state: str) -> str:
    from tab import reference

    return reference.render(sql, state, load(CHECKS))


def duck_type(spec_type: str) -> str:
    upper = spec_type.upper()
    if upper.startswith("NUMBER"):
        return "DECIMAL" + upper[len("NUMBER") :] if "(" in upper else "BIGINT"
    if upper.startswith("VARCHAR"):
        return "VARCHAR"
    return DUCK_TYPES[upper]


def fixture_db() -> duckdb.DuckDBPyConnection:
    files = {p.stem: p for folder in FIXTURES for p in sorted(folder.glob("*.csv"))}
    assert files, "no fixture files"
    con = duckdb.connect()
    for table in load(SCHEMA)["tables"]:
        name = table["name"]
        if not name.startswith("mart_"):
            continue
        columns = ", ".join(f"{c['name']} {duck_type(c['type'])}" for c in table["columns"])
        con.execute(f"create table {name} ({columns})")
        if name in files:
            with files[name].open() as handle:
                header = next(csv.reader(handle))
            con.execute(
                f"insert into {name} ({', '.join(header)}) "
                f"select * from read_csv('{files[name]}', header = true)"
            )
    return con


def run(con: duckdb.DuckDBPyConnection, check: dict[str, Any], state: str) -> tuple[list, list]:
    result = con.execute(render(check["sql"], state))
    return [d[0] for d in result.description], result.fetchall()


def test_checks_cover_every_worksheet():
    items = checks()
    elements = sketch_elements()
    expected = set(elements) | set(EXTRA)
    assert set(items) == expected, sorted(set(items) ^ expected)
    assert len(items) == 17
    units = {m["id"]: m["unit"] for m in load(GLOSSARY)["metrics"]}
    for name, check in items.items():
        source = EXTRA.get(name, name)
        if source is None:
            assert check.get("metric") is None and check["unit"] == "date", name
            continue
        assert check["metric"] == elements[source]["metric"], name
        assert check["unit"] == units[check["metric"]], name
        assert check["columns"][-1] == "value", name


def test_reference_sql_reads_only_marts():
    for name, check in checks().items():
        sql = check["sql"]
        if name == "data_as_of":
            assert "{" not in sql, name
        else:
            assert "{site}" in sql and "{date_from}" in sql, name
            assert "{date_to}" in sql or "{date_end}" in sql, name
        for state in STATES:
            statements = sqlglot.parse(render(sql, state), read="snowflake")
            assert len(statements) == 1 and isinstance(statements[0], exp.Select), name
            tree = statements[0]
            ctes = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
            tables = {t.name.lower() for t in tree.find_all(exp.Table)} - ctes
            assert tables, name
            assert all(t.startswith("mart_") for t in tables), (name, tables)


def test_reference_sql_runs_on_fixture():
    con = fixture_db()
    for name, check in checks().items():
        for state in STATES:
            columns, _ = run(con, check, state)
            assert columns == check["columns"], (name, state, columns)


def test_tiles_reproduce_worked_examples():
    con = fixture_db()
    items = checks()
    for (name, state), expected in WORKED_EXAMPLES.items():
        _, rows = run(con, items[name], state)
        assert len(rows) == 1, (name, state)
        assert round(float(rows[0][0]), 4) == expected, (name, state, rows)


def test_tiles_match_truth_templates():
    from hr_datagen import truth

    con = fixture_db()
    tiles = [c for c in checks().values() if c["columns"] == ["value"]]
    covered = [c for c in tiles if c.get("metric") in truth.METRICS]
    assert {c["metric"] for c in covered} == {
        "avg_weekly_overtime_hours",
        "missing_clock_out_rate",
        "absence_rate_weekly",
        "headcount",
        "voluntary_turnover_rate",
        "hires",
    }
    for check in covered:
        for state, filters in (("all", {}), ("south", {"site_id": "south"})):
            _, rows = run(con, check, state)
            expected = con.execute(truth.metric_sql(check["metric"], filters)).fetchone()[0]
            assert round(float(rows[0][0]), 4) == round(float(expected), 4), (
                check["worksheet"],
                state,
            )


def test_render_states():
    from tab import reference

    assert CHECKS.exists(), "tableau/parity/checks.yml does not exist"
    checks = reference.load()
    assert checks["states"]
    assert reference.render(RENDER_SQL, "all", checks) == (
        "select 1 from mart_x where (null is null or site_id = null) "
        "and d between date '2023-01-01' and date '2026-11-30' "
        "and m <= date '2026-11-01' and t = 'b'"
    )
    assert reference.render(RENDER_SQL, "south", checks) == (
        "select 1 from mart_x where ('south' is null or site_id = 'south') "
        "and d between date '2023-01-01' and date '2026-11-30' "
        "and m <= date '2026-11-01' and t = 'b'"
    )
    assert reference.render(RENDER_SQL, "south_q1_2025", checks) == (
        "select 1 from mart_x where ('south' is null or site_id = 'south') "
        "and d between date '2025-01-01' and date '2025-03-31' "
        "and m <= date '2025-03-01' and t = 'b'"
    )
    with pytest.raises(KeyError):
        reference.render(RENDER_SQL, "north", checks)
