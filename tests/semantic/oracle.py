"""The lead's independent reading of the glossary, and the fixtures' helpers (P3.md, T1).

Nothing here imports the package: it reads layers as plain YAML and runs SQL in DuckDB, so the
acceptance tests can tell the builder's and the compiler's work apart from this reading.

- GLOSSARY_ORACLE: for each of the 23 glossary metrics, its kind and built-in filters (for the
  reader), the worked example as a request on mart columns, and a two-month (or otherwise
  different) probe with its expected value on the glossary fixture. The probes catch what a single
  worked example can't: headcount over January and February is 7 (the last month), not 14 (the sum).
- REQUEST_ORACLE: a hand-written SQL for each of the 12 compile requests in
  fixtures/requests.yml, giving the output contract's columns and rows.
"""

from __future__ import annotations

import datetime as dt
import decimal
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "semantic" / "fixtures"
FIXTURE_DIRS = (ROOT / "spec" / "fixtures" / "glossary", FIXTURES / "dims")
MINI_LAYER = FIXTURES / "mini.semantic.yml"
REQUESTS = FIXTURES / "requests.yml"
SNAPSHOTS = ROOT / "tests" / "semantic" / "snapshots"
LAYER = ROOT / "semantic" / "hr.semantic.yml"
CERTIFICATIONS = ROOT / "semantic" / "certifications.yml"
GLOSSARY = ROOT / "spec" / "glossary.yml"
SCHEMA = ROOT / "spec" / "schema.yml"

JAN = ("2025-01-01", "2025-01-31")
FEB = ("2025-02-01", "2025-02-28")
JAN_FEB = ("2025-01-01", "2025-02-28")


@dataclass(frozen=True)
class Ask:
    """A request written on mart columns: `filters` maps a column to a scalar (eq) or a list
    (in); `time` is (from, to) on the metric's time column, or None for all data."""

    filters: dict[str, Any] = field(default_factory=dict)
    time: tuple[str, str] | None = None


@dataclass(frozen=True)
class Reading:
    kind: str  # aggregate, ratio, snapshot or per_week
    built_in: tuple[str, ...]
    example: Ask
    probe: Ask
    probe_expected: float


