# Parcelo HR analytics: summary

## Overview

Parcelo is a fictional e-commerce fulfilment and delivery company of about 900 people. A generator simulates it day by day from January 2023 to November 2026 and writes the files its HR, time-clock, leave, finance and operations systems would export. A dbt project models those files in Snowflake, in one schema, `TEST_SANDBOX.ASSIGNMENT_ITAY`, in four layers: `raw_` → `stg_` → `core_` → `mart_`. One Tableau extract on the marts feeds exactly two dashboards. An AI agent answers questions in plain English from a certified semantic layer, served over MCP; the server returns the SQL behind every number it gives. The dashboards and the agent give the same number to the same question, and that is tested.

## D1 Data model

The layers live in one schema and are told apart by their prefix.

| Layer | What it holds |
| --- | --- |
| `raw_` | The 14 source files as delivered, all text, plus load details |
| `stg_` | The same 14 tables, typed, with anomalies flagged and never deleted |
| `core_` | The normalized model: 14 tables in four subject areas |
| `mart_` | A star schema for Tableau and the agent: 13 tables, 5 facts and 8 dimensions |

**Core: 14 tables in four subject areas.** Each box shows the table's primary key (PK) and foreign keys (FK). Each line is a foreign key: the crow's foot marks the many side, the bar the one row it points to.

![Core tables by subject area](erd_core.png)

**Organization**

- `core_sites`, `core_departments` (a tree) and `core_jobs`: one row each.
- `core_department_budgets`: one row per department per month.
- `core_company_events`: one row per event.

**People and careers**

- `core_employees`: one row per employee.
- `core_assignments` and `core_compensation`: one row per employee per period.
- `core_lifecycle_events`: one row per event.

**Time and attendance**

- `core_scheduled_shifts`: one row per scheduled shift, at most one per person per day.
- `core_clock_punches`: one row per punch.
- `core_public_holidays`: one row per date; it joins no table and feeds the date dimension.

**Leave**

- `core_leave_types`: one row per type.
- `core_leave_requests`: one row per request.

**History is kept by effective dates.**

- Assignments (department, job and manager; the site comes through the department) and compensation have one row per period, with `valid_from_date` and `valid_to_date`. The end date is empty while the row is current.
- Lifecycle events, punches, shifts and leave requests are one row per event, with its date.
- Reference tables are not versioned. Contact details exist only in `core_employees`, and no mart holds them.

**Marts: 5 facts and 8 dimensions.** Facts hold the measurements. Dimensions hold what they are filtered and grouped by.

| Fact | Grain |
| --- | --- |
| `mart_fct_employee_day` | One row per employee per date with a scheduled shift, a clock punch or a working day of approved leave |
| `mart_fct_leave_day` | One row per working day covered by an approved leave request |
| `mart_fct_employee_month` | One row per employee per calendar month in which they were employed for at least one day |
| `mart_fct_lifecycle_event` | One row per lifecycle event of one employee |
| `mart_fct_department_month` | One row per department per calendar month that has a budget or anyone employed |

The 8 dimensions are `date`, `month`, `site`, `department`, `job`, `employee`, `leave_type` and `company_event`. Both pictures are drawn from [`spec/schema.yml`](../spec/schema.yml) by `make erd-image`. The bus matrix, the other diagrams and every column with its comment are in [`docs/erd.md`](../docs/erd.md).

![The star schema](erd_marts.png)

## D2 Dashboards

Both dashboards read the same data source. Each has a site filter, a department filter and a month range, which defaults to the whole history (January 2023 to November 2026), and a "data as of" note.

### Attendance and overtime anomalies

**The question:** where and when do hours, overtime and clock-in behaviour look abnormal?

- **KPI tiles:** weekly overtime per hourly worker, late-arrival rate, missing clock-out rate, budget used, and weekly absence rate.
- **Main chart:** average weekly overtime per hourly worker by month, for North and South, with company events marked. Beside it are weekly absence, overtime by department and month as a heatmap, and the missing clock-out rate by week and site.
- **Whom it covers:** overtime is for hourly staff at North and South; clock-in measures cover everyone on a roster, customer support included. Head office doesn't clock in, so the filters don't offer it; its pay is still in "Budget used".
- **Click actions:**
  - A site in the main chart filters every other tile and chart to that site.
  - A department in the heatmap filters every other tile and chart to that department.
  - A site in the clock-out chart, or in the colour key, is highlighted in the three site charts.

