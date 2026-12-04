"""The README of docs/phases/P2-qa: one short section per G5 hand check, linking every file.

Every number in it comes from `facts` (p2_facts.py), read from the warehouse by the same run;
the sentences around the numbers are fixed text.
"""

from __future__ import annotations

from typing import Any


def month_name(value: Any) -> str:
    return f"{value.strftime('%B %Y')}"


def chart_notes(f: dict[str, Any]) -> tuple[tuple[str, str, str], ...]:
    ai_month, ai_first = f["ai_first"]
    return (
        (
            "r1_headcount_hires_exits.png",
            "R1",
            f"Headcount by site, with hires and exits per month. Should show {f['hc_start']} "
            f"people in January 2023 growing to {f['hc_end']} in November 2026, North and South "
            f"creeping up, and support shrinking from January 2025. Exits spike in January 2025 "
            f"({f['exits_jan_2025']}).",
        ),
        (
            "r1_voluntary_turnover.png",
            "R1",
            f"Voluntary turnover by site, and for employee 4012's direct reports. In January "
            f"2025 it should show South at {f['turn_south']:.1f}% against North at "
            f"{f['turn_north']:.1f}%, support at {f['turn_support']:.1f}% and head office at "
            f"{f['turn_head_office']:.1f}%, and 4012's team at {f['turn_team']:.1f}%.",
        ),
        (
            "r2_headcount_by_department.png",
            "R2",
            f"Headcount of each department. Should show the AI and Automation team appearing in "
            f"{month_name(ai_month)} ({ai_first} people) and growing to {f['ai_end']} by "
            f"November 2026, and customer support holding at {f['support_dec_2024']} in "
            f"December 2024, then falling to {f['support_end']}.",
        ),
        (
            "r2_span_of_control.png",
            "R2",
            f"Average people per manager at month end. In November 2026: North "
            f"{f['span_north']:.1f}, South {f['span_south']:.1f}, support "
            f"{f['span_support']:.1f}, head office {f['span_head_office']:.1f}, company "
            f"{f['span_company']:.1f}. The fulfilment sites run wide.",
        ),
        (
            "r3_overtime_by_site.png",
            "R3",
            f"Average weekly overtime per hourly worker at North and South. Should show equal "
            f"peaks over November and December 2023 (North {f['peak_2023']:.1f}, South "
            f"{f['peak_2023_south']:.1f}). North's everyday level falls after its planner "
            f"(1 July 2024) from {f['north_before']:.1f} (January to June 2024) to "
            f"{f['north_after']:.1f} (July to October) and {f['north_2025']:.1f} (January to "
            f"May 2025); its 2024 peak is {f['north_peak_2024']:.1f}. South, still planning by "
            f"hand, goes from {f['south_before']:.1f} (January to June 2024) to "
            f"{f['south_after']:.1f} (July to October), with a 2024 peak of "
            f"{f['south_peak_2024']:.1f}; after its planner (2 June 2025) it falls from "
            f"{f['south_pre_planner']:.1f} (January to May 2025) to "
            f"{f['south_post_planner']:.1f} (June to October).",
        ),
        (
            "r3_south_missing_clock_outs.png",
            "R3",
            f"Missing clock-outs by week. Should show South at {f['clock_first_week']:.1f}% in "
            f"the week of its clock replacement (10 March 2025), falling through April, and "
            f"{f['clock_after']:.1f}% from 21 April; North stays flat.",
        ),
        (
            "r4_sick_leave_and_absence.png",
            "R4",
            "Sick days per employee, and weekly absence and illness rates, by month. Should "
            "show winter highs and summer lows, with the long-run averages inside the orange "
            "(absence) and blue (illness) bands.",
        ),
        (
            "r5_promotions_and_transfers.png",
            "R5",
            f"Promotions and transfers per month. Should show {f['promotions_per_month']:.1f} "
            f"promotions a month on average (January 2023 to November 2026), and transfers "
            f"into the AI team from May 2024, mostly from support.",
        ),
        (
            "r5_raises_by_event_type.png",
            "R5",
            f"Pay change by event type, for events from 1 January 2023 to 30 November 2026 "
            f"(the salary-budget rate's period). Should show salary adjustments averaging "
            f"{f['raise_salary'] * 100:.1f}% ({f['n_salary']:,} events), promotions "
            f"{f['raise_promotion'] * 100:.1f}% ({f['n_promotion']}), transfers into the AI "
            f"team {f['raise_ai'] * 100:.1f}% ({f['n_ai']}), and other transfers "
            f"{f['raise_other'] * 100:.1f}% ({f['n_other']}).",
        ),
    )


