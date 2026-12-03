"""How the planted facts and the rates are computed from the marts (gate G5, docs/phases/P2.md).

One SQL template per glossary metric that a planted fact or a rate uses, written from the
glossary's formulas (spec/glossary.yml) in plain SQL that runs the same on Snowflake and DuckDB.
Each template reproduces its metric's worked example on the glossary fixture
(tests/data/test_p2_truth.py). The rate table is the one in docs/phases/P2.md, "How each rate is
checked at G5".

The gate runs these on Snowflake (scripts/gates/truth.py). The generator may run the same SQL on
mart-shaped tables of its own for its self-check, so both compute exactly the same numbers.
Weeks start on Monday: on Snowflake, the session must set WEEK_START = 1 (DuckDB's default).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Any

Filters = dict[str, Any]

EMPLOYEE_MONTH = "mart_fct_employee_month"
EMPLOYEE_DAY = "mart_fct_employee_day"
LIFECYCLE_EVENT = "mart_fct_lifecycle_event"


@dataclass(frozen=True)
class Metric:
    """A glossary metric as SQL. `sql` holds `{table}` and `{where}`; `where` is always a full
    condition (at least `1 = 1`), so templates can extend it with `and`."""

    table: str
    sql: str
    inherent: tuple[str, ...] = ()  # conditions that are part of the metric itself


def _ratio(numerator: str, denominator: str) -> str:
    return f"cast({numerator} as double) / nullif({denominator}, 0)"


_COUNT = "sum(case when {flag} then 1 else 0 end)"
_AVG_HEADCOUNT = (
    "((sum(case when is_active_at_month_start then 1 else 0 end)"
    " + sum(case when is_active_at_month_end then 1 else 0 end)) / 2.0)"
)


def _weekly_absence(leave_types: str) -> str:
    """Person-weeks with at least one day of the given leave, over person-weeks with any scheduled
    day or leave, at the rostered sites, in Monday-to-Sunday weeks."""
    return (
        "select avg(absent) from ("
        " select employee_id, date_trunc('week', work_date) as week_start_date,"
        f" cast(max(case when leave_type_id in ({leave_types}) then 1 else 0 end) as double)"
        " as absent"
        " from {table} where {where}"
        " group by employee_id, date_trunc('week', work_date)"
        ") as person_weeks"
    )


METRICS: dict[str, Metric] = {
    # The last month of the period: people employed on its last day.
    "headcount": Metric(
        EMPLOYEE_MONTH,
        "select sum(case when is_active_at_month_end then 1 else 0 end) from {table}"
        " where {where} and month_start_date = (select max(month_start_date) from {table}"
        " where {where})",
    ),
    "hires": Metric(
        EMPLOYEE_MONTH,
        f"select {_COUNT.format(flag='is_hired_this_month')} from {{table}} where {{where}}",
    ),
    "voluntary_turnover_rate": Metric(
        EMPLOYEE_MONTH,
        f"select {_ratio(_COUNT.format(flag='is_voluntary_exit'), _AVG_HEADCOUNT)}"
        " from {table} where {where}",
    ),
    "involuntary_turnover_rate": Metric(
        EMPLOYEE_MONTH,
        f"select {_ratio(_COUNT.format(flag='is_voluntary_exit = false'), _AVG_HEADCOUNT)}"
        " from {table} where {where}",
    ),
    "avg_weekly_overtime_hours": Metric(
        EMPLOYEE_MONTH,
        f"select {_ratio('sum(overtime_hours)', '(sum(employed_days) / 7.0)')}"
        " from {table} where {where}",
        inherent=("pay_basis = 'hourly'",),
    ),
    "missing_clock_out_rate": Metric(
        EMPLOYEE_DAY,
        "select "
        + _ratio(
            _COUNT.format(flag="is_missing_clock_out"),
            "sum(case when punch_count > 0 then 1 else 0 end)",
        )
        + " from {table} where {where}",
    ),
    "sick_days_per_employee_month": Metric(
        EMPLOYEE_MONTH,
        f"select {_ratio('sum(sick_leave_days)', 'count(*)')} from {{table}} where {{where}}",
    ),
    "absence_rate_weekly": Metric(
        EMPLOYEE_DAY,
        _weekly_absence("'sick', 'unpaid'"),
        inherent=("(is_scheduled or is_on_leave)", "site_id in ('north', 'south', 'support')"),
    ),
    "illness_absence_rate_weekly": Metric(
        EMPLOYEE_DAY,
        _weekly_absence("'sick'"),
        inherent=("(is_scheduled or is_on_leave)", "site_id in ('north', 'south', 'support')"),
    ),
    "vacation_days_per_employee_year": Metric(
        EMPLOYEE_MONTH,
        f"select {_ratio('sum(vacation_leave_days)', '(count(*) / 12.0)')}"
        " from {table} where {where}",
        inherent=("tenure_months >= 12",),
    ),
    "promotion_rate": Metric(
        EMPLOYEE_MONTH,
        "select "
        + _ratio(
            _COUNT.format(flag="is_promoted_this_month"),
            "(sum(case when is_active_at_month_end then 1 else 0 end) * 1.0"
            " / count(distinct month_start_date))",
        )
        + " from {table} where {where}",
    ),
    "transfers": Metric(
        LIFECYCLE_EVENT,
        "select count(*) from {table} where {where}",
        inherent=("event_type = 'transfer'",),
    ),
    # Hires and exits have no pay change (null), so avg leaves them out.
    "avg_pay_change_pct": Metric(
        LIFECYCLE_EVENT,
        "select avg(cast(pay_change_pct as double)) from {table} where {where}",
    ),
}


def literal(value: Any) -> str:
    """A SQL literal: a date, a boolean, a number or a quoted string."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, dt.datetime):
        value = value.date()
    if isinstance(value, dt.date):
        return f"date '{value.isoformat()}'"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    raise TypeError(f"no SQL literal for {type(value).__name__}")


