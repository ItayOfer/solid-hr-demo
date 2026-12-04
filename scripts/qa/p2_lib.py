"""P2-T6 helpers: Markdown, samples and employee histories for the G5 evidence.

`p2_qa.py` runs it all (docs/phases/P2.md, "P2-T6 G5 evidence"); `p2_charts.py` draws the charts.
SELECT queries only. Every query is ordered, so a rerun on the same data writes the same Markdown.
Nothing here names the account, user, role or warehouse.
"""

from __future__ import annotations

import datetime as dt
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gates"))
from sfconn import ROOT  # noqa: E402

OUT = ROOT / "docs" / "phases" / "P2-qa"
SAMPLE_SEED = "p2-qa-sample"
SAMPLE_ROWS = 20
MANAGER = 4012

Row = tuple[Any, ...]


# --- Markdown helpers ---------------------------------------------------------------------------


def cell(value: Any) -> str:
    """One Markdown table cell: nulls as NULL, dates as ISO, `|` and line breaks escaped."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        text = "true" if value else "false"
    elif isinstance(value, float):
        text = f"{value:.4f}".rstrip("0").rstrip(".")
    elif isinstance(value, dt.datetime):
        text = value.isoformat(sep=" ")
    elif isinstance(value, dt.date | dt.time):
        text = value.isoformat()
    else:
        text = str(value)
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def md_table(columns: Sequence[str], rows: Sequence[Row]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def sql_block(sql: str) -> str:
    return "```sql\n" + sql.strip() + "\n```"


def fetch(cur: Any, sql: str) -> tuple[list[str], list[Row]]:
    """Run one SELECT; the column names (lower case) and every row."""
    cur.execute(sql)
    columns = [d[0].lower() for d in cur.description]
    return columns, [tuple(r) for r in cur.fetchall()]


def rows_of(cur: Any, sql: str) -> list[Row]:
    return fetch(cur, sql)[1]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip("\n") + "\n", encoding="utf-8")


# --- Samples ------------------------------------------------------------------------------------


def sample_sql(table: str, columns: Sequence[str], key: Sequence[str], limit: int) -> str:
    """The rows of one core table: all of them when it is small, otherwise `limit` rows picked by
    a seeded hash of the primary key. Shown in primary-key order."""
    cols = ", ".join(columns)
    keys = ", ".join(key)
    text_key = "concat_ws('|', " + ", ".join(f"cast({k} as varchar)" for k in key) + ")"
    ranked = (
        f"select {cols} from {table}"
        f" order by md5(concat('{SAMPLE_SEED}:{table}:', {text_key})), {keys} limit {limit}"
    )
    return f"select {cols} from ({ranked}) as picked order by {keys}"


def sample_page(cur: Any, name: str, table: dict[str, Any]) -> str:
    columns = [c["name"] for c in table["columns"]]
    key = table["primary_key"]
    total = rows_of(cur, f"select count(*) from {name}")[0][0]
    limit = SAMPLE_ROWS if total > SAMPLE_ROWS else total
    sql = sample_sql(name, columns, key, max(limit, 1))
    _, rows = fetch(cur, sql)
    how = (
        f"every row ({total})"
        if total <= SAMPLE_ROWS
        else f"{SAMPLE_ROWS} of {total:,} rows, picked by a seeded hash of the primary key "
        f"({', '.join(key)})"
    )
    return (
        f"# {name}\n\n{table.get('comment', '')}\n\nShown: {how}. Columns in spec order. "
        "Contact details are the generator's fictional ones.\n\n"
        + md_table(columns, rows)
        + "\n\n"
        + sql_block(sql)
    )


# --- Histories: who to show ---------------------------------------------------------------------

SOUTH_LEAVER_SQL = f"""
select l.employee_id
from mart_fct_lifecycle_event as l
join mart_fct_employee_month as m
  on m.employee_id = l.employee_id and m.month_start_date = l.event_month_start_date
where l.event_type = 'exit' and l.is_voluntary_exit and l.site_id = 'south'
  and l.manager_employee_id = {MANAGER}
  and l.event_date between date '2025-01-01' and date '2025-02-28'
  and m.current_overtime_streak_weeks >= 6 and m.months_since_last_promotion >= 24
order by l.employee_id
limit 1
"""

AI_MOVE_SQL = """
select employee_id
from mart_fct_lifecycle_event
where event_type = 'transfer' and from_department_id = 'customer_support'
  and to_department_id = 'ai_automation' and pay_change_pct > 0
