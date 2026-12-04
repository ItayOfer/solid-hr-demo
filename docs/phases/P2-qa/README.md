# P2 G5 evidence

Written by `make qa-p2` (`scripts/qa/p2_qa.py`) from the tables in `TEST_SANDBOX.ASSIGNMENT_ITAY`.
Every measured number in this README is read from the warehouse by that run; rerun it and the Markdown
comes out identical. Parcelo is fictional. All names, emails, phone numbers and addresses are the
generator's invented ones (emails end in `.example`, phone numbers use the 555 range).

Reading notes:

- Chronic overtime: some hourly workers, mostly at South, work overtime every week for a long
  time. The longest streak is 130 weeks (the largest current one is
  130). It is planted (the story's cost beat), not an error.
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

- [r1_headcount_hires_exits.png](charts/r1_headcount_hires_exits.png) (R1): Headcount by site, with hires and exits per month. Should show 830 people in January 2023 growing to 899 in November 2026, North and South creeping up, and support shrinking from January 2025. Exits spike in January 2025 (55).
- [r1_voluntary_turnover.png](charts/r1_voluntary_turnover.png) (R1): Voluntary turnover by site, and for employee 4012's direct reports. In January 2025 it should show South at 8.6% against North at 3.4%, support at 2.7% and head office at 1.4%, and 4012's team at 17.9%.
- [r2_headcount_by_department.png](charts/r2_headcount_by_department.png) (R2): Headcount of each department. Should show the AI and Automation team appearing in May 2024 (3 people) and growing to 24 by November 2026, and customer support holding at 115 in December 2024, then falling to 63.
- [r2_span_of_control.png](charts/r2_span_of_control.png) (R2): Average people per manager at month end. In November 2026: North 28.6, South 27.9, support 9.0, head office 7.5, company 18.3. The fulfilment sites run wide.
- [r3_overtime_by_site.png](charts/r3_overtime_by_site.png) (R3): Average weekly overtime per hourly worker at North and South. Should show equal peaks over November and December 2023 (North 7.5, South 7.5). North's everyday level falls after its planner (1 July 2024) from 4.0 (January to June 2024) to 3.4 (July to October) and 3.0 (January to May 2025); its 2024 peak is 4.5. South, still planning by hand, goes from 3.6 (January to June 2024) to 4.7 (July to October), with a 2024 peak of 9.4; after its planner (2 June 2025) it falls from 4.2 (January to May 2025) to 3.6 (June to October).
- [r3_south_missing_clock_outs.png](charts/r3_south_missing_clock_outs.png) (R3): Missing clock-outs by week. Should show South at 7.6% in the week of its clock replacement (10 March 2025), falling through April, and 0.7% from 21 April; North stays flat.
- [r4_sick_leave_and_absence.png](charts/r4_sick_leave_and_absence.png) (R4): Sick days per employee, and weekly absence and illness rates, by month. Should show winter highs and summer lows, with the long-run averages inside the orange (absence) and blue (illness) bands.
- [r5_promotions_and_transfers.png](charts/r5_promotions_and_transfers.png) (R5): Promotions and transfers per month. Should show 5.8 promotions a month on average (January 2023 to November 2026), and transfers into the AI team from May 2024, mostly from support.
- [r5_raises_by_event_type.png](charts/r5_raises_by_event_type.png) (R5): Pay change by event type, for events from 1 January 2023 to 30 November 2026 (the salary-budget rate's period). Should show salary adjustments averaging 3.8% (3,176 events), promotions 11.2% (272), transfers into the AI team 12.1% (16), and other transfers 0.0% (77).
- [rates.png](charts/rates.png) (all): each of the 10 rates by month against its G1 band. The
  orange line is the whole-history average the gate checks (ADR-002). Should be inside the
  band on every panel; the monthly line moves around it, seasons and the planted waves included.

## Hand check 2: 20 random rows per core table

Do names, dates, pay, shifts and punches look plausible, with NULL only where the spec allows?
Each file holds 20 rows picked by a seeded hash of the table name and primary key (every row
when a table has 20 or fewer), all columns in spec order, and the SQL.

- [core_assignments](samples/core_assignments.md)
- [core_clock_punches](samples/core_clock_punches.md)
- [core_company_events](samples/core_company_events.md)
- [core_compensation](samples/core_compensation.md)
- [core_department_budgets](samples/core_department_budgets.md)
- [core_departments](samples/core_departments.md)
- [core_employees](samples/core_employees.md)
- [core_jobs](samples/core_jobs.md)
- [core_leave_requests](samples/core_leave_requests.md)
- [core_leave_types](samples/core_leave_types.md)
- [core_lifecycle_events](samples/core_lifecycle_events.md)
- [core_public_holidays](samples/core_public_holidays.md)
- [core_scheduled_shifts](samples/core_scheduled_shifts.md)
- [core_sites](samples/core_sites.md)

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
