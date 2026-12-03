# P2 G5 evidence

Written by `make qa-p2` (`scripts/qa/p2_qa.py`) from the tables in `TEST_SANDBOX.ASSIGNMENT_ITAY`.
Nothing here is typed by hand: rerun the command and the Markdown comes out identical.
Parcelo is fictional. All names, emails, phone numbers and addresses are the generator's
invented ones (emails end in `.example`, phone numbers use the 555 range).

Reading notes:

- A month's opening headcount need not equal the previous month's closing headcount: exits on
  a month's last day, and hires on the 1st, fall between them by the spec's definitions.
- Some South hourly workers have chronic overtime: the longest streak is 131 weeks. That is part
  of the data, not an error.
- `worked_hours` is NULL on a day with a missing clock-out, and 0 on leave days with no punches.
- `mart_fct_employee_day` has rows only on shift, punch or leave days; head-office staff
  appear only on leave days.
- Charts: each site keeps one colour (head office blue, North green, South vermillion, support
  purple). Dashed lines are company events, numbered under each chart.

## Hand check 1: profile charts per data area

Does each chart look like a real company of about 900 people, and does the story show where it
should? The story: growth in 2023; North's peak overtime falling after July 2024 while South's
spikes; South's resignations in January and February 2025; the AI team filling partly by
transfers; support shrinking in 2025; South's missing clock-outs in March and April 2025.

- [r1_headcount_hires_exits.png](charts/r1_headcount_hires_exits.png) (R1): Headcount by site, with hires and exits per month. Should show about 830 people in January 2023 growing to about 900, a flat-to-growing South and North, and support shrinking from 2025. Exits spike in January and February 2025.
- [r1_voluntary_turnover.png](charts/r1_voluntary_turnover.png) (R1): Voluntary turnover by site, and for employee 4012's direct reports. Should show South at about 8% in January 2025 against about 2.5% elsewhere, and 4012's team far higher.
- [r2_headcount_by_department.png](charts/r2_headcount_by_department.png) (R2): Headcount of each department. Should show the AI and Automation team appearing in May 2024 and growing to about 25, and customer support falling from about 110 to about 60.
- [r2_span_of_control.png](charts/r2_span_of_control.png) (R2): Average people per manager, by site. Fulfilment sites run wide (about 25 to 28), support and head office narrower.
- [r3_overtime_by_site.png](charts/r3_overtime_by_site.png) (R3): Average weekly overtime per hourly worker at North and South. Should show equal peaks of about 8 in November and December 2023; in 2024 North's peak falls to about 4.5 after the planner (1 July) while South's rises to about 9.5; South settles after its planner (2 June 2025).
- [r3_south_missing_clock_outs.png](charts/r3_south_missing_clock_outs.png) (R3): Missing clock-outs by week. Should show South jumping at its clock replacement (10 March 2025) and returning to about 1% by the end of April; North stays flat.
- [r4_sick_leave_and_absence.png](charts/r4_sick_leave_and_absence.png) (R4): Sick days per employee, and weekly absence and illness rates, by month. Should show winter highs and summer lows, with the long-run averages inside the grey bands.
- [r5_promotions_and_transfers.png](charts/r5_promotions_and_transfers.png) (R5): Promotions and transfers per month. Should show about 6 promotions a month, and transfers into the AI team from May 2024, mostly from support.
- [r5_raises_by_event_type.png](charts/r5_raises_by_event_type.png) (R5): Pay change by event type. Should show yearly salary adjustments near 3.8%, promotions near 11%, and transfers into the AI team near 12%.
- [rates.png](charts/rates.png) (all): each of the 10 rates by month against its G1 band. The
  orange line is the whole-history average the gate checks (ADR-002). Should be inside the band
  on every panel; the monthly line moves around it, seasons and the planted waves included.

## Hand check 2: 20 random rows per core table

Do names, dates, pay, shifts and punches look plausible, with NULL only where the spec allows?
Each file holds 20 rows picked by a seeded hash of the primary key (every row when a table has
fewer), all columns in spec order, and the SQL.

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

- [south_leaver.md](histories/south_leaver.md): a South resignation in February 2025 in employee
  4012's team, after a long overtime streak and no promotion for over two years.
- [ai_team_move.md](histories/ai_team_move.md): a support agent who moved into the AI team with
  a raise of about 12%.
- [north_planner.md](histories/north_planner.md): a North hourly worker before and after the AI
  shift planner.