order by abs(pay_change_pct - 0.12), employee_id
limit 1
"""

NORTH_PLANNER_SQL = """
with periods(period, from_month, to_month) as (
  select column1, column2, column3 from values
    ('peak 2023', date '2023-11-01', date '2023-12-01'),
    ('before 2024', date '2024-01-01', date '2024-06-01'),
    ('after 2024', date '2024-08-01', date '2024-10-01'),
    ('year 2025', date '2025-01-01', date '2025-10-01'),
    ('peak 2024', date '2024-11-01', date '2024-12-01')
),
north as (
  select
    max(case when period = 'after 2024' then avg_hours end) as after_2024,
    max(case when period = 'year 2025' then avg_hours end) as year_2025,
    max(case when period = 'peak 2024' then avg_hours end) as peak_2024
  from (
    select p.period, sum(m.overtime_hours) / (sum(m.employed_days) / 7.0) as avg_hours
    from periods as p
    join mart_fct_employee_month as m
      on m.month_start_date between p.from_month and p.to_month
      and m.site_id = 'north' and m.pay_basis = 'hourly'
    group by p.period
  ) as north_by_period
),
workers as (
  select employee_id
  from mart_fct_employee_month
  where site_id = 'north' and pay_basis = 'hourly'
    and month_start_date between date '2023-01-01' and date '2025-12-01'
  group by employee_id
  having count(*) = 36
),
person as (
  select employee_id,
    max(case when period = 'peak 2023' then avg_hours end) as peak_2023,
    max(case when period = 'before 2024' then avg_hours end) as before_2024,
    max(case when period = 'after 2024' then avg_hours end) as after_2024,
    max(case when period = 'year 2025' then avg_hours end) as year_2025,
    max(case when period = 'peak 2024' then avg_hours end) as peak_2024
  from (
    select m.employee_id, p.period,
      sum(m.overtime_hours) / (sum(m.employed_days) / 7.0) as avg_hours
    from workers as w
    join mart_fct_employee_month as m on m.employee_id = w.employee_id
    join periods as p on m.month_start_date between p.from_month and p.to_month
    group by m.employee_id, p.period
  ) as by_period
  group by employee_id
)
select person.employee_id
from person
cross join north
where person.after_2024 < person.before_2024
  and person.year_2025 < person.before_2024
  and person.peak_2024 < person.peak_2023
order by abs(person.after_2024 - north.after_2024)
  + abs(person.year_2025 - north.year_2025)
  + abs(person.peak_2024 - north.peak_2024),
  person.employee_id
