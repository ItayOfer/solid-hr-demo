"""Unit tests for semantic_mcp.server beyond the P3-T6 acceptance cases. No Snowflake: the
service runs on DuckDB over the glossary fixture, with the mini layer certified in a temporary
folder."""

from __future__ import annotations

import asyncio
import datetime as dt
import decimal
import json
import sys
import textwrap
from pathlib import Path

import pytest
import yaml
from semantic_mcp import guard, layer, server, warehouse
from semantic_mcp.server import Service

ROOT = Path(__file__).resolve().parents[3]
MINI = ROOT / "tests" / "semantic" / "fixtures" / "mini.semantic.yml"
FIXTURE_DIRS = (
    ROOT / "spec" / "fixtures" / "glossary",
    ROOT / "tests" / "semantic" / "fixtures" / "dims",
)
CERTIFIED = ("avg_pay_change_pct", "headcount", "voluntary_turnover_rate")


def certified_path(tmp_path: Path, stale: str | None = None) -> Path:
    loaded = layer.load(MINI)
    data = yaml.safe_load(MINI.read_text())
    for metric in data["metrics"]:
        if metric["id"] in CERTIFIED:
            metric["certified"] = {
                "by": "Test",
                "on": "2026-12-04",
                "hash": layer.metric_hash(loaded, metric["id"]),
            }
        elif metric["id"] == stale:
            metric["certified"] = {"by": "Test", "on": "2026-12-04", "hash": "sha256:old"}
    path = tmp_path / "certified.semantic.yml"
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    return path