GLOSSARY_ORACLE: dict[str, Reading] = {
    # R1
    "headcount": Reading(
        "snapshot", ("is_active_at_month_end",), Ask(time=FEB), Ask(time=JAN_FEB), 7
    ),
    "hires": Reading("aggregate", (), Ask(time=JAN_FEB), Ask({"site_id": "north"}, JAN_FEB), 0),
    "exits": Reading("aggregate", (), Ask(time=JAN_FEB), Ask({"site_id": "south"}, JAN_FEB), 1),
    "voluntary_turnover_rate": Reading(
        "ratio", (), Ask({"site_id": "south"}, JAN), Ask(time=JAN_FEB), 0.0690
    ),
    "turnover_rate": Reading("ratio", (), Ask(time=FEB), Ask(time=JAN_FEB), 0.1379),
    "involuntary_turnover_rate": Reading(
        "ratio", (), Ask(time=JAN_FEB), Ask({"site_id": "south"}, JAN_FEB), 0.0
    ),
    # R2
    "avg_span_of_control": Reading(
        "snapshot",
        ("is_active_at_month_end", "manager_employee_id is not null"),
        Ask(time=FEB),
        Ask(time=JAN_FEB),
        2.5,
    ),
    "budget_used_rate": Reading(
        "ratio", ("budget_usd is not null",), Ask(time=JAN), Ask({"site_id": "south"}, JAN), 1.0533
    ),
    "pay_cost_usd": Reading(
        "aggregate", (), Ask(time=JAN), Ask({"department_id": "ai_automation"}, JAN), 18000
    ),
    # R3
    "avg_weekly_overtime_hours": Reading(
        "ratio",
        ("pay_basis = 'hourly'",),
        Ask({"site_id": "north"}, JAN),
        Ask({"site_id": "south"}, JAN_FEB),
        1.8280,
    ),
    "overtime_hours": Reading(
        "aggregate", (), Ask({"site_id": "south"}, FEB), Ask({"site_id": "south"}, JAN_FEB), 41
    ),
    "worked_hours": Reading(
        "aggregate", (), Ask({"site_id": "north"}, JAN), Ask({"site_id": "south"}, FEB), 574
    ),
    "late_arrival_rate": Reading("ratio", (), Ask(), Ask({"site_id": "south"}), 0.1053),
    "missing_clock_out_rate": Reading("ratio", (), Ask({"site_id": "south"}), Ask(), 0.0690),
    "double_punch_rate": Reading("ratio", (), Ask(), Ask({"site_id": "south"}), 0.0526),
    # R4
    "sick_days_per_employee_month": Reading("ratio", (), Ask(time=JAN), Ask(time=JAN_FEB), 0.25),
    "absence_rate_weekly": Reading(
        "per_week",
        ("(is_scheduled or is_on_leave)", "site_id <> 'head_office'"),
        Ask(),
        Ask({"site_id": "south"}),
        0.5,
    ),
    "illness_absence_rate_weekly": Reading(
        "per_week",
        ("(is_scheduled or is_on_leave)", "site_id <> 'head_office'"),
        Ask(),
        Ask({"site_id": "south"}),
        0.25,
    ),
    "vacation_days_per_employee_year": Reading(
        "ratio", ("tenure_months >= 12",), Ask(time=JAN_FEB), Ask(time=JAN), 3.4286
    ),
    # R5
    "promotions": Reading(
        "aggregate", ("event_type = 'promotion'",), Ask(time=JAN_FEB), Ask({"site_id": "south"}), 0
    ),
    "promotion_rate": Reading(
        "ratio", (), Ask(time=JAN_FEB), Ask({"site_id": "north"}, JAN_FEB), 0.2857
    ),
    "transfers": Reading(
        "aggregate",
        ("event_type = 'transfer'",),
        Ask({"to_department_id": "ai_automation"}, JAN_FEB),
        Ask(time=JAN),
        1,
    ),
    "avg_pay_change_pct": Reading(
        "aggregate",
        ("pay_change_pct is not null",),
        Ask({"event_type": "transfer", "to_department_id": "ai_automation"}, JAN_FEB),
        Ask({"event_type": "salary_adjustment"}),
        0.035,
    ),
}