limit 1
"""


def pick_employee(cur: Any, sql: str, what: str) -> int:
    """The employee a history is about: the first row of the selection query."""
    rows = rows_of(cur, sql)
    if not rows:
        raise SystemExit(f"no employee found for {what}")
    return int(rows[0][0])


# --- Histories: the person's tables -------------------------------------------------------------


def person_queries(emp: int) -> list[tuple[str, str]]:
    """Title and SELECT for each table of a history, for one employee_id."""
    return [
        (
            "Profile (no contact details)",
            f"select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date,"
            f" exit_type, exit_reason from core_employees where employee_id = {emp}",
        ),
        (
            "Assignments",
            "select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title,"
            " j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date"
            " from core_assignments as a"
            " join core_departments as d on d.department_id = a.department_id"
            " join core_jobs as j on j.job_id = a.job_id"
            f" where a.employee_id = {emp} order by a.valid_from_date, a.assignment_id",
        ),
        (
            "Pay periods",
            "select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd,"
            " change_reason, valid_from_date, valid_to_date from core_compensation"
            f" where employee_id = {emp} order by valid_from_date, compensation_id",
        ),
        (
            "Lifecycle events",
            "select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit,"
            " site_id, department_id, manager_employee_id, from_department_id, to_department_id,"
            " old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd,"
            " pay_change_pct from mart_fct_lifecycle_event"
            f" where employee_id = {emp} order by event_date, lifecycle_event_id",
        ),
        (
            "Leave requests",
            "select leave_request_id, leave_type_id, start_date, end_date, leave_days,"
            " request_status from core_leave_requests"
            f" where employee_id = {emp} order by start_date, leave_request_id",
        ),
        (
            "Hours, overtime and leave by month",
            "select month_start_date, site_id, department_id, job_id, manager_employee_id,"
            " employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours,"
            " sick_leave_days, vacation_leave_days, unpaid_leave_days,"
            " current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd"
            f" from mart_fct_employee_month where employee_id = {emp} order by month_start_date",
        ),
    ]


def window_queries(emp: int, start: dt.date, end: dt.date) -> list[tuple[str, str]]:
    """The days and the raw punches in a window around the moment the history is about."""
    span = f"between date '{start.isoformat()}' and date '{end.isoformat()}'"
    return [
        (
            f"Days {start.isoformat()} to {end.isoformat()}",
            "select work_date, site_id, department_id, is_scheduled, shift_planning_method,"
            " scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours,"
            " overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id"
            f" from mart_fct_employee_day where employee_id = {emp} and work_date {span}"
            " order by work_date",
        ),
        (
            f"Punches {start.isoformat()} to {end.isoformat()}",
            "select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at,"
            " is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches"
            f" where employee_id = {emp} and work_date {span} order by punch_local_at, punch_id",
        ),
    ]


def section(cur: Any, title: str, sql: str, empty: str = "No rows.") -> tuple[str, list[Row]]:
    """A table with its SQL, as Markdown, and its rows."""
    columns, rows = fetch(cur, sql)
    body = md_table(columns, rows) if rows else f"_{empty}_"
    return f"### {title}\n\n{body}\n\n{sql_block(sql)}\n", rows


def money(value: Any) -> str:
    return f"${float(value):,.0f}"


def day(value: dt.date) -> str:
    return f"{value.day} {value.strftime('%B %Y')}"


def history_page(
    cur: Any,
    title: str,
    emp: int,
    why: str,
    fit: str,
    selection: str,
    extra: list[tuple[str, str]],
    window: tuple[dt.date, dt.date],
    narrative: Any,
) -> str:
    """One history file: the plain-words story, how it fits, then every table with its SQL."""
    parts, data = [], {}
    for name, sql in person_queries(emp):
        text, data[name] = section(cur, name, sql)
        parts.append(text)
    for name, sql in extra:
        text, data[name] = section(cur, name, sql)
        parts.append(text)
    for name, sql in window_queries(emp, *window):
        text, _ = section(cur, name, sql, "No rows: no shift, punch or leave on these days.")
        parts.append(text)
    told = narrative(cur, emp, data)
    return (
        f"# {title}\n\nemployee_id **{emp}**. Fictional person; contact details left out.\n\n"
        f"## In plain words\n\n{told}\n\n## How it fits the story\n\n{fit}\n\n"
        f"## Why this person\n\n{why}\n\n{sql_block(selection)}\n\n## The tables\n\n"
        + "\n".join(parts)
    )


def first_row(data: dict[str, list[Row]], name: str) -> Row:
    return data[name][0]


def article(phrase: str) -> str:
    return "an" if phrase[:1].lower() in "aeiou" else "a"


def role(title: str) -> str:
    """'a lead fulfilment associate', 'an AI automation engineer'."""
    lowered = title if title[:2].isupper() else title[:1].lower() + title[1:]
    return f"{article(lowered)} {lowered}"


def names(cur: Any) -> dict[str, str]:
    """Department and site names by id, for the plain-words text."""
    found = {}
    for sql in (
        "select department_id, department_name from core_departments",
        "select site_id, site_name from core_sites",
    ):
        found.update({row[0]: row[1] for row in rows_of(cur, sql)})
    return found


def pay_line(data: dict[str, list[Row]]) -> str:
    pays = data["Pay periods"]
    first, last = pays[0], pays[-1]
    start = f"${float(first[1]):.2f} an hour (" if first[1] is not None else ""
    end = ")" if first[1] is not None else ""
    return (
        f"Pay started at {start}{money(first[3])} a year{end} and ended at {money(last[3])} "
        f"a year, after {len(pays) - 1} changes."
    )


def place(row: Row, label: dict[str, str]) -> str:
    """'a lead fulfilment associate in South picking and packing at South fulfilment centre'."""
    return f"{role(row[4])} in {label[row[1]]} at {label[row[2]]}"


def south_leaver_text(cur: Any, emp: int, data: dict[str, list[Row]]) -> str:
    label = names(cur)
    prof = first_row(data, "Profile (no contact details)")
    last = data["Assignments"][-1]
    events = data["Lifecycle events"]
    promos = [e for e in events if e[2] == "promotion"]
    exit_event = [e for e in events if e[2] == "exit"][-1]
    final = data["Hours, overtime and leave by month"][-1]
    weekly = (
        "select cast(sum(overtime_hours) as double) / (sum(employed_days) / 7.0)"
        " from mart_fct_employee_month where month_start_date between date '2024-01-01'"
        " and date '2024-10-01' and "
    )
    longest = rows_of(
        cur,
        "select max(longest_overtime_streak_weeks) from mart_fct_employee_month"
        f" where employee_id = {emp}",
    )[0][0]
    anywhere = rows_of(
        cur, "select max(longest_overtime_streak_weeks) from mart_fct_employee_month"
    )[0][0]
    own = rows_of(cur, weekly + f"employee_id = {emp}")[0][0]
    south = rows_of(cur, weekly + "site_id = 'south' and pay_basis = 'hourly'")[0][0]
    promo = (
        f"The last promotion was on {day(promos[-1][1])}." if promos else "There was no promotion."
    )
    return (
        f"{prof[1]} {prof[2]} was hired on {day(prof[5])} and, by the end, worked as "
        f"{place(last, label)}, reporting to employee {last[7]}. {pay_line(data)} {promo} "
        f"By the exit month, {int(final[14])} months had passed since a promotion.\n\n"
        f"This is a chronic overtime case. Over January to October 2024 {prof[1]} worked "
        f"{own:.1f} overtime hours a week, against {south:.1f} for South's hourly staff as a "
        f"whole. The longest unbroken run of overtime weeks was {int(longest)}, and "
        f"{int(final[13])} weeks was still running in the exit month. Long runs like this are "
        f"part of the data, not an error (the longest anywhere is {int(anywhere)} weeks).\n\n"
        f"{prof[1]} resigned on {day(exit_event[1])} (reason: {exit_event[3]}), while managed "
        f"by employee {exit_event[7]}."
    )


def ai_move_text(cur: Any, emp: int, data: dict[str, list[Row]]) -> str:
    label = names(cur)
    prof = first_row(data, "Profile (no contact details)")
    assigns = data["Assignments"]
    events = data["Lifecycle events"]
    move = [e for e in events if e[2] == "transfer"][0]
    before = [a for a in assigns if a[9] is not None and a[9] < move[1]][-1]
    after = [a for a in assigns if a[8] == move[1]][0]
    later = [e for e in events if e[1] > move[1] and e[2] == "promotion"]
    counts = rows_of(
        cur,
        f"select sum(case when work_date < date '{move[1].isoformat()}' then 1 else 0 end),"
        f" sum(case when work_date >= date '{move[1].isoformat()}' then 1 else 0 end)"
        f" from mart_fct_employee_day where employee_id = {emp} and is_scheduled",
    )[0]
    afterwards = (
        f" A promotion followed on {day(later[0][1])} (+{float(later[0][14]) * 100:.1f}%)."
        if later
        else ""
    )
    still = "is still employed" if prof[6] is None else f"left on {day(prof[6])}"
    return (
        f"{prof[1]} {prof[2]} was hired on {day(prof[5])}. Until {day(move[1] - dt.timedelta(1))} "
        f"{prof[1]} worked as {place(before, label)}, on rostered shifts. On {day(move[1])} "
        f"{prof[1]} moved to {label[after[1]]} as {role(after[4])} (reason: {move[3]}). Pay "
        f"went from {money(move[12])} to {money(move[13])} a year, a raise of "
        f"{float(move[14]) * 100:.1f}%.{afterwards}\n\n"
        f"The daily data starts on 1 January 2023. From {day(max(prof[5], dt.date(2023, 1, 1)))} "
        f"to the move the person had {int(counts[0] or 0)} scheduled shifts, and "
        f"{int(counts[1] or 0)} after it: head-office staff have no rosters. {prof[1]} {still}. "
        "In the lifecycle table the transfer row shows the new department and site but the "
        "old manager; the new manager appears from the next event."
    )


def north_planner_text(cur: Any, emp: int, data: dict[str, list[Row]]) -> str:
    label = names(cur)
    prof = first_row(data, "Profile (no contact details)")
    last = data["Assignments"][-1]
    overtime = data["Overtime before and after the planner (average weekly overtime hours)"]
    shifts = data["Shifts by planning method"]
    groups = {r[0]: r for r in data[GROUPS_TITLE]}
    verb, still = (
        ("works as", "is still employed")
        if prof[6] is None
        else ("worked as", f"left on {day(prof[6])}")
    )
    before, after, peak23, peak24 = overtime[2], overtime[3], overtime[1], overtime[4]
    mine = "heavy" if float(before[1]) > float(before[2]) else "light"
    heavy, light = groups["heavy"], groups["light"]
    return (
        f"{prof[1]} {prof[2]} was hired on {day(prof[5])} and {verb} {place(last, label)}. "
        f"{pay_line(data)} {prof[1]} {still}.\n\n"
        f"Shifts were planned by hand until {day(shifts[0][3])} and by the AI planner from "
        f"{day(shifts[1][2])}. In the November-December peak of 2023 {prof[1]} averaged "
        f"{float(peak23[1]):.1f} overtime hours a week, against {float(peak23[2]):.1f} for "
        f"North's hourly staff; in the 2024 peak, with the planner, {float(peak24[1]):.1f} "
        f"against {float(peak24[2]):.1f}. In ordinary months it fell from "
        f"{float(before[1]):.1f} (January to June 2024) to {float(after[1]):.1f} (August to "
        f"October 2024), against {float(before[2]):.1f} and {float(after[2]):.1f} for North.\n\n"
        f"North's hourly average of {float(before[2]):.1f} before the planner describes nobody. "
        f"Of the {int(heavy[1]) + int(light[1])} workers there for all 36 months, "
        f"{int(heavy[1])} were heavy overtime workers (about {float(heavy[2]):.1f} hours a "
        f"week) and {int(light[1])} light ones (about {float(light[2]):.1f}). The planner "
        f"evened overtime out: the heavy group fell to {float(heavy[3]):.1f} and the light "
        f"group rose to {float(light[3]):.1f} (August to October 2024; "
        f"{float(heavy[4]):.1f} and {float(light[4]):.1f} in January to October 2025). "
        f"{prof[1]} is in the {mine} group."
    )


GROUPS_TITLE = "Two groups of North workers (present all 36 months, January 2023 to December 2025)"


def _window(start: str, end: str, name: str) -> str:
    """One worker's average weekly overtime hours over a run of months."""
    inside = f"m.month_start_date between date '{start}' and date '{end}'"
    return (
        f" sum(case when {inside} then m.overtime_hours end)"
        f" / (sum(case when {inside} then m.employed_days end) / 7.0) as {name}"
    )


