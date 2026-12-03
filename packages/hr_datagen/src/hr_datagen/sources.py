"""The 14 source files, written to the CSV contract in docs/phases/P2.md.

UTF-8 without a byte-order mark, a header with the source's declared columns in spec order, `\\n`
line endings, a field quoted only when it holds a comma, a quote or a line break, an empty field
for a null, and rows sorted by primary key.
"""

from __future__ import annotations

import csv
import datetime as dt
import random
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from hr_datagen.daily import DEVICES, PATTERNS, SHIFT_CLASSES, SITE_CODE, SITES, SOUTH, Daily
from hr_datagen.marts import month_costs
from hr_datagen.org import CITIES, JOBS
from hr_datagen.people import SITE_OF, Careers

# Overtime finance budgets for, in hours per hourly worker-week: normal months, the peak, and
# the peak at a site whose AI shift planner is live.
PLANNED_OVERTIME = {"normal": 3.7, "peak": 7.0, "peak_with_planner": 5.0}

LEAVE_TYPES = (("sick", "Sick leave", True), ("unpaid", "Unpaid leave", False))
LEAVE_TYPES += (("vacation", "Vacation", True),)


def money(cents: int | None) -> str | None:
    if cents is None:
        return None
    return f"{cents // 100}.{cents % 100:02d}"


def text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, dt.date):
        return value.isoformat()
    return str(value)