class Opener:
    """Opens DuckDB on the fixture, counting calls; can fail the first `failures` times."""

    def __init__(self, failures: int = 0) -> None:
        self.calls = 0
        self.failures = failures

    def __call__(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise warehouse.WarehouseError("could not open the test warehouse")
        return warehouse.DuckDB(FIXTURE_DIRS)


@pytest.fixture
def opener() -> Opener:
    return Opener()


@pytest.fixture
def service(tmp_path, opener) -> Service:
    return Service(layer.load(certified_path(tmp_path, stale="transfers")), opener)


def failure(call) -> str:
    with pytest.raises(server.ToolFailure) as caught:
        call()
    return str(caught.value)


# --- values -------------------------------------------------------------------------------------


def test_values_become_json():
    assert server.json_value(decimal.Decimal("0.25")) == 0.25
    assert isinstance(server.json_value(decimal.Decimal("3")), float)
    assert server.json_value(dt.date(2025, 1, 31)) == "2025-01-31"
    assert server.json_value(dt.datetime(2025, 1, 31, 8, 30)) == "2025-01-31T08:30:00"
    assert server.json_value(float("nan")) is None
    assert server.json_value(decimal.Decimal("NaN")) is None
    assert server.json_value(b"\x01\xff") == "01ff"
    assert server.json_value(True) is True and server.json_value(7) == 7
    result = server.table_result(["SITE_ID", "N"], [("north", decimal.Decimal("2"))])
    assert result == {"columns": ["site_id", "n"], "rows": [["north", 2.0]], "row_count": 1}
    json.dumps(result)


# --- the layer only, until the first query ------------------------------------------------------


def test_list_and_describe_read_only_the_layer(service, opener):
    listed = service.list_metrics()
    assert [m["id"] for m in listed["metrics"]] == sorted(CERTIFIED)
    assert listed["data_through"] == "2025-03-23"
    headcount = next(m for m in listed["metrics"] if m["id"] == "headcount")
    assert headcount["time_grains"] == ["month", "quarter", "year"]
    described = service.describe_metric("voluntary_turnover_rate")
    assert described["certified"]["by"] == "Test" and described["formula"]["numerator"]
    assert any(d["values"] for d in described["dimensions"])
    assert opener.calls == 0


def test_backend_opens_once_on_first_query(service, opener):
    service.query_metric({"metric": "headcount"})
    service.run_sql("select count(*) as n from mart_fct_employee_month")
    assert opener.calls == 1


def test_backend_open_failure_is_refused_then_retried(tmp_path):
    opener = Opener(failures=1)
    service = Service(layer.load(certified_path(tmp_path)), opener)
    assert failure(lambda: service.query_metric({"metric": "headcount"})).startswith("refused:")
    assert service.query_metric({"metric": "headcount"})["row_count"] == 1
    assert opener.calls == 2


# --- certified only -----------------------------------------------------------------------------


def test_stale_and_uncertified_say_why(service):
    stale = failure(lambda: service.describe_metric("transfers"))
    assert stale.startswith("not certified:") and "changed" in stale
    missing = failure(lambda: service.query_metric({"metric": "late_arrival_rate"}))
    assert missing.startswith("not certified:") and "has not been certified" in missing


def test_unknown_metric_hints_a_certified_one(service):
    text = failure(lambda: service.describe_metric("headcont"))
    assert text.startswith("bad request:") and "'headcount'" in text
    assert failure(lambda: service.describe_metric(None)).startswith("bad request:")
    assert failure(lambda: service.describe_metric("  ")).startswith("bad request:")


# --- the guard on every statement ---------------------------------------------------------------


def test_compiled_sql_runs_only_as_the_guard_returns_it(service, monkeypatch):
    seen = []

    def check(sql, policy):
        seen.append(policy.fallback)
        return "select 42 as value"

    monkeypatch.setattr(guard, "check", check)
    data = service.query_metric({"metric": "headcount"})
    assert seen == [False]
    assert data["sql"] == "select 42 as value" and data["rows"] == [[42]]
    data = service.run_sql("select 1")
    assert seen == [False, True] and data["rows"] == [[42]]


def test_any_guard_exception_is_a_refusal(service, monkeypatch):
    def check(sql, policy):
        raise RuntimeError("boom")

    monkeypatch.setattr(guard, "check", check)
    assert failure(lambda: service.query_metric({"metric": "headcount"})).startswith("refused:")
    assert failure(lambda: service.run_sql("select 1")).startswith("refused:")


def test_run_sql_refuses_pay_and_needs_text(service):
    assert failure(
        lambda: service.run_sql("select avg(pay_change_pct) from mart_fct_lifecycle_event")
    ).startswith("refused:")
    for sql in (None, 5, "", ["select 1"]):
        assert failure(lambda sql=sql: service.run_sql(sql)).startswith("bad request:")


def test_run_sql_answer_is_labelled(service):
    data = service.run_sql("select site_id from mart_dim_site order by site_id")
    assert data["label"] == "ad hoc: not a certified metric"
    assert data["columns"] == ["site_id"] and data["data_through"] == "2025-03-23"


# --- warehouse errors ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "prefix"),
    [
        (warehouse.TooManyRows("the result has more than 1000 rows"), "too many rows:"),
        (warehouse.Timeout("the statement ran past 60 seconds"), "timeout:"),
        (warehouse.WarehouseError("no such column"), "bad request:"),
    ],
)
def test_warehouse_errors_have_prefixes(service, monkeypatch, error, prefix):
    def execute(*args, **kwargs):
        raise error

    monkeypatch.setattr(warehouse, "execute", execute)
    assert failure(lambda: service.run_sql("select 1")).startswith(prefix)


def test_a_failing_metric_statement_is_refused(service, monkeypatch):
    def execute(*args, **kwargs):
        raise warehouse.WarehouseError("object does not exist")

    monkeypatch.setattr(warehouse, "execute", execute)
    assert failure(lambda: service.query_metric({"metric": "headcount"})).startswith("refused:")


def test_unexpected_errors_keep_a_prefix():
    def boom():
        raise KeyError("secret detail")

    result = server._answer("run_sql", boom)
    assert result.is_error
    text = result.content[0].text
    assert text.startswith("refused:") and "secret detail" not in text


