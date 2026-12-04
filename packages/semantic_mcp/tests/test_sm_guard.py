"""Unit tests for semantic_mcp.guard beyond the P3-T3 acceptance cases."""

from __future__ import annotations

import pytest
from semantic_mcp import guard

POLICY = guard.Policy(
    database="TEST_SANDBOX",
    schema="ASSIGNMENT_ITAY",
    protected={"first_name": "personal", "Email": "contact", "salary": "pay"},
    columns={
        "mart_dim_site": ["site_id", "site_name"],
        "MART_FCT_PAY": ["employee_id", "salary"],
    },
    fallback=True,
)


def reason(sql: str, policy: guard.Policy = POLICY) -> str | None:
    try:
        guard.check(sql, policy)
    except guard.Refused as refused:
        return refused.reason
    return None


@pytest.mark.parametrize(
    "sql",
    [
        # A CTE named like a table hides it only inside its own scope.
        "select * from (with core_x as (select 1 as x) select x from core_x) a, core_x",
        # A CTE can't read a later one (unless the WITH is recursive).
        "with a as (select * from b), b as (select 1 as x) select * from a",
        "select site_id from mart_dim_site;;",
        "select site_id from mart_dim_site intersect select site_id from mart_dim_site",
        "select my_udf(site_id) from mart_dim_site",
        "select db.sch.fn(site_id) from mart_dim_site",
        "select $1 from mart_dim_site",
        "select site_id from mart_dim_site where site_id = $var",
        "select 1 from mart_dim_site, table(flatten(input => parse_json('[1]')))",
        "select get_ddl('table', 'core_x')",
        "select last_query_id()",
        "select site_id from TEST_SANDBOX.OTHER.mart_dim_site",
        "select * from mart_unknown",  # columns not known, so * can't be checked
        "select count(distinct *) from mart_fct_pay",
        "select hash(*) from mart_fct_pay",
        "select site_id as email from mart_dim_site",  # protected names anywhere
        "select salary from mart_fct_pay",
        "",
        "select from where",
    ],
)
def test_refused(sql):
    assert reason(sql) is not None


@pytest.mark.parametrize(
    "sql",
    [
        "with recursive r as (select 1 as n union all select n + 1 from r where n < 3) "
        "select n from r",
        "select site_id from test_sandbox.assignment_itay.mart_dim_site",
        "select site_id from assignment_itay.mart_dim_site",
        "select ratio_to_report(count(*)) over () from mart_dim_site group by site_id",
        "select count(*) from mart_fct_pay",
        "select * from mart_dim_site",
        "select site_id from mart_dim_site s where exists "
        "(select 1 from mart_dim_site t where t.site_id = s.site_id)",
        "select current_date, current_timestamp()",
    ],
)
def test_allowed(sql):
    assert reason(sql) is None


# Snowflake upper-cases an unquoted name and keeps a quoted one as written.
@pytest.mark.parametrize(
    "sql",
    [
        # A quoted lower-case CTE doesn't hide the real CORE_EMPLOYEES.
        'with "core_employees" as (select site_id from mart_dim_site) select * from core_employees',
        'with "core_employees" as (select site_id from mart_dim_site) '
        "select site_id from core_employees",
        'with "Core_Employees" as (select site_id from mart_dim_site) '
        "select site_id from core_employees",
        # The reference resolves to the real MART_FCT_PAY, whose * shows a protected column.
        'with "mart_fct_pay" as (select 1 as x) select * from mart_fct_pay',
        'select site_id from "test_sandbox"."assignment_itay".mart_dim_site',
        'select site_id from "mart_dim_site"',  # a different, lower-case table
        'select "email" from mart_dim_site',  # protected in any case: fail closed
        'select "Salary" from mart_fct_pay',
        'select "hash"(site_id) from mart_dim_site',  # a quoted lower-case name could be a UDF
        "select site_id from mart_other",  # a mart the layer doesn't list
    ],
)
def test_refused_by_snowflake_name_resolution(sql):
    assert reason(sql) is not None


