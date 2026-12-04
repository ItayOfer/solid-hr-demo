"""P3-T6 acceptance: the MCP server over stdio, and `certify` (docs/phases/P3.md, "MCP tools").
No Snowflake, Tableau or LLM: the server runs on the DuckDB backend with the mini layer.

The contract:
- `python -m semantic_mcp.cli serve --layer PATH --duckdb DIR [--duckdb DIR]` serves the four tools
  over stdio. A tool's JSON object comes back as structured content (or as one JSON text block).
  `rows` is a list of lists in `columns` order.
- A refusal comes back as an error result (`is_error`) whose first text block starts with
  `not certified:`, `refused:`, `bad request:`, `timeout:` or `too many rows:`.
- `notes` is a list of sentences; when the privacy rule hides rows, one of them says so, with the
  words "hidden" and "privacy". The compiler's `PrivacyRefused` comes back as `refused:`.
- `query_metric` takes the request's fields as its arguments (`metric`, `group_by`, `filters`,
  `time_from`, `time_to`, `time_grain`).
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys

import pytest
import yaml
from oracle import FIXTURE_DIRS, MINI_LAYER, ROOT, load_yaml

pytestmark = pytest.mark.xfail(strict=True)

CERTIFIED = ("avg_pay_change_pct", "headcount", "overtime_hours", "voluntary_turnover_rate")
STALE = "transfers"
TURNOVER = {
    "metric": "voluntary_turnover_rate",
    "filters": [{"dimension": "site", "op": "eq", "values": ["south"]}],
    "time_from": "2025-01-01",
    "time_to": "2025-01-31",
}


def certified_layer(tmp_path):
    """The mini layer with four metrics certified, one with a stale hash, the rest not."""
    from semantic_mcp import layer

    loaded = layer.load(MINI_LAYER)
    data = load_yaml(MINI_LAYER)
    for metric in data["metrics"]:
        if metric["id"] in CERTIFIED:
            metric["certified"] = {
                "by": "Test",
                "on": "2026-12-04",
                "hash": layer.metric_hash(loaded, metric["id"]),
            }
        elif metric["id"] == STALE:
            metric["certified"] = {"by": "Test", "on": "2026-12-04", "hash": "sha256:stale"}
    path = tmp_path / "certified.semantic.yml"
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    return path


def server_args(layer_path):
    args = ["-m", "semantic_mcp.cli", "serve", "--layer", str(layer_path)]
    for folder in FIXTURE_DIRS:
        args += ["--duckdb", str(folder)]
    return args


def payload(result) -> dict:
    if getattr(result, "structured_content", None):
        return dict(result.structured_content)
    for block in result.content or []:
        if getattr(block, "text", None):
            return json.loads(block.text)
    return {}


def error_text(result) -> str:
    assert result.is_error, f"expected an error, got {payload(result)}"
    return next(block.text for block in result.content if getattr(block, "text", None))


def with_session(layer_path, body):
    """Run `body(session, init)` against the server over stdio."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def main():
        params = StdioServerParameters(
            command=sys.executable, args=server_args(layer_path), cwd=ROOT
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            init = await session.initialize()
            return await body(session, init)

    return asyncio.run(main())


def value(result) -> float:
    data = payload(result)
    return data["rows"][0][data["columns"].index("value")]


def test_server_lists_four_tools(tmp_path):
    async def body(session, init):
        return (await session.list_tools()).tools

    tools = {t.name: t for t in with_session(certified_layer(tmp_path), body)}
    assert set(tools) == {"list_metrics", "describe_metric", "query_metric", "run_sql"}
    for tool in tools.values():
        assert tool.description and tool.input_schema.get("type") == "object", tool.name
    assert "metric" in tools["describe_metric"].input_schema.get("properties", {})
    assert "metric" in tools["query_metric"].input_schema.get("properties", {})
    assert "sql" in tools["run_sql"].input_schema.get("properties", {})


def test_list_metrics_only_certified(tmp_path):
    async def body(session, init):
        return payload(await session.call_tool("list_metrics", {}))

    listed = with_session(certified_layer(tmp_path), body)
    assert sorted(m["id"] for m in listed["metrics"]) == sorted(CERTIFIED)
    assert "data_through" in listed


def test_uncertified_metric_refused(tmp_path):
    async def body(session, init):
        return [
            await session.call_tool("describe_metric", {"metric": "late_arrival_rate"}),
            await session.call_tool("query_metric", {"metric": "late_arrival_rate"}),
            await session.call_tool("query_metric", {"metric": STALE}),
        ]

    for result in with_session(certified_layer(tmp_path), body):
        assert error_text(result).startswith("not certified:")


def test_query_metric_returns_rows_and_sql(tmp_path):
    from semantic_mcp import compiler, layer

    path = certified_layer(tmp_path)

    async def body(session, init):
        return await session.call_tool("query_metric", TURNOVER)

    result = with_session(path, body)
    assert not result.is_error
    data = payload(result)
    assert data["metric"] == "voluntary_turnover_rate" and data["unit"] == "percent"
    assert data["certified"]["by"] == "Test"
    assert data["sql"] == compiler.compile(layer.load(path), TURNOVER)
    assert round(value(result), 4) == 0.2857 and data["row_count"] == 1
    assert "notes" in data


def test_invalid_inputs_rejected(tmp_path):
    async def body(session, init):
        results = [
            await session.call_tool("query_metric", {"metric": "no_such_metric"}),
            await session.call_tool(
                "query_metric", {"metric": "headcount", "group_by": ["no_such_dimension"]}
            ),
            await session.call_tool(
                "query_metric", {"metric": "headcount", "time_from": "not a date"}
            ),
            await session.call_tool("query_metric", {"metric": 5}),
            await session.call_tool("describe_metric", {}),
        ]
        alive = await session.call_tool("list_metrics", {})
        return results, alive

    results, alive = with_session(certified_layer(tmp_path), body)
    for result in results:
        assert error_text(result).startswith("bad request:")
    assert not alive.is_error


def test_run_sql_guarded(tmp_path):
    async def body(session, init):
        return {
            sql: await session.call_tool("run_sql", {"sql": sql})
            for sql in (
                "select * from core_employees",
                "select email from mart_fct_employee_month",
                "select pay_change_pct from mart_fct_lifecycle_event",
                "select 1; select 2",
                "select site_id, count(*) as n from mart_fct_employee_month "
                "group by site_id order by site_id",
            )
        }

    results = with_session(certified_layer(tmp_path), body)
    *refusals, ok = results.values()
    for result in refusals:
        assert error_text(result).startswith("refused:")
    data = payload(ok)
    assert data["label"].startswith("ad hoc")
    assert data["sql"] and data["row_count"] == 2
    assert [row[0] for row in data["rows"]] == ["north", "south"]


def test_person_level_pay_refused(tmp_path):
    example = next(m for m in load_yaml(MINI_LAYER)["metrics"] if m["id"] == "avg_pay_change_pct")

    async def body(session, init):
        person = await session.call_tool(
            "query_metric",
            {
                "metric": "avg_pay_change_pct",
                "filters": [{"dimension": "employee", "op": "eq", "values": [10]}],
            },
        )
        small = await session.call_tool("query_metric", example["example"]["request"])
        return person, small

    person, small = with_session(certified_layer(tmp_path), body)
    assert error_text(person).startswith("refused:")
    data = payload(small)
    assert not small.is_error and data["rows"] == [] and data["row_count"] == 0
    assert isinstance(data["notes"], list)
    assert any("hidden" in n.lower() and "privacy" in n.lower() for n in data["notes"]), data[
        "notes"
    ]


def test_instructions_cover_behaviour(tmp_path):
    async def body(session, init):
        return init.instructions or ""

    text = with_session(certified_layer(tmp_path), body).lower()
    for phrase in (
        "certified",
        "sql",
        "assum",
        "pay",
        "contact",
        "ad hoc",
        "data_through",
        "mart_dim_company_event",
    ):
        assert phrase in text, phrase


def test_cli_compile_matches_server(tmp_path):
    path = certified_layer(tmp_path)

    async def body(session, init):
        return payload(await session.call_tool("query_metric", TURNOVER))

    served = with_session(path, body)["sql"]
    printed = subprocess.run(
        [
            sys.executable,
            "-m",
            "semantic_mcp.cli",
            "compile",
            "--layer",
            str(path),
            "--metric",
            "voluntary_turnover_rate",
            "--filter",
            "site=eq:south",
            "--from",
            "2025-01-01",
            "--to",
            "2025-01-31",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert printed.returncode == 0, printed.stderr[-500:]
    assert printed.stdout.strip() == served.strip()


def test_certify_refuses_without_tty():
    target = ROOT / "semantic" / "certifications.yml"
    before = target.read_bytes() if target.exists() else None
    done = subprocess.run(
        [sys.executable, "-m", "semantic_mcp.cli", "certify", "--metric", "headcount"],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 1
    assert "terminal" in (done.stdout + done.stderr).lower()
    after = target.read_bytes() if target.exists() else None
    assert after == before
