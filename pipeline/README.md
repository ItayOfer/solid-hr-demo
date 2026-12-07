# The pipeline: `raw_` → `stg_` → `core_` → `mart_`

A dbt project that models Parcelo's source files in Snowflake, in one schema, `TEST_SANDBOX.ASSIGNMENT_ITAY`. The layers are told apart by their prefix ([ADR-007](../docs/decisions/ADR-007-one-schema-layer-prefixes.md)).

## The pipeline, layer by layer

Click the picture to zoom.

[![Every table in every layer: its column count and what the step into it does](../docs/pipeline.png)](../docs/pipeline.png)

| Layer | What happens |
| --- | --- |
| Sources | `make data` generates 14 CSV files on your machine, into `data/out` |
| `raw_` | `make load` uploads them to a temporary stage and runs `COPY INTO`: every column as text, plus source file, row number and load time |
| `stg_` | Views: every source column typed, empty text as null |
| `core_` | Tables: the normalized model |
| `mart_` | Tables: a star schema. Five of them make the Tableau extract |

`make dbt-build` builds `stg_`, `core_` and `mart_` and runs every test.

```bash
make data
make load
make dbt-build
```

## What the models add

Every model not listed passes its columns through.

| Model | What it adds or changes |
| --- | --- |
| `stg_time_clock_punches` | Flags double punches (same type within 120 s), missing clock-outs (no `out` before the next `in`, or within 16 h) and late arrivals (first `in` over 5 minutes after the shift starts) |
| `core_assignments` | Effective and end dates renamed to `valid_from_date`, `valid_to_date` |
| `core_compensation` | `annualized_pay_usd` (the salary, or the hourly rate × 2080); dates renamed the same way |
| `core_lifecycle_events` | From and to department, job and pay, as they were before and after each event |
| `core_clock_punches` | `shift_id` (joined on person and day) and `work_date` |
| `core_scheduled_shifts` | `scheduled_hours`: end − start − break |
| `mart_dim_department` | `parent_department_name` |
| `mart_dim_employee` | Active, voluntary-exit and people-manager flags; latest site, department, job and manager; names, birth date, gender and contacts left out |
| `mart_dim_date` | A calendar from 2010 to 30 November 2026: week, month, weekday, weekend, public holiday |
| `mart_dim_month` | Grouped by month: end date, quarter, name, working days |
| `mart_fct_lifecycle_event` | One row per event: site, department, manager, job levels, pay change, tenure |
| `mart_fct_leave_day` | Approved leave, one row per working day from 2023: site, department, pay basis |
| `mart_fct_employee_day` | One row per person per day with a shift, punch or leave: worked hours (time between in and out, less the break), overtime (worked − scheduled, at least 0), attendance flags |
| `mart_fct_employee_month` | Grouped by person and month: hours, leave days, headcount flags, tenure, months since promotion, overtime streak, pay cost (base pay − unpaid leave + hourly overtime at 1.5×) |
| `mart_fct_department_month` | Grouped by department and month: headcount, hires, leavers, overtime, pay cost, budget and variance |

## Where each source file goes

<details>
<summary>The same lineage as a table</summary>

Read from the models' `source()` and `ref()` calls. Mart names are shown without their `mart_` prefix. A mart in the last column doesn't read the file's `core_` table itself: it gets the data through other marts.

| Source file | `raw_` | `stg_` | `core_` | Marts that read it | Marts that get it through another mart |
| --- | --- | --- | --- | --- | --- |
| `hr_sites.csv` | `raw_hr_sites` | `stg_hr_sites` | `core_sites` | `dim_site` | - |
| `hr_departments.csv` | `raw_hr_departments` | `stg_hr_departments` | `core_departments` | `dim_department`, `dim_employee`, `fct_department_month`, `fct_employee_day`, `fct_employee_month`, `fct_leave_day`, `fct_lifecycle_event` | - |
| `hr_jobs.csv` | `raw_hr_jobs` | `stg_hr_jobs` | `core_jobs` | `dim_job`, `fct_employee_day`, `fct_employee_month`, `fct_leave_day`, `fct_lifecycle_event` | `fct_department_month` |
| `hr_employees.csv` | `raw_hr_employees` | `stg_hr_employees` | `core_employees` | `dim_employee`, `fct_employee_month`, `fct_lifecycle_event` | `fct_department_month` |
| `hr_assignments.csv` | `raw_hr_assignments` | `stg_hr_assignments` | `core_assignments`, `core_lifecycle_events` | `dim_employee`, `fct_employee_day`, `fct_employee_month`, `fct_leave_day`, `fct_lifecycle_event` | `fct_department_month` |
| `hr_compensation.csv` | `raw_hr_compensation` | `stg_hr_compensation` | `core_compensation`, `core_lifecycle_events` | `fct_employee_month`, `fct_lifecycle_event` | `fct_department_month` |
| `hr_lifecycle_events.csv` | `raw_hr_lifecycle_events` | `stg_hr_lifecycle_events` | `core_lifecycle_events` | `fct_employee_month`, `fct_lifecycle_event` | `fct_department_month` |
| `hr_public_holidays.csv` | `raw_hr_public_holidays` | `stg_hr_public_holidays` | `core_public_holidays` | `dim_date` | `dim_month`, `fct_department_month`, `fct_employee_day`, `fct_employee_month`, `fct_leave_day` |
| `time_clock_punches.csv` | `raw_time_clock_punches` | `stg_time_clock_punches` | `core_clock_punches` | `fct_employee_day` | `fct_department_month`, `fct_employee_month` |
| `leave_types.csv` | `raw_leave_types` | `stg_leave_types` | `core_leave_types` | `dim_leave_type` | - |
| `leave_requests.csv` | `raw_leave_requests` | `stg_leave_requests` | `core_leave_requests` | `fct_leave_day` | `fct_department_month`, `fct_employee_day`, `fct_employee_month` |
| `finance_department_budgets.csv` | `raw_finance_department_budgets` | `stg_finance_department_budgets` | `core_department_budgets` | `fct_department_month` | - |
| `operations_shifts.csv` | `raw_operations_shifts` | `stg_operations_shifts` | `core_clock_punches`, `core_scheduled_shifts` | `fct_employee_day` | `fct_department_month`, `fct_employee_month` |
| `operations_company_events.csv` | `raw_operations_company_events` | `stg_operations_company_events` | `core_company_events` | `dim_company_event` | - |

Two `core_` tables are built from more than one file: `core_clock_punches` (punches and shifts) and `core_lifecycle_events` (assignments, pay and events). The `core_` and `mart_` columns are in [`docs/erd.md`](../docs/erd.md), generated from [`spec/schema.yml`](../spec/schema.yml).

</details>