# --- notes --------------------------------------------------------------------------------------


def test_query_notes(service):
    data = service.query_metric(
        {"metric": "headcount", "time_from": "2025-01-01", "time_to": "2025-02-28"}
    )
    notes = " ".join(data["notes"])
    assert "2025-03-23" in notes and "snapshot" in notes.lower() and "2025-02-01" in notes
    assert data["data_through"] == "2025-03-23"
    grained = service.query_metric({"metric": "headcount", "time_grain": "quarter"})
    assert "per quarter" in " ".join(grained["notes"])


def test_pay_metric_notes(service):
    described = service.describe_metric("avg_pay_change_pct")
    notes = " ".join(described["notes"]).lower()
    assert "hidden" in notes and "privacy" in notes and "employee" in notes
    data = service.query_metric({"metric": "avg_pay_change_pct"})
    assert "group_size" in data["columns"]
    assert any("privacy" in n for n in data["notes"])


def test_instructions_name_the_data_through_date(service):
    text = service.instructions()
    assert "2025-03-23" in text and "mart_dim_company_event" in text


# --- over stdio: stray output during sign-in never reaches the protocol -------------------------


SCRIPT = """
import os, sys
from semantic_mcp import layer, server, warehouse

def noisy_open():
    print("sign-in message from python")
    os.write(1, b"sign-in message from native code\\n")
    return warehouse.DuckDB({dirs!r})

service = server.Service(layer.load({layer!r}), noisy_open)
server.build(service).run("stdio")
"""


