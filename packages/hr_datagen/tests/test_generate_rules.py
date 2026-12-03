"""The generator's output follows the R1 to R5 rules (docs/phases/P2.md, P2-T2).

The dbt invariant tests in pipeline/tests/invariants/ check these rules on the warehouse from
P2-T4. Until then, these tests run the same queries, written for DuckDB, on the generated files
loaded as core-shaped tables. They also check that the files encode exactly what the generator
planted (overtime, missing clock-outs), so the marts built from the files agree with truth.json.
"""

from __future__ import annotations

import atexit
import datetime as dt
import functools
import shutil
import tempfile
from pathlib import Path

import duckdb
import pytest
from hr_datagen import dates as D
from hr_datagen.daily import START_ORD
from hr_datagen.erd import find_root
from hr_datagen.generate import Run, generate
from hr_datagen.marts import period_at, streak
from hr_datagen.people import KEY_PERSON_ID

SOURCES = (
    "hr_sites",
    "hr_departments",
    "hr_jobs",
    "hr_employees",
    "hr_assignments",
    "hr_compensation",
    "hr_lifecycle_events",
    "hr_public_holidays",
    "time_clock_punches",
    "leave_types",
    "leave_requests",
    "finance_department_budgets",
    "operations_shifts",
    "operations_company_events",
)

LAST = "date '2026-11-30'"
CORE_VIEWS = f"""
create view core_employees as select * from hr_employees;
create view core_departments as select * from hr_departments;
create view core_jobs as select * from hr_jobs;
create view core_assignments as
    select assignment_id, employee_id, department_id, job_id, manager_employee_id,
           effective_date as valid_from_date, end_date as valid_to_date
    from hr_assignments;
create view core_compensation as
    select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd,
           coalesce(annual_salary_usd, hourly_rate_usd * 2080) as annualized_pay_usd,
           change_reason, effective_date as valid_from_date, end_date as valid_to_date
    from hr_compensation;
create view core_lifecycle_events as
    select e.lifecycle_event_id, e.employee_id, e.event_date, e.event_type, e.event_reason,
           case when e.event_type <> 'hire' then b.department_id end as from_department_id,
           case when e.event_type <> 'exit' then a.department_id end as to_department_id,
           case when e.event_type <> 'hire' then b.job_id end as from_job_id,
           case when e.event_type <> 'exit' then a.job_id end as to_job_id,
           case when e.event_type <> 'hire' then pb.annualized_pay_usd end
               as old_annualized_pay_usd,
           case when e.event_type <> 'exit' then pa.annualized_pay_usd end
               as new_annualized_pay_usd
    from hr_lifecycle_events as e
    left join core_assignments as b
        on b.employee_id = e.employee_id
        and e.event_date - 1 between b.valid_from_date and coalesce(b.valid_to_date, {LAST})
    left join core_assignments as a
        on a.employee_id = e.employee_id
        and e.event_date between a.valid_from_date and coalesce(a.valid_to_date, {LAST})
    left join core_compensation as pb
        on pb.employee_id = e.employee_id
        and e.event_date - 1 between pb.valid_from_date and coalesce(pb.valid_to_date, {LAST})
    left join core_compensation as pa
        on pa.employee_id = e.employee_id
        and e.event_date between pa.valid_from_date and coalesce(pa.valid_to_date, {LAST});
create view core_scheduled_shifts as select * from operations_shifts;
create view core_clock_punches as
    select *, cast(punch_local_at as date) as work_date from time_clock_punches;
create view core_leave_requests as select * from leave_requests;
"""


def _covers(table: str, key: str) -> str:
    return f"""
with periods as (
    select p.employee_id, p.{key} as period_id, p.valid_from_date, p.valid_to_date,
           e.hire_date, e.exit_date,
           lag(p.valid_to_date) over (
               partition by p.employee_id order by p.valid_from_date, p.{key}
           ) as previous_to_date,
           row_number() over (
               partition by p.employee_id order by p.valid_from_date, p.{key}
           ) as period_number,
           count(*) over (partition by p.employee_id) as period_count
    from {table} as p
    inner join core_employees as e on e.employee_id = p.employee_id
)
select employee_id, 'first period not on the hire date' from periods
where period_number = 1 and valid_from_date <> hire_date
union all
select employee_id, 'gap or overlap' from periods
where period_number > 1
    and (previous_to_date is null or valid_from_date <> previous_to_date + 1)
union all
select employee_id, 'ends before it starts' from periods where valid_to_date < valid_from_date
union all
select employee_id, 'last period of a leaver not ending on the exit date' from periods
where period_number = period_count and exit_date is not null
    and (valid_to_date is null or valid_to_date <> exit_date)
union all
select employee_id, 'current period closed' from periods
where period_number = period_count and exit_date is null and valid_to_date is not null
union all
select e.employee_id, 'no period' from core_employees as e
where not exists (select 1 from {table} as p where p.employee_id = e.employee_id)
"""


