"""P3-T6 acceptance, live: the server over stdio on Snowflake with the real layer
(docs/phases/P3.md). Test certifications for three glossary metrics are written into a temporary
copy of `semantic/hr.semantic.yml`; the real `semantic/certifications.yml` is never touched. Each
test is marked `snowflake`. They only read."""

from __future__ import annotations

import asyncio
import json
import sys

import pytest
import yaml
from oracle import LAYER, ROOT, load_yaml

pytestmark = pytest.mark.xfail(strict=True)

CERTIFIED = ("headcount", "transfers", "voluntary_turnover_rate")


def live_layer(tmp_path):
    from semantic_mcp import layer

    loaded = layer.load(LAYER)
    data = load_yaml(LAYER)
    for metric in data["metrics"]:
        metric["certified"] = (
            {"by": "Test", "on": "2026-12-04", "hash": layer.metric_hash(loaded, metric["id"])}
            if metric["id"] in CERTIFIED
            else None
        )
    path = tmp_path / "live.semantic.yml"
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    return path


def payload(result) -> dict:
    if getattr(result, "structured_content", None):
        return dict(result.structured_content)
    for block in result.content or []:
        if getattr(block, "text", None):
            return json.loads(block.text)
    return {}


def call(layer_path, calls):
    from gates.sfconn import connection_name
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def main():
        args = [
            "-m",
            "semantic_mcp.cli",
            "serve",
            "--layer",
            str(layer_path),
            "--connection",
            connection_name(),
        ]
        params = StdioServerParameters(command=sys.executable, args=args, cwd=ROOT)
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            return [await session.call_tool(name, arguments) for name, arguments in calls]

    return asyncio.run(main())


@pytest.mark.snowflake
def test_live_query_metric(tmp_path):
    from gates.sfconn import connect
    from hr_datagen import truth

    fact = next(
        f
        for f in load_yaml(ROOT / "spec" / "scenario.yml")["planted_facts"]
        if f["id"] == "headcount_jan_2023"
    )
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("use schema TEST_SANDBOX.ASSIGNMENT_ITAY")
        expected = truth.fact_value(conn, fact)
    finally:
        conn.close()
    (listed, answer) = call(
        live_layer(tmp_path),
        [
            ("list_metrics", {}),
            (
                "query_metric",
                {"metric": "headcount", "time_from": "2023-01-01", "time_to": "2023-01-31"},
            ),
        ],
    )
    assert sorted(m["id"] for m in payload(listed)["metrics"]) == sorted(CERTIFIED)
    data = payload(answer)
    assert not answer.is_error and data["sql"]
    assert data["rows"][0][data["columns"].index("value")] == expected


@pytest.mark.snowflake
def test_live_guardrails(tmp_path):
    results = call(
        live_layer(tmp_path),
        [
            ("run_sql", {"sql": "select * from core_employees"}),
            ("run_sql", {"sql": "select annualized_pay_usd from mart_fct_employee_month"}),
        ],
    )
    for result in results:
        assert result.is_error
        text = next(b.text for b in result.content if getattr(b, "text", None))
        assert text.startswith("refused:")
