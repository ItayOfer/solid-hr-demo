"""The numbers the README quotes, each read from the warehouse (SELECT only).

Metrics use the glossary's SQL (hr_datagen.truth), so a number here is the one the gate checks.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from hr_datagen import truth
from p2_lib import rows_of

PERIOD_START = dt.date(2023, 1, 1)
PERIOD_END = dt.date(2026, 11, 30)
EVENT_PERIOD = f"event_date between date '{PERIOD_START}' and date '{PERIOD_END}'"
AI_TEAM = "to_department_id = 'ai_automation'"


def scalar(cur: Any, sql: str) -> Any:
    return rows_of(cur, sql)[0][0]


def metric(cur: Any, metric_id: str, filters: truth.Filters) -> float:
    return float(scalar(cur, truth.metric_sql(metric_id, filters)))


def months(first: dt.date, last: dt.date) -> truth.Filters:
    return {"month_start_date": {"from": first, "to": last}}


def overtime(cur: Any, site: str, first: dt.date, last: dt.date) -> float:
    return metric(cur, "avg_weekly_overtime_hours", {"site_id": site, **months(first, last)})


def turnover(cur: Any, filters: truth.Filters, first: dt.date, last: dt.date) -> float:
    return metric(cur, "voluntary_turnover_rate", {**filters, **months(first, last)})


def headcount(cur: Any, month: dt.date, where: str = "true") -> int:
    return int(
        scalar(
            cur,
            "select sum(case when is_active_at_month_end then 1 else 0 end)"
            f" from mart_fct_employee_month where month_start_date = date '{month}' and {where}",
        )
    )


def department_headcount(cur: Any, department: str, month: dt.date) -> int:
    return int(
        scalar(
            cur,
            "select headcount_at_month_end from mart_fct_department_month"
            f" where department_id = '{department}' and month_start_date = date '{month}'",
        )
    )


def span(cur: Any, where: str) -> float:
    return float(
        scalar(
            cur,
            "select count_if(is_active_at_month_end and manager_employee_id is not null)"
            " / nullif(count(distinct case when is_active_at_month_end"
            " then manager_employee_id end), 0)"
            f" from mart_fct_employee_month where month_start_date = date '2026-11-01'"
            f" and {where}",
        )
    )


def pay_change(cur: Any, where: str) -> tuple[float, int]:
    row = rows_of(
        cur,
        "select avg(pay_change_pct), count(*) from mart_fct_lifecycle_event"
        f" where {where} and {EVENT_PERIOD}",
    )[0]
    return float(row[0]), int(row[1])


def readme_facts(cur: Any) -> dict[str, Any]:
    d = dt.date
    f: dict[str, Any] = {}
    f["hc_start"] = headcount(cur, d(2023, 1, 1))
    f["hc_end"] = headcount(cur, d(2026, 11, 1))
    f["support_dec_2024"] = department_headcount(cur, "customer_support", d(2024, 12, 1))
    f["support_end"] = department_headcount(cur, "customer_support", d(2026, 11, 1))
    f["ai_first"] = rows_of(
        cur,
        "select min(month_start_date), min_by(headcount_at_month_end, month_start_date)"
        " from mart_fct_department_month where department_id = 'ai_automation'"
        " and headcount_at_month_end > 0",
    )[0]
    f["ai_end"] = department_headcount(cur, "ai_automation", d(2026, 11, 1))
    f["exits_jan_2025"] = int(
        scalar(
            cur,
            "select sum(case when is_exited_this_month then 1 else 0 end)"
            " from mart_fct_employee_month where month_start_date = date '2025-01-01'",
        )
    )
    jan = (d(2025, 1, 1), d(2025, 1, 1))
    for site in ("south", "north", "head_office", "support"):
        f[f"turn_{site}"] = turnover(cur, {"site_id": site}, *jan) * 100
    f["turn_team"] = turnover(cur, {"manager_employee_id": 4012}, *jan) * 100
    for site in ("north", "south", "support", "head_office"):
        f[f"span_{site}"] = span(cur, f"site_id = '{site}'")
    f["span_company"] = span(cur, "true")
    f["peak_2023"] = overtime(cur, "north", d(2023, 11, 1), d(2023, 12, 1))
    f["peak_2023_south"] = overtime(cur, "south", d(2023, 11, 1), d(2023, 12, 1))
    f["north_before"] = overtime(cur, "north", d(2024, 1, 1), d(2024, 6, 1))
    f["north_after"] = overtime(cur, "north", d(2024, 7, 1), d(2024, 10, 1))
    f["north_2025"] = overtime(cur, "north", d(2025, 1, 1), d(2025, 5, 1))
    f["north_peak_2024"] = overtime(cur, "north", d(2024, 11, 1), d(2024, 12, 1))
    f["south_peak_2024"] = overtime(cur, "south", d(2024, 11, 1), d(2024, 12, 1))
    f["south_before"] = overtime(cur, "south", d(2024, 1, 1), d(2024, 6, 1))
    f["south_after"] = overtime(cur, "south", d(2024, 7, 1), d(2024, 10, 1))
    f["south_pre_planner"] = overtime(cur, "south", d(2025, 1, 1), d(2025, 5, 1))
    f["south_post_planner"] = overtime(cur, "south", d(2025, 6, 1), d(2025, 10, 1))
    clock = {"site_id": "south", "work_date": {"from": d(2025, 3, 10), "to": d(2025, 3, 16)}}
    f["clock_first_week"] = metric(cur, "missing_clock_out_rate", clock) * 100
    clock["work_date"] = {"from": d(2025, 4, 21), "to": d(2025, 6, 29)}
    f["clock_after"] = metric(cur, "missing_clock_out_rate", clock) * 100
    f["promotions_per_month"] = (
        int(
            scalar(
                cur,
                "select count(*) from mart_fct_lifecycle_event where event_type = 'promotion'"
                f" and {EVENT_PERIOD}",
            )
        )
        / 47
    )
    f["longest_streak"] = int(
        scalar(cur, "select max(longest_overtime_streak_weeks) from mart_fct_employee_month")
    )
    f["largest_current_streak"] = int(
        scalar(cur, "select max(current_overtime_streak_weeks) from mart_fct_employee_month")
    )
    f["raise_salary"], f["n_salary"] = pay_change(cur, "event_type = 'salary_adjustment'")
    f["raise_promotion"], f["n_promotion"] = pay_change(cur, "event_type = 'promotion'")
    f["raise_ai"], f["n_ai"] = pay_change(cur, f"event_type = 'transfer' and {AI_TEAM}")
    f["raise_other"], f["n_other"] = pay_change(
        cur, f"event_type = 'transfer' and not coalesce({AI_TEAM}, false)"
    )
    return f