# The invariants of pipeline/tests/invariants/, one query each, returning the rows that break it.
INVARIANTS = {
    "assert_exit_not_before_hire": "select employee_id from core_employees "
    "where exit_date < hire_date",
    "assert_lifecycle_events_consistent": f"""
with employees as (
    select employee_id, hire_date, exit_date, coalesce(exit_date, {LAST}) as last_day
    from core_employees
),
per_person as (
    select e.employee_id, e.exit_date,
           count_if(v.event_type = 'hire') as hires,
           count_if(v.event_type = 'hire' and v.event_date = e.hire_date) as hires_on_day,
           count_if(v.event_type = 'exit') as exits,
           count_if(v.event_type = 'exit' and v.event_date = e.exit_date) as exits_on_day
    from employees as e
    left join core_lifecycle_events as v on v.employee_id = e.employee_id
    group by e.employee_id, e.exit_date
)
select employee_id, 'hire events' from per_person where hires <> 1 or hires_on_day <> 1
union all
select employee_id, 'exit events' from per_person
where exit_date is not null and (exits <> 1 or exits_on_day <> 1)
union all
select employee_id, 'exit while employed' from per_person where exit_date is null and exits > 0
union all
select v.employee_id, 'event outside employment' from core_lifecycle_events as v
inner join employees as e on e.employee_id = v.employee_id
where v.event_date < e.hire_date or v.event_date > e.last_day
union all
select employee_id, 'two events on one day' from core_lifecycle_events
group by employee_id, event_date having count(*) > 1
""",
    "assert_assignments_cover_employment": _covers("core_assignments", "assignment_id"),
    "assert_compensation_covers_employment": _covers("core_compensation", "compensation_id"),
    "assert_no_manager_cycles": """
with recursive walk (start_employee_id, as_of_date, manager_employee_id, depth) as (
    select employee_id, valid_from_date, manager_employee_id, 1
    from core_assignments where manager_employee_id is not null
    union all
    select w.start_employee_id, w.as_of_date, a.manager_employee_id, w.depth + 1
    from walk as w
    inner join core_assignments as a
        on a.employee_id = w.manager_employee_id
        and a.valid_from_date <= w.as_of_date
        and (a.valid_to_date is null or a.valid_to_date >= w.as_of_date)
    where a.manager_employee_id is not null
        and w.manager_employee_id <> w.start_employee_id
        and w.depth <= 20
)
select start_employee_id, depth from walk
where manager_employee_id = start_employee_id or depth > 20
""",
    "assert_manager_employed_at_the_time": f"""
select a.assignment_id
from core_assignments as a
left join core_employees as m on m.employee_id = a.manager_employee_id
where a.manager_employee_id is not null
    and (
        a.manager_employee_id = a.employee_id
        or m.employee_id is null
        or m.hire_date > a.valid_from_date
        or coalesce(m.exit_date, {LAST}) < coalesce(a.valid_to_date, {LAST})
    )
""",
    "assert_no_work_outside_employment": f"""
with employees as (
    select employee_id, hire_date, coalesce(exit_date, {LAST}) as last_day from core_employees
)
select s.employee_id from core_scheduled_shifts as s
inner join employees as e on e.employee_id = s.employee_id
where s.shift_date < e.hire_date or s.shift_date > e.last_day
union all
select p.employee_id from core_clock_punches as p
inner join employees as e on e.employee_id = p.employee_id
where p.work_date < e.hire_date or p.work_date > e.last_day
union all
select r.employee_id from core_leave_requests as r
inner join employees as e on e.employee_id = r.employee_id
where r.request_status = 'approved' and (r.start_date < e.hire_date or r.end_date > e.last_day)
""",
    "assert_no_punch_on_leave": """
select p.punch_id from core_clock_punches as p
inner join core_leave_requests as r
    on r.employee_id = p.employee_id and r.request_status = 'approved'
    and p.work_date between r.start_date and r.end_date
""",
    "assert_every_leave_type_used": """
select q.leave_type_id from (values ('vacation'), ('sick'), ('unpaid')) as q(leave_type_id)
where not exists (
    select 1 from core_leave_requests as r
    where r.leave_type_id = q.leave_type_id and r.request_status = 'approved'
)
""",
    "assert_no_overlapping_leave": """
select a.leave_request_id from core_leave_requests as a
inner join core_leave_requests as b
    on b.employee_id = a.employee_id and b.leave_request_id > a.leave_request_id
    and b.start_date <= a.end_date and a.start_date <= b.end_date
where a.request_status = 'approved' and b.request_status = 'approved'
""",
    "assert_promotion_raises_level_and_pay": """
select e.lifecycle_event_id from core_lifecycle_events as e
left join core_jobs as f on f.job_id = e.from_job_id
left join core_jobs as t on t.job_id = e.to_job_id
where e.event_type = 'promotion'
    and not coalesce(
        t.job_level > f.job_level
        and e.new_annualized_pay_usd > e.old_annualized_pay_usd
        and e.to_department_id = e.from_department_id
        and t.job_family = f.job_family,
        false
    )
""",
    "assert_transfer_changes_department": """
select lifecycle_event_id from core_lifecycle_events
where event_type = 'transfer' and not coalesce(from_department_id <> to_department_id, false)
union all
select lifecycle_event_id from core_lifecycle_events
where event_type = 'salary_adjustment'
    and not coalesce(
        from_job_id = to_job_id and from_department_id = to_department_id
        and new_annualized_pay_usd >= old_annualized_pay_usd,
        false
    )
""",
    "assert_one_pay_review_per_year": f"""
with years as (select range as calendar_year from range(2010, 2027)),
reviews as (
    select employee_id, year(event_date) as calendar_year, count(*) as review_count
    from core_lifecycle_events where event_type = 'salary_adjustment'
    group by employee_id, year(event_date)
),
whole_years as (
    select e.employee_id, y.calendar_year
    from core_employees as e
    inner join years as y
        on e.hire_date <= make_date(y.calendar_year, 1, 1)
        and coalesce(e.exit_date, {LAST}) >= least(make_date(y.calendar_year, 12, 31), {LAST})
)
select employee_id, calendar_year from reviews where review_count > 1
union all
select w.employee_id, w.calendar_year from whole_years as w
left join reviews as r on r.employee_id = w.employee_id and r.calendar_year = w.calendar_year
where r.employee_id is null
""",
    "assert_rostered_staff_have_shifts": f"""
with months as (
    select cast(range as date) as month_start_date
    from range(date '2023-01-01', date '2026-12-01', interval 1 month)
),
placed as (
    select a.employee_id, d.site_id, a.valid_from_date,
           coalesce(a.valid_to_date, {LAST}) as valid_to_date
    from core_assignments as a
    inner join core_departments as d on d.department_id = a.department_id
),
on_the_15th as (
    select p.employee_id, m.month_start_date, m.month_start_date + 14 as day_15
    from months as m
    inner join placed as p on m.month_start_date + 14 between p.valid_from_date and p.valid_to_date
    where p.site_id in ('north', 'south', 'support')
)
select o.employee_id, o.month_start_date from on_the_15th as o
where not exists (
    select 1 from core_leave_requests as r
    where r.employee_id = o.employee_id and r.request_status = 'approved'
        and o.day_15 between r.start_date and r.end_date
)
and not exists (
    select 1 from core_scheduled_shifts as s
    where s.employee_id = o.employee_id
        and s.shift_date >= o.month_start_date
        and s.shift_date < o.month_start_date + interval 1 month
)
union all
select s.employee_id, s.shift_date from core_scheduled_shifts as s
inner join placed as p
    on p.employee_id = s.employee_id and s.shift_date between p.valid_from_date and p.valid_to_date
where p.site_id = 'head_office'
union all
select c.employee_id, c.work_date from core_clock_punches as c
inner join placed as p
    on p.employee_id = c.employee_id and c.work_date between p.valid_from_date and p.valid_to_date
where p.site_id = 'head_office'
""",
}


