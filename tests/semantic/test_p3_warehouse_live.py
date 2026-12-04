"""P3-T3 acceptance, live: the Snowflake session the server opens (docs/phases/P3.md). Each test
is marked `snowflake`: CI skips them and `make gate-p3` runs them with `-m snowflake`. They only
read. Nothing here prints a setting or a credential."""

from __future__ import annotations

import time
import uuid

import pytest

pytestmark = pytest.mark.xfail(strict=True)

DATABASE, SCHEMA = "TEST_SANDBOX", "ASSIGNMENT_ITAY"


def open_backend():
    from gates.sfconn import connection_name
    from semantic_mcp import warehouse

    return warehouse.connect(connection_name(), DATABASE, SCHEMA)


def parameter(backend, name: str) -> str:
    from semantic_mcp import warehouse

    columns, rows = warehouse.execute(
        backend, f"show parameters like '{name}' in session", limit=100
    )
    lower = [c.lower() for c in columns]
    return str(rows[0][lower.index("value")])


@pytest.mark.snowflake
def test_session_settings_live():
    from semantic_mcp import warehouse

    backend = open_backend()
    try:
        _, rows = warehouse.execute(
            backend, "select current_database(), current_schema()", limit=10
        )
        assert [str(v).upper() for v in rows[0]] == [DATABASE, SCHEMA]
        assert parameter(backend, "QUERY_TAG") == "semantic_mcp"
        assert parameter(backend, "WEEK_START") == "1"
        assert parameter(backend, "STATEMENT_TIMEOUT_IN_SECONDS") == "60"
        assert parameter(backend, "MULTI_STATEMENT_COUNT") == "1"
    finally:
        backend.close()


@pytest.mark.snowflake
def test_timeout_live():
    from semantic_mcp import warehouse

    backend = open_backend()
    try:
        with pytest.raises(warehouse.Timeout):
            warehouse.execute(backend, "select system$wait(5)", limit=10, timeout=2)
    finally:
        backend.close()


@pytest.mark.snowflake
def test_query_tag_recorded():
    from semantic_mcp import warehouse

    backend = open_backend()
    marker = f"p3_tag_{uuid.uuid4().hex[:12]}"
    try:
        warehouse.execute(backend, f"select '{marker}' as marker", limit=10)
        lookup = (
            "select query_tag from table(information_schema.query_history_by_session()) "
            f"where query_text ilike '%{marker}%' and query_text not ilike '%query_history%'"
        )
        tags: list = []
        for _ in range(15):
            _, rows = warehouse.execute(backend, lookup, limit=10)
            tags = [r[0] for r in rows]
            if tags:
                break
            time.sleep(2)
        assert tags == ["semantic_mcp"]
    finally:
        backend.close()


@pytest.mark.snowflake
def test_row_limit_live():
    from semantic_mcp import warehouse

    backend = open_backend()
    try:
        with pytest.raises(warehouse.TooManyRows):
            warehouse.execute(backend, "select * from mart_dim_date", limit=1000)
    finally:
        backend.close()