def write(folder: Path, source: dict[str, Any], rows: Iterable[tuple[Any, ...]]) -> int:
    """Write one source file; returns its number of data rows."""
    header = [c["name"] for c in source["columns"]]
    count = 0
    with (folder / f"{source['name']}.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            assert len(row) == len(header), (source["name"], row)
            writer.writerow([text(v) for v in row])
            count += 1
    return count


def clock(seconds: int) -> str:
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


class Sources:
    def __init__(self, scenario: dict[str, Any], careers: Careers, daily: Daily, seed: int):
        self.scenario = scenario
        self.careers = careers
        self.daily = daily
        self.seed = seed

    def rows(self) -> dict[str, Iterable[tuple[Any, ...]]]:
        return {
            "hr_sites": self.sites(),
            "hr_departments": self.departments(),
            "hr_jobs": self.jobs(),
            "hr_employees": self.employees(),
            "hr_assignments": self.assignments(),
            "hr_compensation": self.compensation(),
            "hr_lifecycle_events": self.lifecycle_events(),
            "hr_public_holidays": sorted(self.careers.holidays.items()),
            "time_clock_punches": self.punches(),
            "leave_types": LEAVE_TYPES,
            "leave_requests": self.leave_requests(),
            "finance_department_budgets": self.budgets(),
            "operations_shifts": self.shifts(),
            "operations_company_events": self.company_events(),
        }

    def sites(self) -> list[tuple[Any, ...]]:
        sites = self.scenario["sites"]
        return sorted((s["id"], s["name"], s["kind"], CITIES[s["id"]]) for s in sites)

    def departments(self) -> list[tuple[Any, ...]]:
        return sorted(
            (d["id"], d["name"], d["site"], d["parent"]) for d in self.scenario["departments"]
        )

    def jobs(self) -> list[tuple[Any, ...]]:
        return sorted((j.job_id, j.title, j.family, j.level, j.pay_basis) for j in JOBS.values())

    def employees(self) -> list[tuple[Any, ...]]:
        people = sorted(self.careers.persons, key=lambda p: p.employee_id)
        return [
            (
                p.employee_id,
                p.first_name,
                p.last_name,
                p.birth,
                p.gender,
                p.email,
                p.phone,
                p.address,
                p.hire,
                p.exit,
                p.exit_type,
                p.exit_reason,
            )
            for p in people
        ]

    def assignments(self) -> list[tuple[Any, ...]]:
        periods = sorted(
            (start, p.employee_id, end, dept, job, manager)
            for p in self.careers.persons
            for start, end, dept, job, manager in p.periods
        )
        return [
            (i, emp, dept, job, manager.employee_id if manager else None, start, end)
            for i, (start, emp, end, dept, job, manager) in enumerate(periods, start=1)
        ]

    def compensation(self) -> list[tuple[Any, ...]]:
        rows = sorted(
            (start, p.employee_id, end, hourly, salary, reason)
            for p in self.careers.persons
            for start, end, hourly, salary, reason in p.pay
        )
        return [
            (i, emp, start, end, money(hourly), money(salary), reason)
            for i, (start, emp, end, hourly, salary, reason) in enumerate(rows, start=1)
        ]

    def lifecycle_events(self) -> list[tuple[Any, ...]]:
        order = {"hire": 0, "promotion": 1, "transfer": 1, "salary_adjustment": 1, "exit": 2}
        events = sorted(
            (day, p.employee_id, order[kind], kind, reason)
            for p in self.careers.persons
            for day, kind, reason, _ in p.events
        )
        return [
            (i, emp, day, kind, reason)
            for i, (day, emp, _, kind, reason) in enumerate(events, start=1)
        ]

    def punches(self) -> Iterable[tuple[Any, ...]]:
        dates: dict[int, str] = {}
        for number, packed in enumerate(sorted(self.daily.punches), start=1):
            punch_type, packed = packed & 1, packed >> 1
            device, packed = packed & 3, packed >> 2
            site, packed = packed & 3, packed >> 2
            emp, stamp = packed % 16384, packed // 16384
            day, seconds = divmod(stamp, 86400)
            if day not in dates:
                dates[day] = dt.date.fromordinal(day).isoformat()
            replaced = site == SOUTH and day >= self.daily.clocks_replaced
            devices = DEVICES[-SOUTH if replaced else site]
            yield (
                number,
                emp,
                SITES[site],
                devices[device],
                "out" if punch_type else "in",
                f"{dates[day]} {clock(seconds)}",
            )

    def shifts(self) -> Iterable[tuple[Any, ...]]:
        for number, packed in enumerate(sorted(self.daily.shifts), start=1):
            method, packed = packed & 1, packed >> 1
            pattern, packed = packed & 3, packed >> 2
            shift_class, packed = packed & 3, packed >> 2
            site, packed = packed & 3, packed >> 2
            emp, day = packed % 16384, packed // 16384
            start, end = PATTERNS[SHIFT_CLASSES[shift_class]][pattern]
            yield (
                number,
                emp,
                SITES[site],
                dt.date.fromordinal(day),
                clock(start * 60),
                clock(end * 60),
                30,
                "ai_planner" if method else "manual",
            )

    def leave_requests(self) -> list[tuple[Any, ...]]:
        requests = sorted(
            (r.requested, r.employee_id, r.start, r.leave_type, r.status, r.end, r.days)
            for r in self.daily.requests
        )
        return [
            (
                i,
                emp,
                kind,
                dt.date.fromordinal(start),
                dt.date.fromordinal(end),
                days,
                status,
                dt.date.fromordinal(requested),
            )
            for i, (requested, emp, start, kind, status, end, days) in enumerate(requests, start=1)
        ]

    def budgets(self) -> list[tuple[Any, ...]]:
        """Finance's monthly people budget: the planned headcount at the department's base pay
        per person, plus the overtime finance planned for its hourly workers (more in the
        peak), give or take a little. Actual pay cost then runs over or under it with hiring
        that trails the plan and with overtime above or below the plan (South's 2024 peak)."""
        rng = random.Random(f"{self.seed}:budgets")
        careers = self.careers
        costs = month_costs(self.daily)
        rows = []
        for index, month in enumerate(careers.months):
            for dept in careers.dept_ids:
                cost = costs.get((dept, month))
                if cost is None or cost.heads == 0:
                    continue
                planned = max(careers.budget_plan[dept][index], 1)
                hours = PLANNED_OVERTIME["normal"]
                if month.month >= 11:
                    live = self.daily.planner.get(SITE_CODE[SITE_OF[dept]])
                    planner = live is not None and month.toordinal() >= live
                    hours = PLANNED_OVERTIME["peak_with_planner" if planner else "peak"]
                overtime = cost.hourly_base / cost.base * hours * 1.5 / 40
                cents = cost.base * planned / cost.heads * (1 + overtime) * rng.uniform(0.98, 1.03)
                rows.append((dept, month, money(round(cents)), planned))
        return sorted(rows)

    def company_events(self) -> list[tuple[Any, ...]]:
        return sorted(
            (e["id"], e["date"], e["site"], e["kind"], e["title"], e["description"])
            for e in self.scenario["events"]
        )


def write_all(folder: Path, schema: dict[str, Any], sources: Sources) -> dict[str, int]:
    rows = sources.rows()
    counts = {}
    for source in schema["sources"]:
        counts[source["name"]] = write(folder, source, rows[source["name"]])
    return counts