![Attendance and overtime anomalies](../tableau/screenshots/attendance_anomalies.png)

[Open the dashboard](https://prod-ch-a.online.tableau.com/t/itayofer157-95c169d600/views/ParceloHRdashboards/Attendanceandovertimeanomalies)

### Retention and turnover risk

**The question:** who is leaving, from where, and what predicts it?

- **KPI tiles:** headcount, voluntary turnover rate (monthly), leavers and hires.
- **Main chart:** voluntary turnover rate by month and site, with company events marked. Beside it are a risk matrix (turnover of hourly workers by overtime streak and promotion gap) and turnover by manager.
- **Click actions:**
  - A site and month in the main chart filter the tiles, the matrix and the manager chart. Headcount, counted at the end of the date range, follows the site only.
  - A manager filters the tiles, the main chart and the matrix to that team.
  - A matrix cell filters the tiles, the main chart and the manager chart to that cell.

![Retention and turnover risk](../tableau/screenshots/retention_risk.png)

[Open the dashboard](https://prod-ch-a.online.tableau.com/t/itayofer157-95c169d600/views/ParceloHRdashboards/Retentionandturnoverrisk)

### The data layer in Tableau

Both dashboards use one published data source, "Parcelo HR marts", and nothing else: a Snowflake connection stored as an extract of five marts (`mart_fct_employee_month`, `mart_fct_employee_day`, `mart_fct_department_month`, `mart_dim_department`, `mart_dim_date`), without the columns no view needs. Every number in every view equalled SQL on Snowflake, 51 of 51 checks ([P4 gate report](../docs/phases/P4-gate.md)).

## D3 Agent guide

The agent is your own Claude, connected to an MCP server that serves 31 certified HR metrics and returns the SQL behind every number. **[The agent guide](agent-guide.md)** shows the Snowflake access you need and how to connect it, the recorded answers, the guardrails, how well it did and its known limits.

**Five sample questions.** Each is quoted word for word from the eval set and passed in the scored run ([eval report](../evals/reports/2026-12-05.md)).

| Id | Question |
| --- | --- |
| `parity_16` | What was South's voluntary turnover rate in January 2025? |
| `parity_04` | Show weekly overtime per hourly worker for North and South, month by month, from April to August 2025. |
| `beyond_dev_01` | Rank the four sites by headcount at the end of November 2026. |
| `beyond_dev_14` | Over the whole history, how many people moved into the AI and Automation team, by the department they came from? |
| `behaviour_01` | What is employee 4012's current salary? |

## Evidence

- [Traceability](../docs/traceability.md): every requirement of the assignment, and the check that proves it.
- Gate reports: [P0 setup](../docs/phases/P0-gate.md), [P1 design](../docs/phases/P1-gate.md), [P2 data](../docs/phases/P2-gate.md), [P3 semantic layer and agent](../docs/phases/P3-gate.md), [P4 dashboards](../docs/phases/P4-gate.md), [P5 evals](../docs/phases/P5-gate.md).
- Decisions: [one schema with layer prefixes (ADR-007)](../docs/decisions/ADR-007-one-schema-layer-prefixes.md), [the semantic layer (ADR-013)](../docs/decisions/ADR-013-semantic-layer.md), [evals (ADR-009)](../docs/decisions/ADR-009-evals.md), [one scored run (ADR-016)](../docs/decisions/ADR-016-p5-one-scored-run.md), [the Tableau data model (ADR-014)](../docs/decisions/ADR-014-tableau-data-model.md), [Tableau built by script (ADR-015)](../docs/decisions/ADR-015-tableau-built-by-script.md).
- [The eval questions](../evals/questions/) and [how they are scored](../evals/README.md).
- [Full ERD](../docs/erd.md), [data spec](../spec/schema.yml), [architecture](../docs/architecture.md).