@functools.cache
def generated() -> tuple[Path, Run]:
    out = Path(tempfile.mkdtemp(prefix="hr-datagen-rules-"))
    atexit.register(shutil.rmtree, out, True)
    root = find_root(Path(__file__).parent)
    assert root is not None
    return out, generate(root, out)


@functools.cache
def database() -> duckdb.DuckDBPyConnection:
    out, _ = generated()
    con = duckdb.connect()
    for name in SOURCES:
        path = (out / f"{name}.csv").as_posix()
        con.execute(f"create table {name} as select * from read_csv('{path}', header = true)")
    con.execute(CORE_VIEWS)
    return con


def rows(sql: str) -> list[tuple]:
    return database().execute(sql).fetchall()


def value(sql: str) -> object:
    return rows(sql)[0][0]


@pytest.mark.parametrize("name", sorted(INVARIANTS))
def test_invariant_holds(name: str) -> None:
    found = rows(INVARIANTS[name])
    assert not found, f"{name}: {len(found)} rows, first {found[:5]}"


def test_key_person_manages_about_forty_hourly_associates() -> None:
    reports = rows(
        """
        select j.pay_basis, a.department_id, count(*)
        from core_assignments as a inner join core_jobs as j on j.job_id = a.job_id
        where a.manager_employee_id = 4012
            and date '2025-01-01' between a.valid_from_date
            and coalesce(a.valid_to_date, date '2026-11-30')
        group by 1, 2
        """
    )
    assert len(reports) == 1 and reports[0][:2] == ("hourly", "south_picking")
    assert 36 <= reports[0][2] <= 44
    job = value(
        "select job_title from core_assignments join core_jobs using (job_id) "
        f"where employee_id = {KEY_PERSON_ID} and valid_to_date is null"
    )
    assert job == "Shift manager"