def conditions(filters: Filters) -> list[str]:
    """One condition per filter: a value, a list of values, or an inclusive {from, to} range."""
    result = []
    for column, value in filters.items():
        if isinstance(value, dict):
            if set(value) != {"from", "to"}:
                raise ValueError(f"a range on {column} needs exactly from and to")
            result.append(f"{column} between {literal(value['from'])} and {literal(value['to'])}")
        elif isinstance(value, list | tuple):
            if not value:
                raise ValueError(f"an empty list on {column}")
            result.append(f"{column} in ({', '.join(literal(v) for v in value)})")
        else:
            result.append(f"{column} = {literal(value)}")
    return result


def where(metric: Metric, filters: Filters, exclude: tuple[Filters, ...] = ()) -> str:
    """The full condition: the metric's own, the filters, and each left-out slice negated."""
    parts = [*metric.inherent, *conditions(filters)]
    parts += [f"not ({' and '.join(conditions(slice_))})" for slice_ in exclude]
    return " and ".join(parts) or "1 = 1"


def metric_sql(metric_id: str, filters: Filters, exclude: tuple[Filters, ...] = ()) -> str:
    """One SELECT that returns the metric's value under the filters."""
    metric = METRICS[metric_id]
    return metric.sql.format(table=metric.table, where=where(metric, filters, exclude))


# --- The rate table (docs/phases/P2.md, "How each rate is checked at G5") ---------------------

ALL_MONTHS: Filters = {
    "month_start_date": {"from": dt.date(2023, 1, 1), "to": dt.date(2026, 11, 1)}
}
JAN_TO_OCT = [dt.date(y, m, 1) for y in range(2023, 2027) for m in range(1, 11)]
ROSTER_WEEKS: Filters = {"work_date": {"from": dt.date(2023, 1, 2), "to": dt.date(2026, 11, 30)}}
HOURLY_FC: Filters = {"pay_basis": "hourly", "site_id": ["north", "south"]}
SALARIED_OFFICE: Filters = {"pay_basis": "salaried", "site_id": ["head_office", "support"]}
SOUTH_WAVE: Filters = {
    "site_id": "south",
    "month_start_date": {"from": dt.date(2025, 1, 1), "to": dt.date(2025, 3, 1)},
}


