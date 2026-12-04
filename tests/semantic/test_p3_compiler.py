"""P3-T2 acceptance: the SQL compiler (docs/phases/P3.md; semantics: semantic/README.md).

The contract: `semantic_mcp.compiler.compile(layer, request, enforce_privacy=True)` takes a layer
from `semantic_mcp.layer.load` and a request as a mapping, and returns one SELECT as text. The text
is in sqlglot's canonical Snowflake form (parsing it and generating it again with sqlglot in the
Snowflake dialect returns it unchanged) and names its tables unqualified. Each snapshot file is that
text plus a final newline. A bad request raises `semantic_mcp.compiler.RequestError`; one the
privacy rule refuses raises its subclass `semantic_mcp.compiler.PrivacyRefused`. The SQL runs
in DuckDB on the glossary fixture plus tests/semantic/fixtures/dims/. No Snowflake, Tableau or LLM.
"""

from __future__ import annotations

import copy

import pytest
from oracle import (
    GLOSSARY_ORACLE,
    MINI_LAYER,
    REQUEST_ORACLE,
    SNAPSHOTS,
    fixture_db,
    glossary,
    requests,
    run,
    same_rows,
    value_of,
)

pytestmark = pytest.mark.xfail(strict=True)


def mini():
    from semantic_mcp import layer

    return layer.load(MINI_LAYER)


def compiled(request, privacy=True):
    from semantic_mcp import compiler

    return compiler.compile(mini(), request, enforce_privacy=privacy)


def test_worked_examples_on_fixture():
    from oracle import load_yaml

    data = load_yaml(MINI_LAYER)
    expected = {m: g["worked_example"]["expected"] for m, g in glossary().items()}
    assert len(data["metrics"]) == 10
    for metric in data["metrics"]:
        columns, rows = run(fixture_db(), compiled(metric["example"]["request"], privacy=False))
        value = value_of(columns, rows)
        assert value is not None and round(value, 4) == expected[metric["id"]], metric["id"]
        assert metric["id"] in GLOSSARY_ORACLE


def test_requests_match_oracle_on_fixture():
    listed = requests()
    assert len(listed) == 12 and {r["id"] for r in listed} == set(REQUEST_ORACLE)
    for item in listed:
        sql = compiled(item["request"], privacy=item.get("privacy", True))
        got_columns, got_rows = run(fixture_db(), sql)
        want_columns, want_rows = run(fixture_db(), REQUEST_ORACLE[item["id"]])
        assert got_columns == want_columns, item["id"]
        assert same_rows(got_rows, want_rows), (item["id"], got_rows, want_rows)


def test_snapshots():
    listed = requests()
    assert SNAPSHOTS.is_dir(), "tests/semantic/snapshots/ does not exist yet"
    files = sorted(p.name for p in SNAPSHOTS.glob("*.sql"))
    assert files == sorted(f"{r['id']}.sql" for r in listed)
    for item in listed:
        sql = compiled(item["request"], privacy=item.get("privacy", True))
        assert sql + "\n" == (SNAPSHOTS / f"{item['id']}.sql").read_text(), item["id"]


def test_same_request_same_sql():
    request = {
        "metric": "overtime_hours",
        "group_by": ["department", "site"],
        "filters": [
            {"dimension": "site", "op": "in", "values": ["north", "south"]},
            {"dimension": "pay_basis", "op": "eq", "values": ["hourly"]},
        ],
        "time_from": "2025-01-01",
        "time_to": "2025-02-28",
        "time_grain": "month",
    }
    first = compiled(request)
    assert compiled(copy.deepcopy(request)) == first
    swapped = copy.deepcopy(request)
    swapped["filters"] = list(reversed(swapped["filters"]))
    assert compiled(swapped) == first
    reordered = copy.deepcopy(request)
    reordered["group_by"] = ["site", "department"]
    columns, _ = run(fixture_db(), compiled(reordered))
    assert columns[:2] == ["site", "department"]


def test_bad_requests_refused():
    from semantic_mcp.compiler import PrivacyRefused, RequestError

    assert issubclass(PrivacyRefused, RequestError)
    bad = [
        {"metric": "no_such_metric"},
        {"metric": "transfers", "group_by": ["manager"]},  # not one of its dimensions
        {
            "metric": "headcount",
            "filters": [{"dimension": "site", "op": "eq", "values": ["South"]}],
        },
        {"metric": "headcount", "time_grain": "week"},  # a monthly metric
        {"metric": "headcount", "time_from": "2025-02-01", "time_to": "2025-01-01"},
        {
            "metric": "headcount",
            "filters": [{"dimension": "site", "op": "between", "values": ["a", "b"]}],
        },
    ]
    for request in bad:
        with pytest.raises(RequestError) as caught:
            compiled(request)
        assert not isinstance(caught.value, PrivacyRefused), request
    # A person as a group or filter of a pay metric is a privacy refusal, not a bad request.
    person = [
        {
            "metric": "avg_pay_change_pct",
            "filters": [{"dimension": "employee", "op": "eq", "values": [10]}],
        },
        {"metric": "avg_pay_change_pct", "group_by": ["employee"]},
    ]
    for request in person:
        with pytest.raises(PrivacyRefused):
            compiled(request)
    # An unknown value gets a hint: the closest value or label.
    with pytest.raises(RequestError) as caught:
        compiled(
            {
                "metric": "headcount",
                "filters": [{"dimension": "site", "op": "eq", "values": ["South"]}],
            }
        )
    assert "did you mean" in str(caught.value) and "south" in str(caught.value)


def test_sql_is_canonical_select_on_marts():
    import sqlglot
    from sqlglot import exp

    assert SNAPSHOTS.is_dir() and len(list(SNAPSHOTS.glob("*.sql"))) == 12
    for path in sorted(SNAPSHOTS.glob("*.sql")):
        sql = path.read_text()
        statements = sqlglot.parse(sql, read="snowflake")
        assert len(statements) == 1, path.name
        tree = statements[0]
        assert isinstance(tree, (exp.Select, exp.Union)), path.name
        ctes = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
        tables = {t.name.lower() for t in tree.find_all(exp.Table)} - ctes
        assert tables and all(t.startswith("mart_") for t in tables), (path.name, tables)
        assert tree.sql(dialect="snowflake") == sql.strip(), f"{path.name} is not in canonical form"


def test_pay_metric_hides_small_groups():
    from oracle import load_yaml

    example = next(m for m in load_yaml(MINI_LAYER)["metrics"] if m["id"] == "avg_pay_change_pct")
    request = example["example"]["request"]
    columns, rows = run(fixture_db(), compiled(request, privacy=False))
    assert round(value_of(columns, rows), 4) == 0.11
    assert "group_size" in columns
    columns, rows = run(fixture_db(), compiled(request, privacy=True))
    assert rows == []  # 2 people, under the mini layer's minimum of 3
    # The whole total covers the 4 people with a pay change (hires and exits have none): shown.
    columns, rows = run(fixture_db(), compiled({"metric": "avg_pay_change_pct"}, privacy=True))
    assert len(rows) == 1 and rows[0][columns.index("group_size")] == 4.0
