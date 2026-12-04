"""Unit tests for semantic_mcp.warehouse and semantic_mcp.cli beyond the P3-T3 acceptance cases.
No Snowflake: the connector is faked."""

from __future__ import annotations

import os
import sys
import types

import pytest
from semantic_mcp import cli, warehouse


class Cursor:
    def __init__(self, conn):
        self.conn = conn
        self.description = [("X",)]

    def execute(self, sql, *args, **kwargs):
        self.conn.calls.append((sql, kwargs))
        return self

    def fetchone(self):
        return ("TEST_SANDBOX", "ASSIGNMENT_ITAY")

    def fetchmany(self, n):
        self.conn.fetched.append(n)
        return [(i,) for i in range(min(n, self.conn.rows))]

    def close(self):
        pass


class Connection:
    def __init__(self, rows=3):
        self.rows = rows
        self.calls: list = []
        self.fetched: list = []

    def cursor(self):
        return Cursor(self)

    def close(self):
        pass


def test_sign_in_output_goes_to_stderr(monkeypatch, capfd):
    import snowflake.connector

    conn = Connection()

    def connect(**kwargs):
        print("Initiating login request")
        os.write(1, b"native line\n")  # as native code would
        return conn

    monkeypatch.setattr(snowflake.connector, "connect", connect)
    backend = warehouse.connect("name", "TEST_SANDBOX", "ASSIGNMENT_ITAY")
    print("after")
    out, err = capfd.readouterr()
    assert "Initiating login request" in err and "Initiating" not in out
    assert "native line" in err
    assert out == "after\n"
    assert [sql for sql, _ in conn.calls] == ["select current_database(), current_schema()"]
    backend.close()


def test_session_settings(monkeypatch):
    import snowflake.connector

    seen: dict = {}

    def connect(**kwargs):
        seen.update(kwargs)
        return Connection()

    monkeypatch.setattr(snowflake.connector, "connect", connect)
    warehouse.connect("name", "TEST_SANDBOX", "ASSIGNMENT_ITAY").close()
    assert seen["session_parameters"] == {
        "QUERY_TAG": "semantic_mcp",
        "WEEK_START": 1,
        "STATEMENT_TIMEOUT_IN_SECONDS": 60,
        "MULTI_STATEMENT_COUNT": 1,
    }


@pytest.mark.parametrize(
    ("errno", "shown", "hidden"),
    [
        (2003, "002003: Object 'X' does not exist", None),
        (250001, "OperationalError 250001", "host.example"),
        (-1, "OperationalError", "host.example"),
    ],
)
def test_statement_error_text(errno, shown, hidden):
    from snowflake.connector.errors import OperationalError

    class Failing(Connection):
        def cursor(self):
            cursor = Cursor(self)

            def execute(sql, *args, **kwargs):
                text = "Object 'X' does not exist" if errno < 250000 and errno > 0 else ""
                raise OperationalError(msg=text or "could not reach host.example", errno=errno)

            cursor.execute = execute
            return cursor

    with pytest.raises(warehouse.WarehouseError) as failed:
        warehouse.execute(warehouse.Snowflake(Failing()), "select 1")
    assert str(failed.value).startswith(shown)
    if hidden:
        assert hidden not in str(failed.value)


def test_sql_error_text_joins_lines_and_is_capped():
    from snowflake.connector.errors import ProgrammingError

    def failing(message):
        class Failing(Connection):
            def cursor(self):
                cursor = Cursor(self)

                def execute(sql, *args, **kwargs):
                    raise ProgrammingError(msg=message, errno=904, sqlstate="42000")

                cursor.execute = execute
                return cursor

        with pytest.raises(warehouse.WarehouseError) as failed:
            warehouse.execute(warehouse.Snowflake(Failing()), "select nope")
        return str(failed.value)

    two_lines = "SQL compilation error: error line 1 at position 7\ninvalid identifier 'NOPE'"
    assert failing(two_lines) == (
        "000904 (42000): SQL compilation error: error line 1 at position 7 "
        "invalid identifier 'NOPE'"
    )
    assert len(failing("x" * 1000)) == 300


def test_sign_in_failure_hides_the_message(monkeypatch):
    import snowflake.connector

    def connect(**kwargs):
        raise RuntimeError("could not reach account-xyz.example")

    monkeypatch.setattr(snowflake.connector, "connect", connect)
    with pytest.raises(warehouse.WarehouseError) as failed:
        warehouse.connect("name", "TEST_SANDBOX", "ASSIGNMENT_ITAY")
    assert "account-xyz" not in str(failed.value)


def test_execute_fetches_limit_plus_one_and_caps_timeout():
    conn = Connection(rows=50)
    backend = warehouse.Snowflake(conn)
    columns, rows = warehouse.execute(backend, "select 1", limit=50, timeout=600)
    assert columns == ["X"] and len(rows) == 50
    assert conn.fetched == [51]
    assert conn.calls[-1][1]["_statement_params"] == {"STATEMENT_TIMEOUT_IN_SECONDS": 60}
    warehouse.execute(backend, "select 1", limit=50, timeout=2)
    assert conn.calls[-1][1]["_statement_params"] == {"STATEMENT_TIMEOUT_IN_SECONDS": 2}
    with pytest.raises(warehouse.TooManyRows):
        warehouse.execute(backend, "select 1", limit=49)


def test_duckdb_timeout_and_errors(tmp_path):
    (tmp_path / "mart_t.csv").write_text("a,b\n1,x\n2,y\n")
    backend = warehouse.DuckDB([tmp_path])
    assert warehouse.execute(backend, "select a from mart_t order by a") == (["a"], [(1,), (2,)])
    with pytest.raises(warehouse.Timeout):
        warehouse.execute(
            backend,
            "select sum(a.range * b.range) from range(100000) a, range(100000) b",
            timeout=1,
        )
    with pytest.raises(warehouse.WarehouseError):
        warehouse.execute(backend, "select nope from mart_t")
    backend.close()


def test_cli_dispatches_the_rest_of_the_line(monkeypatch):
    seen: list = []
    fake = types.ModuleType("semantic_mcp.compiler")
    fake.main = lambda argv: seen.append(argv) or 3
    monkeypatch.setitem(sys.modules, "semantic_mcp.compiler", fake)
    assert cli.main(["compile", "--layer", "x.yml", "--help"]) == 3
    assert seen == [["--layer", "x.yml", "--help"]]


def test_cli_missing_module(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "semantic_mcp.certify", None)  # import fails
    assert cli.main(["certify"]) == 1
    err = capsys.readouterr().err
    assert err.count("\n") == 1 and "certify" in err


def test_cli_unknown_command():
    with pytest.raises(SystemExit) as done:
        cli.main(["nope"])
    assert done.value.code == 2
