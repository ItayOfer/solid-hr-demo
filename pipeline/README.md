# The pipeline: `raw_` → `stg_` → `core_` → `mart_`

A dbt project that models Parcelo's source files in Snowflake, in one schema, `TEST_SANDBOX.ASSIGNMENT_ITAY`. The layers are told apart by their prefix ([ADR-007](../docs/decisions/ADR-007-one-schema-layer-prefixes.md)).

## The ETL, table by table

Every table, what each step adds to it, and what it is built from. Click the picture to open it full size and zoom.

[![The ETL: 14 source files through raw_, stg_ and core_ to the marts, with each step's logic](../docs/pipeline.png)](../docs/pipeline.png)

## Run it

The 14 source files start on your own machine: `make data` generates them into `data/out`, `make load` uploads them to a temporary Snowflake stage and copies them into `raw_`, and `make dbt-build` builds every model and runs every test.

```bash
make data
make load
make dbt-build
```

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