def test_output_while_opening_goes_to_stderr(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    script = tmp_path / "serve.py"
    script.write_text(
        textwrap.dedent(
            SCRIPT.format(dirs=[str(d) for d in FIXTURE_DIRS], layer=str(certified_path(tmp_path)))
        )
    )
    errlog = tmp_path / "stderr.txt"

    async def main():
        params = StdioServerParameters(command=sys.executable, args=[str(script)], cwd=ROOT)
        with errlog.open("w") as err:
            async with (
                stdio_client(params, errlog=err) as (read, write),
                ClientSession(read, write) as session,
            ):
                await session.initialize()
                first = await session.call_tool("query_metric", {"metric": "headcount"})
                second = await session.call_tool("list_metrics", {})
                return first, second

    first, second = asyncio.run(main())
    assert not first.is_error and first.structured_content["row_count"] == 1
    assert not second.is_error
    logged = errlog.read_text()
    assert "sign-in message from python" in logged
    assert "sign-in message from native code" in logged


# --- after review of #99 ------------------------------------------------------------------------


def stdio(layer_path: Path, calls):
    """Run `(tool, arguments)` calls against `semantic-mcp serve` on the fixture over stdio."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    args = ["-m", "semantic_mcp.cli", "serve", "--layer", str(layer_path)]
    for folder in FIXTURE_DIRS:
        args += ["--duckdb", str(folder)]

    async def main():
        params = StdioServerParameters(command=sys.executable, args=args, cwd=ROOT)
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            return [await session.call_tool(name, arguments) for name, arguments in calls]

    return asyncio.run(main())


def test_describe_every_certified_metric_over_stdio(tmp_path):
    path = certified_path(tmp_path)
    examples = {m.id: m.example for m in layer.load(path).metrics if m.id in CERTIFIED}
    # The examples carry dates, which YAML reads as date objects.
    assert any(isinstance(e.request.get("time_from"), dt.date) for e in examples.values())
    results = stdio(path, [("describe_metric", {"metric": m}) for m in CERTIFIED])
    for metric_id, result in zip(CERTIFIED, results, strict=True):
        assert not result.is_error, result.content[0].text
        data = result.structured_content
        assert data["id"] == metric_id
        request = data["example_request"]
        if "time_from" in request:
            dt.date.fromisoformat(request["time_from"])


def test_unknown_arguments_refused_over_stdio(tmp_path):
    turnover = {"metric": "voluntary_turnover_rate"}
    south = [{"dimension": "site", "op": "eq", "values": ["south"]}]
    results = stdio(
        certified_path(tmp_path),
        [
            ("query_metric", {**turnover, "filter": south}),
            ("query_metric", {**turnover, "groupby": ["site"]}),
            ("query_metric", {**turnover, "from": "2025-01-01"}),
            ("list_metrics", {"verbose": True}),
            ("query_metric", turnover),
        ],
    )
    *refused, ok = results
    for result, name in zip(refused, ("filter", "groupby", "from", "verbose"), strict=True):
        text = result.content[0].text
        assert result.is_error and text.startswith("bad request:"), text
        assert f"'{name}'" in text
    assert "filters" in refused[0].content[0].text
    assert not ok.is_error


def test_dates_out_of_range_are_bad_requests(service):
    for request in (
        {"metric": "headcount", "time_from": "9999-12-31"},
        {"metric": "voluntary_turnover_rate", "time_from": "9999-12-31"},
        {"metric": "voluntary_turnover_rate", "time_from": "9999-12-02", "time_to": "9999-12-31"},
    ):
        text = failure(lambda request=request: service.query_metric(request))
        assert text.startswith("bad request:") and "9999-12" in text, text
    # A far end that the range clamps away is fine.
    data = service.query_metric({"metric": "headcount", "time_to": "9999-12-31"})
    assert data["row_count"] == 1


def test_list_metrics_lists_queryable_tables_without_protected_columns(service):
    tables = {t["name"]: t for t in service.list_metrics()["tables"]}
    assert tables and all(name.startswith("mart_") for name in tables)
    assert "core_employees" not in tables
    protected = service.sql_policy.protected_names()
    for table in tables.values():
        assert table["description"]
        names = {c["name"] for c in table["columns"]}
        assert not names & protected and all(c["description"] for c in table["columns"])
    assert "site_id" in {c["name"] for c in tables["mart_fct_employee_month"]["columns"]}
    lifecycle = {c["name"] for c in tables["mart_fct_lifecycle_event"]["columns"]}
    assert "pay_change_pct" not in lifecycle


def test_input_schemas_are_complete(service):
    def arrays(schema):
        if isinstance(schema, dict):
            if schema.get("type") == "array":
                yield schema
            for value in schema.values():
                yield from arrays(value)
        elif isinstance(schema, list):
            for value in schema:
                yield from arrays(value)

    tools = {t.name: t for t in asyncio.run(server.build(service).list_tools())}
    for tool in tools.values():
        for schema in arrays(tool.input_schema):
            assert "items" in schema, tool.name
    query = tools["query_metric"].input_schema["properties"]
    assert query["time_grain"]["enum"] == ["day", "week", "month", "quarter", "year"]
    assert query["filters"]["items"]["properties"]["op"]["enum"][0] == "eq"


def test_answers_over_the_size_cap_are_refused(service, monkeypatch):
    monkeypatch.setattr(server, "MAX_ANSWER_BYTES", 200)
    result = server._answer("run_sql", lambda: service.run_sql("select site_id from mart_dim_site"))
    assert result.is_error and result.content[0].text.startswith("too many rows:")


def test_ok_writes_dates_and_decimals():
    result = server._ok({"on": dt.date(2025, 1, 1), "n": decimal.Decimal("1.5")})
    assert result.structured_content == {"on": "2025-01-01", "n": 1.5}


def test_privacy_note_reads_true_when_rows_are_missing(service):
    assert "may be hidden rather than absent" in service._privacy_note()
    empty = service._privacy_note(empty=True)
    assert "nothing matched" in empty and "hidden" in empty and "privacy" in empty


def test_sqlglot_logger_is_silenced(service):
    import logging

    server.build(service)
    assert not logging.getLogger("sqlglot").isEnabledFor(logging.CRITICAL)
