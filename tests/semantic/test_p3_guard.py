"""P3-T3 acceptance: the guardrails and the warehouse access (docs/phases/P3.md, decision 6 and
"Guardrail policy"). No Snowflake, Tableau or LLM: the Snowflake connector is faked.

The contract:
- `semantic_mcp.guard.Policy(database, schema, queryable_prefix="mart_", protected={}, columns={},
  fallback=False)`: `protected` maps a column name to its privacy (`personal`, `contact` or `pay`);
  `columns` maps a table name to its column names, so `*` can be checked; `fallback=True` also
  refuses pay columns (the `run_sql` tool). Names compare case-insensitively.
- `guard.check(sql, policy)` returns the SQL to run (regenerated from the checked tree in the
  Snowflake dialect) or raises `guard.Refused` with the reason.
- `semantic_mcp.warehouse.connect(connection_name, database, schema)` calls
  `snowflake.connector.connect(connection_name=…, database=…, schema=…, session_parameters={…})`
  (looked up on the module at call time), then runs one statement,
  `select current_database(), current_schema()`, and nothing else, and raises
  `warehouse.WarehouseError` (closing the connection) if they differ. The backend it returns has
  `close()`.
- `warehouse.DuckDB(dirs)` loads every CSV in each folder as a table.
- `warehouse.execute(backend, sql, limit=1000, timeout=60)` returns `(columns, rows)` and raises
  `warehouse.TooManyRows` above `limit` rows and `warehouse.Timeout` when the statement times out
  (Snowflake error 630, or the connector's own cancellation).
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.xfail(strict=True)

LIFECYCLE = [
    "lifecycle_event_id",
    "employee_id",
    "event_date",
    "event_type",
    "site_id",
    "pay_change_pct",
]
COLUMNS = {
    "core_employees": ["employee_id", "first_name", "email"],
    "mart_dim_site": ["site_id", "site_name"],
    "mart_fct_employee_month": ["employee_id", "month_start_date", "site_id", "annualized_pay_usd"],
    "mart_fct_lifecycle_event": LIFECYCLE,
    "mart_fct_employee_day": ["employee_id", "work_date", "site_id"],
    "mart_dim_person_test": ["employee_id", "first_name"],  # a mart with a personal column
}
PROTECTED = {
    "first_name": "personal",
    "email": "contact",
    "phone_number": "contact",
    "annualized_pay_usd": "pay",
    "pay_change_pct": "pay",
}


def policy(fallback: bool = True):
    from semantic_mcp import guard

    return guard.Policy(
        database="TEST_SANDBOX",
        schema="ASSIGNMENT_ITAY",
        queryable_prefix="mart_",
        protected=PROTECTED,
        columns=COLUMNS,
        fallback=fallback,
    )


def refused(sql: str, fallback: bool = True) -> bool:
    from semantic_mcp import guard

    try:
        guard.check(sql, policy(fallback))
    except guard.Refused:
        return True
    return False


def assert_all_refused(statements: list[str], fallback: bool = True) -> None:
    passed = [s for s in statements if not refused(s, fallback)]
    assert not passed, f"not refused: {passed}"


def test_allows_plain_selects():
    from semantic_mcp import guard

    allowed = [
        "select site_id, count(*) as n from mart_fct_employee_month group by site_id",
        'select "SITE_ID" from "MART_DIM_SITE"',
        "Select Site_Id From Mart_Dim_Site;",
        "select s.site_name from TEST_SANDBOX.ASSIGNMENT_ITAY.mart_dim_site s",
        "with t as (select site_id from mart_dim_site) select * from t",
        "select site_id from mart_dim_site union all select site_id from mart_fct_employee_day",
        "select d.site_id, count(*) from mart_fct_employee_day d "
        "join mart_dim_site s on s.site_id = d.site_id group by 1",
        "select count(*) from mart_fct_lifecycle_event",
    ]
    for sql in allowed:
        out = guard.check(sql, policy())
        assert isinstance(out, str) and out
        assert guard.check(out, policy()) == out  # regenerating twice changes nothing
    # Compiled metrics may read pay; only the fallback refuses it.
    assert not refused("select avg(pay_change_pct) from mart_fct_lifecycle_event", fallback=False)


def test_refuses_writes_and_commands():
    assert_all_refused(
        [
            "insert into mart_dim_site values ('x', 'y')",
            "update mart_dim_site set site_name = 'x'",
            "delete from mart_dim_site",
            "merge into mart_dim_site t using mart_dim_site s on t.site_id = s.site_id "
            "when matched then delete",
            "create table mart_x as select * from mart_dim_site",
            "drop table mart_dim_site",
            "alter table mart_dim_site add column x int",
            "truncate table mart_dim_site",
            "grant select on mart_dim_site to role public",
            "revoke select on mart_dim_site from role public",
            "copy into mart_dim_site from @stage",
            "put file:///tmp/x @~",
            "get @~/x file:///tmp/",
            "call my_procedure()",
            "use schema other",
            "set x = 1",
            "unset x",
            "show tables",
            "describe table mart_dim_site",
            "begin",
            "commit",
            "execute immediate 'drop table mart_dim_site'",
            "select * into mart_copy from mart_dim_site",
            "list @~",
        ]
    )


def test_refuses_multiple_statements():
    assert_all_refused(
        [
            "select 1; select 2",
            "select site_id from mart_dim_site; drop table mart_dim_site",
            "select 1 /* ; */ ; delete from mart_dim_site",
            "select site_id from mart_dim_site;\nselect site_name from mart_dim_site;",
        ]
    )


def test_refuses_other_schemas_and_non_mart_tables():
    assert_all_refused(
        [
            "select * from core_employees",
            "select employee_id from raw_hr_employees",
            "select employee_id from stg_hr_employees",
            "select site_id from OTHER_SCHEMA.mart_dim_site",
            "select site_id from OTHER_DB.ASSIGNMENT_ITAY.mart_dim_site",
            "select table_name from information_schema.tables",
            "select query_text from snowflake.account_usage.query_history",
            "with mart_x as (select employee_id from core_employees) "
            "select employee_id from mart_x",
            "select site_id from mart_dim_site where site_id in (select site_id from core_sites)",
        ]
    )


def test_refuses_table_functions_and_stages():
    assert_all_refused(
        [
            "select * from table(generator(rowcount => 10))",
            "select * from table(result_scan(last_query_id()))",
            "select f.value from mart_dim_site, lateral flatten(input => parse_json('[1]')) f",
            "select $1 from @my_stage",
            "select site_id from identifier('mart_dim_site')",
        ]
    )


def test_refuses_identity_and_udf_calls():
    assert_all_refused(
        [
            "select system$wait(1)",
            "select current_user()",
            "select current_role()",
            "select current_account()",
            "select myschema.my_udf(site_id) from mart_dim_site",
        ]
    )


def test_refuses_protected_columns():
    assert_all_refused(
        [
            "select email from mart_dim_site",
            'select "EMAIL" from mart_dim_site',
            "select s.email as x from mart_dim_site s",
            "select site_id from mart_dim_site where first_name = 'a'",
            "select pay_change_pct from mart_fct_lifecycle_event",
            "select * from mart_fct_lifecycle_event",
            "select t.* from mart_fct_lifecycle_event t",
            "select * exclude (site_id) from mart_fct_lifecycle_event",
            "select * ilike '%pay%' from mart_fct_lifecycle_event",
            "with c as (select * from mart_fct_lifecycle_event) select * from c",
            "select object_construct(*) from mart_fct_lifecycle_event",
            "select avg(annualized_pay_usd) from mart_fct_employee_month",
        ]
    )
    # Personal and contact columns are refused even outside the fallback.
    assert_all_refused(
        [
            "select email from mart_dim_site",
            "select * from mart_dim_person_test",
            "select t.* from mart_dim_person_test t",
        ],
        fallback=False,
    )


def test_row_limit_and_oversized():
    from oracle import FIXTURES
    from semantic_mcp import warehouse

    backend = warehouse.DuckDB([FIXTURES / "dims"])
    columns, rows = warehouse.execute(backend, "select * from mart_dim_date", limit=100)
    assert len(rows) == 90 and columns[0].lower() == "calendar_date"
    with pytest.raises(warehouse.TooManyRows):
        warehouse.execute(backend, "select * from mart_dim_date", limit=10)


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn
        self.description = [("A",), ("B",)]
        self._row = None

    def execute(self, sql, *args, **kwargs):
        self.conn.statements.append(sql)
        if self.conn.raise_on_query and "current_database" not in sql.lower():
            from snowflake.connector.errors import ProgrammingError

            raise ProgrammingError(
                msg="Statement reached its statement or warehouse timeout of 60 second(s) "
                "and was canceled.",
                errno=630,
            )
        self._row = self.conn.where
        return self

    def fetchone(self):
        return self._row

    def fetchmany(self, n):
        return [self._row] if self._row else []

    def fetchall(self):
        return [self._row] if self._row else []

    def close(self):
        pass


class FakeConnection:
    def __init__(self, where, raise_on_query=False):
        self.where = where
        self.raise_on_query = raise_on_query
        self.statements: list[str] = []
        self.closed = False
        self.kwargs: dict = {}

    def cursor(self):
        return FakeCursor(self)

    def close(self):
        self.closed = True


def fake_connect(monkeypatch, conn):
    import snowflake.connector

    def connect(**kwargs):
        conn.kwargs = kwargs
        return conn

    monkeypatch.setattr(snowflake.connector, "connect", connect)


def test_session_settings_on_connect(monkeypatch):
    from semantic_mcp import warehouse

    good = FakeConnection(("TEST_SANDBOX", "ASSIGNMENT_ITAY"))
    fake_connect(monkeypatch, good)
    backend = warehouse.connect("my_connection", "TEST_SANDBOX", "ASSIGNMENT_ITAY")
    assert backend is not None
    kwargs = good.kwargs
    assert kwargs["connection_name"] == "my_connection"
    assert kwargs["database"] == "TEST_SANDBOX" and kwargs["schema"] == "ASSIGNMENT_ITAY"
    params = {k.upper(): str(v) for k, v in kwargs["session_parameters"].items()}
    assert params["QUERY_TAG"] == "semantic_mcp"
    assert params["WEEK_START"] == "1"
    assert params["STATEMENT_TIMEOUT_IN_SECONDS"] == "60"
    assert params["MULTI_STATEMENT_COUNT"] == "1"
    assert not good.closed

    elsewhere = FakeConnection(("TEST_SANDBOX", "OTHER_SCHEMA"))
    fake_connect(monkeypatch, elsewhere)
    with pytest.raises(warehouse.WarehouseError):
        warehouse.connect("my_connection", "TEST_SANDBOX", "ASSIGNMENT_ITAY")
    assert elsewhere.closed


def test_timeout_is_reported(monkeypatch):
    from semantic_mcp import warehouse

    slow = FakeConnection(("TEST_SANDBOX", "ASSIGNMENT_ITAY"), raise_on_query=True)
    fake_connect(monkeypatch, slow)
    backend = warehouse.connect("my_connection", "TEST_SANDBOX", "ASSIGNMENT_ITAY")
    with pytest.raises(warehouse.Timeout):
        warehouse.execute(backend, "select count(*) from mart_dim_site", limit=10, timeout=60)