REQUEST_ORACLE: dict[str, str] = {
    "r01_headcount_by_site": """
        select site_id as site, count(*) as value from mart_fct_employee_month
        where is_active_at_month_end and month_start_date = (
            select max(month_start_date) from mart_fct_employee_month
            where month_start_date between date '2025-01-01' and date '2025-02-01')
        group by 1 order by 1""",
    "r02_headcount_by_month": """
        select month_start_date as period, count(*) as value from mart_fct_employee_month
        where is_active_at_month_end and tenure_months <= 40
          and month_start_date between date '2025-01-01' and date '2025-02-01'
        group by 1 order by 1""",
    "r03_headcount_by_quarter": """
        select date '2025-01-01' as period, count(*) as value from mart_fct_employee_month
        where is_active_at_month_end and month_start_date = date '2025-02-01'""",
    "r04_voluntary_turnover_by_site_and_month": """
        select site_id as site, month_start_date as period,
          sum(case when is_voluntary_exit then 1 else 0 end)
            / nullif((sum(case when is_active_at_month_start then 1 else 0 end)
                      + sum(case when is_active_at_month_end then 1 else 0 end)) / 2.0, 0) as value,
          sum(case when is_voluntary_exit then 1 else 0 end) as numerator,
          (sum(case when is_active_at_month_start then 1 else 0 end)
           + sum(case when is_active_at_month_end then 1 else 0 end)) / 2.0 as denominator
        from mart_fct_employee_month
        where tenure_months >= 12
          and month_start_date between date '2025-01-01' and date '2025-02-01'
        group by 1, 2 order by 1, 2""",
    "r05_overtime_by_department_at_two_sites": """
        select department_id as department, sum(overtime_hours) as value
        from mart_fct_employee_month
        where site_id not in ('head_office', 'support')
          and month_start_date between date '2025-01-01' and date '2025-02-01'
        group by 1 order by 1""",
    "r06_weekly_overtime_by_manager": """
        select manager_employee_id as manager,
          sum(overtime_hours) / nullif(sum(employed_days) / 7.0, 0) as value,
          sum(overtime_hours) as numerator, sum(employed_days) / 7.0 as denominator
        from mart_fct_employee_month
        where pay_basis = 'hourly' and tenure_months between 10 and 50
          and month_start_date = date '2025-01-01'
        group by 1 order by 1""",
    "r07_absence_by_week": """
        select week_start_date as period, avg(absent) as value from (
          select e.employee_id, d.week_start_date,
            max(case when e.leave_type_id in ('sick', 'unpaid') then 1.0 else 0.0 end) as absent
          from mart_fct_employee_day e join mart_dim_date d on d.calendar_date = e.work_date
          where (e.is_scheduled or e.is_on_leave) and e.site_id <> 'head_office'
          group by 1, 2)
        group by 1 order by 1""",
    "r08_absence_by_site_and_month": """
        select site_id as site, cast(date_trunc('month', week_start_date) as date) as period,
          avg(absent) as value
        from (
          select e.employee_id, e.site_id, d.week_start_date,
            max(case when e.leave_type_id in ('sick', 'unpaid') then 1.0 else 0.0 end) as absent
          from mart_fct_employee_day e join mart_dim_date d on d.calendar_date = e.work_date
          where (e.is_scheduled or e.is_on_leave) and e.site_id <> 'head_office'
          group by 1, 2, 3)
        group by 1, 2 order by 1, 2""",
    "r09_budget_used_by_site": """
        select site_id as site, sum(pay_cost_usd) / nullif(sum(budget_usd), 0) as value,
          sum(pay_cost_usd) as numerator, sum(budget_usd) as denominator
        from mart_fct_department_month
        where budget_usd is not null and month_start_date = date '2025-01-01'
        group by 1 order by 1""",
    "r10_pay_change_by_event_type_privacy_off": """
        select event_type, avg(pay_change_pct) as value, count(distinct employee_id) as group_size
        from mart_fct_lifecycle_event
        where pay_change_pct is not null
          and event_type in ('promotion', 'salary_adjustment', 'transfer')
        group by 1 order by 1""",
    "r11_pay_change_total_privacy_on": """
        select avg(pay_change_pct) as value, count(distinct employee_id) as group_size
        from mart_fct_lifecycle_event
        where pay_change_pct is not null
        having count(distinct employee_id) >= 3""",
    "r12_late_arrivals_by_site_name": """
        select s.site_name,
          sum(case when e.is_late_arrival then 1 else 0 end)
            / nullif(sum(case when e.is_scheduled and e.punch_count > 0 then 1 else 0 end), 0)
            as value,
          sum(case when e.is_late_arrival then 1 else 0 end) as numerator,
          sum(case when e.is_scheduled and e.punch_count > 0 then 1 else 0 end) as denominator
        from mart_fct_employee_day e join mart_dim_site s on s.site_id = e.site_id
        where s.site_name not in ('Head office')
        group by 1 order by 1""",
}


# --- files ----------------------------------------------------------------------------------------


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text())


def requests() -> list[dict[str, Any]]:
    return load_yaml(REQUESTS)["requests"]


def glossary() -> dict[str, dict[str, Any]]:
    return {m["id"]: m for m in load_yaml(GLOSSARY)["metrics"]}


# --- DuckDB on the fixture ------------------------------------------------------------------------


def fixture_db():
    """A fresh in-memory DuckDB with every fixture CSV as a table named after its file."""
    import duckdb

    con = duckdb.connect()
    for folder in FIXTURE_DIRS:
        for path in sorted(folder.glob("*.csv")):
            literal = str(path).replace("'", "''")
            con.execute(
                f"create table {path.stem} as select * from read_csv('{literal}', header = true)"
            )
    return con


