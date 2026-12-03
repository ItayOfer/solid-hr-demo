"""The generator's self-check (ADR-012): the planted facts and the rates, computed exactly as the
gate computes them from the marts.

It builds the three marts the facts and rates read, with only the columns they need and the
marts' rules from spec/schema.yml (placement on the last employed day of the month, Monday-to-
Sunday weeks, overtime streaks, whole months since the last promotion, pay change as a fraction
rounded to 4 decimals), loads them into DuckDB and runs hr_datagen.truth's SQL on them. If these
numbers pass and the marts' don't at G5, the difference is in the pipeline.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import duckdb

from hr_datagen import dates as D
from hr_datagen import truth
from hr_datagen.daily import UNIT, Daily, week_of
from hr_datagen.org import JOBS
from hr_datagen.people import SITE_OF, Person, pct_e4

EMPLOYEE_MONTH = (
    ("employee_id", "integer"),
    ("month_start_date", "date"),
    ("site_id", "varchar"),
    ("department_id", "varchar"),
    ("job_id", "varchar"),
    ("manager_employee_id", "integer"),
    ("pay_basis", "varchar"),
    ("employed_days", "integer"),
    ("is_active_at_month_start", "boolean"),
    ("is_active_at_month_end", "boolean"),
    ("is_hired_this_month", "boolean"),
    ("is_exited_this_month", "boolean"),
    ("is_voluntary_exit", "boolean"),
    ("is_promoted_this_month", "boolean"),
    ("tenure_months", "integer"),
    ("months_since_last_promotion", "integer"),
    ("current_overtime_streak_weeks", "integer"),
    ("overtime_hours", "decimal(7,2)"),
    ("sick_leave_days", "integer"),
    ("vacation_leave_days", "integer"),
    ("unpaid_leave_days", "integer"),
)
EMPLOYEE_DAY = (
    ("employee_id", "integer"),
    ("work_date", "date"),
    ("site_id", "varchar"),
    ("pay_basis", "varchar"),
    ("is_scheduled", "boolean"),
    ("is_on_leave", "boolean"),
    ("leave_type_id", "varchar"),
    ("punch_count", "integer"),
    ("is_missing_clock_out", "boolean"),
    ("overtime_hours", "decimal(5,2)"),
)
LIFECYCLE_EVENT = (
    ("employee_id", "integer"),
    ("event_date", "date"),
    ("event_type", "varchar"),
    ("from_department_id", "varchar"),
    ("to_department_id", "varchar"),
    ("pay_change_pct", "decimal(7,4)"),
)


def period_at(person: Person, day: dt.date) -> list[Any] | None:
    for period in person.periods:
        if period[0] <= day and (period[1] is None or period[1] >= day):
            return period
    return None


def annualized_at(person: Person, day: dt.date) -> int | None:
    for start, end, hourly, salary, _ in person.pay:
        if start <= day and (end is None or end >= day):
            return hourly * 2080 if hourly is not None else salary
    return None


def last_sunday(day: dt.date) -> dt.date:
    """The Sunday ending the last full Monday-to-Sunday week on or before `day`."""
    return day - dt.timedelta(days=(day.weekday() + 1) % 7)


def streak(weeks: dict[int, int], last: dt.date) -> int:
    """Consecutive overtime weeks (at least 1.0 hour) counting back from the last full week."""
    w = week_of(last_sunday(last).toordinal() - 6)
    count = 0
    while w >= 1 and weeks.get(w, 0) * UNIT >= 1.0 - 1e-9:
        count += 1
        w -= 1
    return count


def _value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def write_employee_month(daily: Daily, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as out:
        out.write(",".join(c for c, _ in EMPLOYEE_MONTH) + "\n")
        for p in daily.people:
            last_day = min(p.exit or D.END, D.END)
            for month in D.months(max(p.hire, D.START), last_day):
                end = D.month_end(month)
                last = min(end, last_day)
                dept, job_id, manager = period_at(p, last)[2:]
                index = (month.year - 2023) * 12 + month.month - 1
                leave = daily.leave_month[p.key]
                exited = p.exit is not None and month <= p.exit <= end
                row = (
                    p.employee_id,
                    month.isoformat(),
                    SITE_OF[dept],
                    dept,
                    job_id,
                    manager.employee_id if manager is not None else None,
                    JOBS[job_id].pay_basis,
                    (last - max(month, p.hire)).days + 1,
                    p.hire <= month,
                    p.exit is None or p.exit >= end,
                    month <= p.hire <= end,
                    exited,
                    (p.exit_type == "voluntary") if exited else None,
                    any(month <= d <= end for d in p.promotions),
                    D.whole_months(p.hire, last),
                    D.whole_months(p.last_promotion(last), last),
                    streak(daily.ot_week[p.key], last),
                    f"{daily.ot_month[p.key].get(index, 0) * UNIT:.2f}",
                    leave.get((index, "sick"), 0),
                    leave.get((index, "vacation"), 0),
                    leave.get((index, "unpaid"), 0),
                )
                out.write(",".join(_value(v) for v in row) + "\n")


def lifecycle_rows(person: Person) -> list[tuple[Any, ...]]:
    """One row per event: department and yearly pay just before and just after it."""
    rows = []
    for day, kind, _, _ in sorted(person.events, key=lambda e: e[0]):
        before, after = day - D.DAY, day
        from_dept = period_at(person, before)[2] if kind != "hire" else None
        to_dept = period_at(person, after)[2] if kind != "exit" else None
        pct = None
        if kind in ("promotion", "transfer", "salary_adjustment"):
            old, new = annualized_at(person, before), annualized_at(person, after)
            assert old and new
            pct = f"{pct_e4(old, new) / 10000:.4f}"
        rows.append((person.employee_id, day.isoformat(), kind, from_dept, to_dept, pct))
    return rows


def write_lifecycle(daily: Daily, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as out:
        out.write(",".join(c for c, _ in LIFECYCLE_EVENT) + "\n")
        for p in daily.careers.persons:
            for row in lifecycle_rows(p):
                out.write(",".join(_value(v) for v in row) + "\n")


def _load(con: duckdb.DuckDBPyConnection, table: str, columns: tuple, path: Path) -> None:
    con.execute(f"create table {table} ({', '.join(f'{c} {t}' for c, t in columns)})")
    con.execute(f"copy {table} from '{path.as_posix()}' (header true)")


def self_check(daily: Daily, scenario: dict[str, Any], folder: Path, day_csv: Path) -> dict:
    """Every planted fact and rate computed by hr_datagen.truth on the generator's marts."""
    month_csv = folder / "mart_fct_employee_month.csv"
    event_csv = folder / "mart_fct_lifecycle_event.csv"
    write_employee_month(daily, month_csv)
    write_lifecycle(daily, event_csv)
    con = duckdb.connect()
    con.execute("set threads = 1")
    _load(con, truth.EMPLOYEE_MONTH, EMPLOYEE_MONTH, month_csv)
    _load(con, truth.EMPLOYEE_DAY, EMPLOYEE_DAY, day_csv)
    _load(con, truth.LIFECYCLE_EVENT, LIFECYCLE_EVENT, event_csv)
    facts = []
    for fact in scenario["planted_facts"]:
        value = truth.fact_value(con, fact)
        facts.append(
            {
                "id": fact["id"],
                "target": fact["target"],
                "tolerance": fact["tolerance"],
                "generated": None if value is None else round(value, 4),
            }
        )
    rates = []
    for rate in scenario["rates"]:
        value = truth.rate_value(con, rate["id"])
        rates.append(
            {
                "id": rate["id"],
                "target": rate["target"],
                "low": rate["benchmark"]["low"],
                "high": rate["benchmark"]["high"],
                "generated": None if value is None else round(value, 4),
            }
        )
    con.close()
    return {"seed": scenario["seed"], "facts": facts, "rates": rates}


def misses(result: dict, scenario: dict[str, Any]) -> list[str]:
    """The facts and rates whose generated value misses its tolerance or range."""
    problems = []
    for fact, planned in zip(result["facts"], scenario["planted_facts"], strict=True):
        if not truth.fact_passes(fact["generated"], planned):
            problems.append(f"fact {fact['id']}: {fact['generated']} (target {planned['target']})")
    for rate, planned in zip(result["rates"], scenario["rates"], strict=True):
        if not truth.rate_passes(rate["generated"], planned):
            low, high = planned["benchmark"]["low"], planned["benchmark"]["high"]
            problems.append(f"rate {rate['id']}: {rate['generated']} (range {low} to {high})")
    return problems