@pytest.mark.parametrize(
    "sql",
    [
        'select "SITE_ID" from "MART_DIM_SITE"',
        'select site_id from "TEST_SANDBOX"."ASSIGNMENT_ITAY"."MART_DIM_SITE"',
        # Judged as the real MART_DIM_SITE, which has no protected column.
        "with \"mart_dim_site\" as (select 'x' as site_id) select * from mart_dim_site",
        # A quoted upper-case CTE is the one an unquoted reference finds.
        'with "MART_X" as (select site_id from mart_dim_site) select site_id from mart_x',
        'with "core_x" as (select site_id from mart_dim_site) select site_id from "core_x"',
        'select "HASH"(site_id) from mart_dim_site',
    ],
)
def test_allowed_by_snowflake_name_resolution(sql):
    assert reason(sql) is None


@pytest.mark.parametrize(
    "sql",
    [
        "select my_seq.nextval",
        "select my_seq.NEXTVAL from mart_dim_site",
        "select OTHER_DB.OTHER_SCHEMA.SEQ.nextval",
        'select s."NEXTVAL" from mart_dim_site s',
        "select my_seq.currval",
    ],
)
def test_refuses_sequences(sql):
    assert "sequence" in reason(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "select site_id from TEST_SANDBOX..core_employees",
        "select site_id from TEST_SANDBOX..mart_dim_site",
        'select site_id from TEST_SANDBOX."".mart_dim_site',
    ],
)
def test_empty_qualifiers_are_refused(sql):
    assert reason(sql) is not None


def test_fails_closed_on_unexpected_errors(monkeypatch):
    def broken(tree, policy):
        raise AttributeError("boom")

    monkeypatch.setattr(guard, "_check_tables", broken)
    assert reason("select site_id from mart_dim_site") == "the statement could not be checked"


def test_unlisted_tables_pass_without_a_column_list():
    open_policy = guard.Policy(database="TEST_SANDBOX", schema="ASSIGNMENT_ITAY")
    assert reason("select site_id from mart_other", open_policy) is None


def test_pay_only_in_fallback():
    served = guard.Policy(**{**POLICY.__dict__, "fallback": False})
    assert reason("select avg(salary) from mart_fct_pay", served) is None
    assert reason("select first_name from mart_fct_pay", served) is not None


def test_comments_are_dropped():
    out = guard.check("select site_id /* a; note */ from mart_dim_site -- end", POLICY)
    assert "note" not in out and "end" not in out


def test_from_layer_mapping_and_objects():
    layer = {
        "warehouse": {"database": "DB", "schema": "SCH", "queryable_prefix": "mart_"},
        "tables": [
            {
                "name": "core_people",
                "columns": [
                    {"name": "person_id", "privacy": "none"},
                    {"name": "full_name", "privacy": "personal"},
                    {"name": "pay", "privacy": "pay"},
                ],
            },
            {"name": "mart_people", "columns": [{"name": "pay", "privacy": "personal"}]},
        ],
    }
    policy = guard.Policy.from_layer(layer, fallback=False)
    assert (policy.database, policy.schema, policy.queryable_prefix) == ("DB", "SCH", "mart_")
    assert policy.protected == {"full_name": "personal", "pay": "personal"}  # stricter wins
    assert policy.columns["core_people"] == ["person_id", "full_name", "pay"]
    assert policy.protected_names() == {"full_name", "pay"}

    class Obj:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class Privacy:
        value = "contact"

    as_objects = Obj(
        warehouse=Obj(database="DB", schema="SCH", queryable_prefix="mart_"),
        tables=[Obj(name="mart_x", columns=[Obj(name="Mail", privacy=Privacy())])],
    )
    assert guard.Policy.from_layer(as_objects, fallback=True).protected == {"mail": "contact"}