def plain(value: Any) -> Any:
    """A cell as a comparable value: numbers as float, dates as ISO text."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float, decimal.Decimal)):
        return float(value)
    if isinstance(value, dt.datetime):
        return value.date().isoformat() if value.time() == dt.time() else value.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    return value


def run(con, sql: str) -> tuple[list[str], list[tuple]]:
    """Lower-case column names and plain rows."""
    cur = con.execute(sql)
    columns = [c[0].lower() for c in cur.description]
    return columns, [tuple(plain(v) for v in row) for row in cur.fetchall()]


def same_rows(a: list[tuple], b: list[tuple], tolerance: float = 1e-9) -> bool:
    if len(a) != len(b):
        return False
    for row_a, row_b in zip(a, b, strict=True):
        if len(row_a) != len(row_b):
            return False
        for x, y in zip(row_a, row_b, strict=True):
            if isinstance(x, float) and isinstance(y, float):
                if not math.isclose(x, y, rel_tol=tolerance, abs_tol=tolerance):
                    return False
            elif x != y:
                return False
    return True


def value_of(columns: list[str], rows: list[tuple]) -> Any:
    """The `value` cell of a one-row result (None for no rows)."""
    if not rows:
        return None
    return rows[0][columns.index("value")]


# --- requests on a layer read as plain YAML -------------------------------------------------------


def metric_of(layer: dict[str, Any], metric_id: str) -> dict[str, Any]:
    for metric in layer["metrics"]:
        if metric["id"] == metric_id:
            return metric
    raise KeyError(metric_id)


def _month_start(text: str) -> dt.date:
    return dt.date.fromisoformat(str(text)).replace(day=1)


def _periods(metric: dict[str, Any], start: Any, end: Any) -> tuple:
    """The periods a time range picks, so that two ways of writing it compare equal."""
    if start is None and end is None:
        return (None, None)
    if metric["time"]["grain"] == "month":
        first = None
        if start is not None:
            d = dt.date.fromisoformat(str(start))
            first = (
                d if d.day == 1 else (_month_start(str(d)) + dt.timedelta(days=32)).replace(day=1)
            )
        last = None if end is None else _month_start(str(end))
        return (first, last)
    return (
        None if start is None else dt.date.fromisoformat(str(start)),
        None if end is None else dt.date.fromisoformat(str(end)),
    )


def _target(layer: dict[str, Any], table: str, dimension_id: str) -> tuple:
    for dimension in layer["dimensions"]:
        if dimension["id"] == dimension_id:
            via = (dimension.get("via") or {}).get(table)
            if via is None:
                return ("missing", dimension_id)
            return (
                ("column", via["column"])
                if "attribute" not in via
                else (
                    "attribute",
                    via["column"],
                    via["attribute"],
                )
            )
    return ("missing", dimension_id)


def _condition(op: str, values: list[Any]) -> tuple:
    values = [str(v).lower() if isinstance(v, bool) else str(v) for v in values]
    if op == "in" and len(values) == 1:
        op = "eq"
    return (op, tuple(sorted(values)))


def resolve(layer: dict[str, Any], request: dict[str, Any]) -> tuple:
    """A request as resolved: its metric, its filters' targets, ops and values, its periods."""
    metric = metric_of(layer, request["metric"])
    filters = frozenset(
        (_target(layer, metric["table"], f["dimension"]), *_condition(f["op"], f["values"]))
        for f in request.get("filters") or []
    )
    periods = _periods(metric, request.get("time_from"), request.get("time_to"))
    return (request["metric"], filters, periods)


def resolve_ask(layer: dict[str, Any], metric_id: str, ask: Ask) -> tuple:
    """An oracle Ask, resolved the same way."""
    metric = metric_of(layer, metric_id)
    filters = frozenset(
        (
            ("column", column),
            *_condition("in" if isinstance(v, list) else "eq", v if isinstance(v, list) else [v]),
        )
        for column, v in ask.filters.items()
    )
    start, end = ask.time if ask.time else (None, None)
    return (metric_id, filters, _periods(metric, start, end))


def ask_to_request(layer: dict[str, Any], metric_id: str, ask: Ask) -> dict[str, Any]:
    """An oracle Ask as a request on the layer's dimensions (gates.layer_facts.to_request)."""
    from gates.layer_facts import to_request

    column_filters: dict[str, Any] = dict(ask.filters)
    if ask.time:
        metric = metric_of(layer, metric_id)
        column_filters[metric["time"]["column"]] = {"from": ask.time[0], "to": ask.time[1]}
    return to_request(layer, metric_id, column_filters)