def test_three_histories_have_someone_to_show() -> None:
    _, run = generated()
    daily = run.daily
    south = []
    for person in daily.people:
        if not (person.exit_type == "voluntary" and person.exit is not None):
            continue
        if not dt.date(2025, 1, 1) <= person.exit <= dt.date(2025, 2, 28):
            continue
        manager = period_at(person, person.exit)[4]
        months = D.whole_months(person.last_promotion(person.exit), person.exit)
        weeks = streak(daily.ot_week[person.key], person.exit)
        if manager is not None and manager.employee_id == KEY_PERSON_ID and weeks >= 6:
            if months >= 24:
                south.append(person.employee_id)
    assert south, "no resignation in January or February 2025 fits the South history"
    moves = value(
        "select count(*) from core_lifecycle_events where event_type = 'transfer' "
        "and from_department_id = 'customer_support' and to_department_id = 'ai_automation'"
    )
    assert moves >= 1
    north = value(
        """
        select count(*) from core_employees as e
        where e.hire_date <= date '2023-01-01'
            and coalesce(e.exit_date, date '2026-11-30') >= date '2025-12-31'
            and exists (
                select 1 from core_assignments as a
                join core_departments as d using (department_id)
                join core_jobs as j using (job_id)
                where a.employee_id = e.employee_id and d.site_id = 'north'
                    and j.pay_basis = 'hourly' and a.valid_from_date <= date '2023-01-01'
                    and coalesce(a.valid_to_date, date '2026-11-30') >= date '2025-12-31'
            )
        """
    )
    assert north >= 1


def test_pay_basis_follows_the_story() -> None:
    jobs = dict(rows("select job_id, pay_basis from core_jobs"))
    assert all(jobs[f"fulfilment_associate_{n}"] == "hourly" for n in (1, 2, 3))
    assert {b for j, b in jobs.items() if j.startswith("support_")} == {"salaried"}
    hourly_elsewhere = value(
        """
        select count(*) from core_assignments join core_jobs using (job_id)
        join core_departments using (department_id)
        where pay_basis = 'hourly' and site_id not in ('north', 'south')
        """
    )
    assert hourly_elsewhere == 0
    agents_rostered = value(
        "select count(distinct employee_id) from core_scheduled_shifts where site_id = 'support'"
    )
    assert agents_rostered > 100


DAY_HOURS = """
with days as (
    select employee_id, work_date,
           min(case when punch_type = 'in' then punch_local_at end) as first_in,
           min(case when punch_type = 'out' then punch_local_at end) as first_out
    from core_clock_punches group by employee_id, work_date
)
select d.employee_id, d.work_date,
       round((epoch(d.first_out) - epoch(d.first_in) - s.break_minutes * 60) / 3600.0, 2)
           - (epoch(s.shift_end_time) - epoch(s.shift_start_time) - s.break_minutes * 60)
           / 3600.0 as extra_hours
from days as d
inner join core_scheduled_shifts as s
    on s.employee_id = d.employee_id and s.shift_date = d.work_date
where d.first_out is not null
"""