def readme(core_tables: list[str], f: dict[str, Any]) -> str:
    charts = "\n".join(
        f"- [{name}](charts/{name}) ({area}): {note}" for name, area, note in chart_notes(f)
    )
    samples = "\n".join(f"- [{t}](samples/{t}.md)" for t in core_tables)
    return f"""# P2 G5 evidence

Written by `make qa-p2` (`scripts/qa/p2_qa.py`) from the tables in `TEST_SANDBOX.ASSIGNMENT_ITAY`.
Every measured number in this README is read from the warehouse by that run; rerun it and the
Markdown comes out identical. Parcelo is fictional. All names, emails, phone numbers and addresses
are the generator's invented ones (emails end in `.example`, phone numbers use the 555 range).

Reading notes:

- Chronic overtime: some hourly workers, mostly at South, work overtime every week for a long
  time. The longest streak is {f["longest_streak"]} weeks (the largest current one is
  {f["largest_current_streak"]}). It is planted (the story's cost beat), not an error.
- A month's opening headcount need not equal the previous month's closing headcount: exits on
  a month's last day, and hires on the 1st, fall between them by the spec's definitions.
- Leave days count weekdays only. When a sick spell covers a weekend, that weekend's shifts
  come off the roster and are not counted as leave either.
- In the lifecycle table the manager on a transfer row is the one before the move (the new
  manager appears from the next event). The department and site are the new ones.
- `worked_hours` is NULL on a day with a missing clock-out, and 0 on leave days with no punches.
- `mart_fct_employee_day` has rows only on shift, punch or leave days; head-office staff
  appear only on leave days.
- Colours: each site keeps one colour (head office blue, North green, South vermillion, support
  purple). Dashed lines mark company events. On most charts they take the site's colour and a
  number, with a key under the chart. On `r2_headcount_by_department.png` and `rates.png` they
  are grey and unnumbered (the first lists the events under the chart; the second marks them
  only as grey dashes).

## Hand check 1: profile charts per data area

Does each chart look like a real company of about 900 people, and does the story show where it
should? The story: growth in 2023; North's peak overtime falling after July 2024 while South's
spikes; South's resignations in January and February 2025; the AI team filling partly by
transfers; support shrinking in 2025; South's missing clock-outs in March and April 2025.

{charts}
- [rates.png](charts/rates.png) (all): each of the 10 rates by month against its G1 band. The
  orange line is the whole-history average the gate checks (ADR-002). Should be inside the
  band on every panel; the monthly line moves around it, seasons and the planted waves included.

## Hand check 2: 20 random rows per core table

Do names, dates, pay, shifts and punches look plausible, with NULL only where the spec allows?
Each file holds 20 rows picked by a seeded hash of the table name and primary key (every row
when a table has 20 or fewer), all columns in spec order, and the SQL.

{samples}

## Hand check 3: three employee histories

Read each end to end: do profile, assignments, pay, events, shifts, punches and leave agree with
each other and with the story? Each shows the SQL that chose the person and every table.

- [south_leaver.md](histories/south_leaver.md): a South resignation in January or February 2025
  in employee 4012's team, after a long overtime streak and no promotion for over two years.
- [ai_team_move.md](histories/ai_team_move.md): a support agent who moved into the AI team with
  a raise of about 12%.
- [north_planner.md](histories/north_planner.md): a North hourly worker before and after the AI
  shift planner. North's workers split into a heavy and a light overtime group before the
  planner (the average describes nobody); the planner evened them out. The file shows both
  groups and where this person sits.
"""