def north_extras(emp: int) -> list[tuple[str, str]]:
    periods = (
        "(values ('Jan-Oct 2023', date '2023-01-01', date '2023-10-01'),"
        " ('Nov-Dec 2023 peak, before the planner', date '2023-11-01', date '2023-12-01'),"
        " ('Jan-Jun 2024, before the planner', date '2024-01-01', date '2024-06-01'),"
        " ('Aug-Oct 2024, with the planner', date '2024-08-01', date '2024-10-01'),"
        " ('Nov-Dec 2024 peak, with the planner', date '2024-11-01', date '2024-12-01'),"
        " ('Jan-Oct 2025, with the planner', date '2025-01-01', date '2025-10-01'),"
        " ('Nov-Dec 2025 peak, with the planner', date '2025-11-01', date '2025-12-01'))"
        " as p(period, from_month, to_month)"
    )
    return [
        (
            "Overtime before and after the planner (average weekly overtime hours)",
            "select p.period,"
            f" round(sum(case when m.employee_id = {emp} then m.overtime_hours end)"
            f" / (sum(case when m.employee_id = {emp} then m.employed_days end) / 7.0), 2)"
            " as this_person,"
            " round(sum(m.overtime_hours) / (sum(m.employed_days) / 7.0), 2)"
            " as north_hourly_average"
            f" from {periods}"
            " join mart_fct_employee_month as m"
            " on m.month_start_date between p.from_month and p.to_month"
            " and m.site_id = 'north' and m.pay_basis = 'hourly'"
            " group by p.period, p.from_month order by p.from_month",
        ),
        (
            GROUPS_TITLE,
            "with workers as (select employee_id from mart_fct_employee_month"
            " where site_id = 'north' and pay_basis = 'hourly'"
            " and month_start_date between date '2023-01-01' and date '2025-12-01'"
            " group by employee_id having count(*) = 36),"
            " person as (select m.employee_id,"
            + _window("2024-01-01", "2024-06-01", "before_2024")
            + ","
            + _window("2024-08-01", "2024-10-01", "after_2024")
            + ","
            + _window("2025-01-01", "2025-10-01", "year_2025")
            + " from workers as w join mart_fct_employee_month as m"
            " on m.employee_id = w.employee_id group by m.employee_id),"
            " north as (select sum(overtime_hours) / (sum(employed_days) / 7.0) as before_2024"
            " from mart_fct_employee_month where site_id = 'north' and pay_basis = 'hourly'"
            " and month_start_date between date '2024-01-01' and date '2024-06-01')"
            " select case when person.before_2024 > north.before_2024 then 'heavy' else 'light'"
            " end as overtime_group, count(*) as workers,"
            " round(avg(person.before_2024), 2) as jan_jun_2024,"
            " round(avg(person.after_2024), 2) as aug_oct_2024,"
            " round(avg(person.year_2025), 2) as jan_oct_2025"
            " from person cross join north group by 1 order by 1",
        ),
        (
            "Shifts by planning method",
            "select planning_method, count(*) as shifts, min(shift_date) as first_shift,"
            " max(shift_date) as last_shift, round(avg(scheduled_hours), 2) as avg_scheduled_hours"
            f" from core_scheduled_shifts where employee_id = {emp}"
            " group by planning_method order by first_shift, planning_method",
        ),
    ]