def test_files_encode_the_planted_overtime() -> None:
    _, run = generated()
    planted = {
        (p.employee_id, dt.date.fromordinal(o)): units * 0.05
        for p in run.daily.people
        for o, units in run.daily.cal[p.key].overtime.items()
        if o not in run.daily.cal[p.key].missing
    }
    found = {
        (emp, day): round(extra, 2)
        for emp, day, extra in rows(f"select * from ({DAY_HOURS}) where extra_hours > 0")
    }
    assert found.keys() == planted.keys()
    assert all(abs(found[k] - planted[k]) < 0.006 for k in planted)


def test_salaried_staff_log_no_overtime() -> None:
    found = value(
        f"""
        select count(*) from ({DAY_HOURS}) as h
        inner join core_assignments as a
            on a.employee_id = h.employee_id
            and h.work_date between a.valid_from_date and coalesce(a.valid_to_date, {LAST})
        inner join core_jobs as j on j.job_id = a.job_id
        where j.pay_basis = 'salaried' and h.extra_hours > 0
        """
    )
    assert found == 0


MISSING_BY_RULE = """
with ordered as (
    select *, lag(punch_type) over w as previous_type, lag(punch_local_at) over w as previous_at
    from core_clock_punches
    window w as (partition by employee_id order by punch_local_at, punch_id)
),
flagged as (
    select *, coalesce(previous_type = punch_type
           and punch_local_at <= previous_at + interval 2 minute, false) as is_double
    from ordered
),
clock_ins as (
    select employee_id, work_date, punch_local_at,
           lead(punch_local_at) over (partition by employee_id order by punch_local_at)
               as next_in
    from flagged where punch_type = 'in' and not is_double
)
select distinct i.employee_id, i.work_date from clock_ins as i
where not exists (
    select 1 from core_clock_punches as o
    where o.employee_id = i.employee_id and o.punch_type = 'out'
        and o.punch_local_at > i.punch_local_at
        and o.punch_local_at < least(
            coalesce(i.next_in, timestamp '9999-12-31'), i.punch_local_at + interval 16 hour
        )
)
"""


def test_files_encode_the_planted_missing_clock_outs() -> None:
    _, run = generated()
    planted = {
        (p.employee_id, dt.date.fromordinal(o))
        for p in run.daily.people
        for o in run.daily.cal[p.key].missing
    }
    found = set(rows(MISSING_BY_RULE))
    assert found == planted


def test_anomalies_sit_at_plausible_levels() -> None:
    days = value("select count(distinct (employee_id, work_date)) from core_clock_punches")
    doubles = value(
        """
        select count(*) from (
            select employee_id, work_date, punch_type from core_clock_punches
            group by 1, 2, 3 having count(*) > 1
        )
        """
    )
    late = value(
        """
        select count(*) from (
            select p.employee_id, p.work_date, min(p.punch_local_at) as first_in,
                   any_value(s.shift_start_time) as start
            from core_clock_punches as p
            inner join core_scheduled_shifts as s
                on s.employee_id = p.employee_id and s.shift_date = p.work_date
            where p.punch_type = 'in' group by 1, 2
        ) where epoch(cast(first_in as time)) - epoch(start) > 300
        """
    )
    assert 0.003 < doubles / days < 0.01
    assert 0.02 < late / days < 0.05


def test_rows_sit_in_the_phase_spec_ranges() -> None:
    _, run = generated()
    ranges = {
        "hr_sites": (4, 4),
        "hr_departments": (14, 14),
        "leave_types": (3, 3),
        "operations_company_events": (7, 7),
        "hr_jobs": (20, 120),
        "hr_employees": (2200, 3000),
        "hr_assignments": (2500, 15000),
        "hr_compensation": (3000, 40000),
        "hr_lifecycle_events": (6000, 30000),
        "hr_public_holidays": (150, 200),
        "time_clock_punches": (900_000, 2_000_000),
        "operations_shifts": (450_000, 1_000_000),
        "leave_requests": (8000, 50000),
        "finance_department_budgets": (600, 660),
    }
    for name, (low, high) in ranges.items():
        assert low <= run.counts[name] <= high, f"{name}: {run.counts[name]}"


def test_daily_data_starts_in_2023() -> None:
    first = value("select min(shift_date) from core_scheduled_shifts")
    assert first >= dt.date(2023, 1, 1)
    assert dt.date.fromordinal(START_ORD) == dt.date(2023, 1, 1)
