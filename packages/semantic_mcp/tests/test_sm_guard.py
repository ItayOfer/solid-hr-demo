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