def histories(cur: Any) -> dict[str, str]:
    leaver = pick_employee(cur, SOUTH_LEAVER_SQL, "the South leaver")
    mover = pick_employee(cur, AI_MOVE_SQL, "the move into the AI team")
    worker = pick_employee(cur, NORTH_PLANNER_SQL, "the North worker")
    exit_date = rows_of(cur, f"select exit_date from core_employees where employee_id = {leaver}")[
        0
    ][0]
    move_date = rows_of(
        cur,
        "select event_date from mart_fct_lifecycle_event"
        f" where employee_id = {mover} and event_type = 'transfer'",
    )[0][0]
    return {
        "south_leaver.md": history_page(
            cur,
            "A South resignation in employee 4012's team",
            leaver,
            "The first employee, by id, who resigned from South in January or February 2025, had "
            f"employee {MANAGER} as their manager at exit (the exit event's manager), and in the "
            "exit month had a current overtime streak of 6 weeks or more and 24 months or more "
            "since a promotion.",
            "This is the story's cost beat: South's resignations jump in January and February "
            "2025, concentrated in one manager's teams and among people with long overtime "
            "streaks and no promotion in two years. The monthly table shows overtime in every "
            "month and the months since a promotion growing, then the exit. The days table "
            "shows the person's last two weeks of work.",
            SOUTH_LEAVER_SQL,
            [],
            (exit_date - dt.timedelta(days=13), exit_date),
            south_leaver_text,
        ),
        "ai_team_move.md": history_page(
            cur,
            "A support agent who moved into the AI team, with a raise",
            mover,
            "Among transfers from customer_support to ai_automation with a raise, the one whose "
            "raise is closest to the story's 12%; ties go to the lower employee_id.",
            "This is the rollout beat: the AI and Automation team fills partly by transfers from "
            "support, each with a raise of about 12%. Before the move the person is rostered "
            "at the support centre; after it, in a head-office department, there are no shifts "
            "or punches.",
            AI_MOVE_SQL,
            [],
            (move_date - dt.timedelta(days=7), move_date + dt.timedelta(days=6)),
            ai_move_text,
        ),
        "north_planner.md": history_page(
            cur,
            "A North hourly worker before and after the AI shift planner",
            worker,
            "An hourly worker at North in every month from January 2023 to December 2025 (36 "
            "months), whose overtime fell after the planner in all three comparisons: August to "
            "October 2024 and January to October 2025 against January to June 2024, and the "
            "2024 November-December peak against 2023's. Among them, the one closest to North's "
            "hourly average after the planner (the sum of the differences over August to October "
            "2024, January to October 2025 and the 2024 peak), with North's figures computed in "
            "the query; ties go to the lower employee_id. Why not closest to North's average "
            "before the planner: see the table of the two groups below.",
            "This is the split beat: after the planner goes live on 1 July 2024 North's overtime "
            "falls, in ordinary months and most in the November-December peak. For this person "
            "the table below should show lower overtime after 1 July 2024 than before, as it "
            "does for North overall. The planner also evened overtime out across workers: see "
            "the two groups below.",
            NORTH_PLANNER_SQL,
            north_extras(worker),
            (dt.date(2024, 6, 24), dt.date(2024, 7, 7)),
            north_planner_text,
        ),
    }