@dataclass(frozen=True)
class RateCheck:
    metric: str
    filters: Filters
    exclude: tuple[Filters, ...] = ()
    scale: float = 1.0  # promotion_rate over 47 months, made yearly


RATE_CHECKS: dict[str, RateCheck] = {
    "quits_hourly_monthly": RateCheck(
        "voluntary_turnover_rate", {**HOURLY_FC, **ALL_MONTHS}, exclude=(SOUTH_WAVE,)
    ),
    "quits_office_monthly": RateCheck("voluntary_turnover_rate", {**SALARIED_OFFICE, **ALL_MONTHS}),
    "involuntary_exits_hourly_monthly": RateCheck(
        "involuntary_turnover_rate", {**HOURLY_FC, **ALL_MONTHS}
    ),
    "involuntary_exits_office_monthly": RateCheck(
        "involuntary_turnover_rate", {**SALARIED_OFFICE, **ALL_MONTHS}
    ),
    "overtime_hours_weekly": RateCheck(
        "avg_weekly_overtime_hours",
        {"site_id": ["north", "south"], "month_start_date": JAN_TO_OCT},
    ),
    "absence_rate_weekly": RateCheck("absence_rate_weekly", {**HOURLY_FC, **ROSTER_WEEKS}),
    "illness_absence_rate_weekly": RateCheck(
        "illness_absence_rate_weekly",
        {"site_id": ["north", "south", "support"], **ROSTER_WEEKS},
    ),
    "vacation_days_after_one_year": RateCheck("vacation_days_per_employee_year", ALL_MONTHS),
    "salary_increase_budget": RateCheck(
        "avg_pay_change_pct",
        {
            "event_type": "salary_adjustment",
            "event_date": {"from": dt.date(2023, 1, 1), "to": dt.date(2026, 11, 30)},
        },
    ),
    "promotion_rate_annual": RateCheck("promotion_rate", ALL_MONTHS, scale=12 / 47),
}


def fact_sql(fact: dict[str, Any]) -> str:
    """A planted fact's SQL: its metric under its filters, on its table."""
    if METRICS[fact["metric"]].table != fact["table"]:
        raise ValueError(
            f"{fact['id']}: metric {fact['metric']} is not computed on {fact['table']}"
        )
    return metric_sql(fact["metric"], fact.get("filters") or {})


def rate_sql(rate_id: str) -> str:
    check = RATE_CHECKS[rate_id]
    return metric_sql(check.metric, check.filters, check.exclude)


def run(conn: Any, sql: str) -> float | None:
    """The first column of the first row, as a float (None when there is no value).

    `conn` is any DB-API connection: Snowflake's connector, or DuckDB."""
    cursor = conn.cursor()
    cursor.execute(sql)
    row = cursor.fetchone()
    return None if row is None or row[0] is None else float(row[0])


def fact_value(conn: Any, fact: dict[str, Any]) -> float | None:
    return run(conn, fact_sql(fact))


def rate_value(conn: Any, rate_id: str) -> float | None:
    value = run(conn, rate_sql(rate_id))
    return None if value is None else value * RATE_CHECKS[rate_id].scale


def fact_passes(value: float | None, fact: dict[str, Any]) -> bool:
    """Within tolerance: |value - target| <= abs, or <= rel * |target|."""
    if value is None:
        return False
    tolerance = fact["tolerance"]
    allowed = tolerance["abs"] if "abs" in tolerance else tolerance["rel"] * abs(fact["target"])
    return abs(value - fact["target"]) <= allowed + 1e-12


def rate_passes(value: float | None, rate: dict[str, Any]) -> bool:
    """Inside the benchmark range, ends included."""
    if value is None:
        return False
    return rate["benchmark"]["low"] - 1e-12 <= value <= rate["benchmark"]["high"] + 1e-12
