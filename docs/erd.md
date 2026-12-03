# ERD

<!-- Written by `make erd` from spec/schema.yml. Do not edit by hand. -->

The data model of `TEST_SANDBOX.ASSIGNMENT_ITAY`: 14 source files, each landing as one `raw_` and one `stg_` table, 14 core tables and 13 marts. The diagrams show each table's keys (PK primary key, FK foreign key) and how tables join; every column is listed under each diagram. Source: [`spec/schema.yml`](../spec/schema.yml).

## Core: the normalized model

Built from the `stg_` tables. Contact details live here only.

```mermaid
erDiagram
    core_sites {
        VARCHAR site_id PK
    }
    core_departments {
        VARCHAR department_id PK
        VARCHAR site_id FK
        VARCHAR parent_department_id FK
    }
    core_jobs {
        VARCHAR job_id PK
    }
    core_employees {
        INTEGER employee_id PK
    }
    core_assignments {
        INTEGER assignment_id PK
        INTEGER employee_id FK
        VARCHAR department_id FK
        VARCHAR job_id FK
        INTEGER manager_employee_id FK
    }
    core_compensation {
        INTEGER compensation_id PK
        INTEGER employee_id FK
    }
    core_lifecycle_events {
        INTEGER lifecycle_event_id PK
        INTEGER employee_id FK
        VARCHAR from_department_id FK
        VARCHAR to_department_id FK
        VARCHAR from_job_id FK
        VARCHAR to_job_id FK
    }
    core_scheduled_shifts {
        INTEGER shift_id PK
        INTEGER employee_id FK
        VARCHAR site_id FK
    }
    core_clock_punches {
        INTEGER punch_id PK
        INTEGER employee_id FK
        VARCHAR site_id FK
        INTEGER shift_id FK
    }
    core_leave_types {
        VARCHAR leave_type_id PK
    }
    core_leave_requests {
        INTEGER leave_request_id PK
        INTEGER employee_id FK
        VARCHAR leave_type_id FK
    }
    core_public_holidays {
        DATE holiday_date PK
    }
    core_department_budgets {
        VARCHAR department_id PK, FK
        DATE month_start_date PK
    }
    core_company_events {
        VARCHAR company_event_id PK
        VARCHAR site_id FK
    }
    core_departments }o--|| core_sites : "site_id"
    core_departments }o--o| core_departments : "parent_department_id"
    core_assignments }o--|| core_employees : "employee_id"
    core_assignments }o--|| core_departments : "department_id"
    core_assignments }o--|| core_jobs : "job_id"
    core_assignments }o--o| core_employees : "manager_employee_id"
    core_compensation }o--|| core_employees : "employee_id"
    core_lifecycle_events }o--|| core_employees : "employee_id"
    core_lifecycle_events }o--o| core_departments : "from_department_id"
    core_lifecycle_events }o--o| core_departments : "to_department_id"
    core_lifecycle_events }o--o| core_jobs : "from_job_id"
    core_lifecycle_events }o--o| core_jobs : "to_job_id"
    core_scheduled_shifts }o--|| core_employees : "employee_id"
    core_scheduled_shifts }o--|| core_sites : "site_id"
    core_clock_punches }o--|| core_employees : "employee_id"
    core_clock_punches }o--|| core_sites : "site_id"
    core_clock_punches }o--o| core_scheduled_shifts : "shift_id"
    core_leave_requests }o--|| core_employees : "employee_id"
    core_leave_requests }o--|| core_leave_types : "leave_type_id"
    core_department_budgets }o--|| core_departments : "department_id"
    core_company_events }o--o| core_sites : "site_id"
```

| Table | Grain | History | Built from |
| --- | --- | --- | --- |
| `core_sites` | one row per site | none: not versioned | `stg_hr_sites` |
| `core_departments` | one row per department | none: not versioned | `stg_hr_departments` |
| `core_jobs` | one row per job | none: not versioned | `stg_hr_jobs` |
| `core_employees` | one row per employee | none: not versioned | `stg_hr_employees` |
| `core_assignments` | one row per employee per assignment period | effective-dated: valid_from_date to valid_to_date, null while current | `stg_hr_assignments` |
| `core_compensation` | one row per employee per pay period | effective-dated: valid_from_date to valid_to_date, null while current | `stg_hr_compensation` |
| `core_lifecycle_events` | one row per lifecycle event of one employee | one row per event, with its date | `stg_hr_lifecycle_events`, `stg_hr_assignments`, `stg_hr_compensation` |
| `core_scheduled_shifts` | one row per scheduled shift for one employee; at most one shift per person per day, so employee_id and shift_date are unique | one row per event, with its date | `stg_operations_shifts` |
| `core_clock_punches` | one row per punch on a time clock | one row per event, with its date | `stg_time_clock_punches`, `stg_operations_shifts` |
| `core_leave_types` | one row per leave type | none: not versioned | `stg_leave_types` |
| `core_leave_requests` | one row per leave request | one row per event, with its date | `stg_leave_requests` |
| `core_public_holidays` | one row per public holiday date | none: not versioned | `stg_hr_public_holidays` |
| `core_department_budgets` | one row per department per month | none: not versioned | `stg_finance_department_budgets` |
| `core_company_events` | one row per company event | one row per event, with its date | `stg_operations_company_events` |

<details>
<summary><code>core_sites</code>: Parcelo's four work sites: head office, the North and South fulfilment centres, and the customer support centre.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `site_id` | VARCHAR | PK | no |  | Short text id of the site: head_office, north, south or support. |
| `site_name` | VARCHAR |  | no |  | Display name of the site. |
| `site_kind` | VARCHAR |  | no |  | What the site does: head_office, fulfilment_centre or support_centre. |
| `city` | VARCHAR |  | yes |  | Fictional city the site is in. |

</details>

<details>
<summary><code>core_departments</code>: Departments, each at one site, arranged as a tree through parent_department_id.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `department_id` | VARCHAR | PK | no |  | Short text id of the department, such as ai_automation. |
| `department_name` | VARCHAR |  | no |  | Display name of the department. |
| `site_id` | VARCHAR | FK `core_sites.site_id` | no |  | Site the department works at. |
| `parent_department_id` | VARCHAR | FK `core_departments.department_id` | yes |  | Department this one reports into; null for a top-level department. |

</details>

<details>
<summary><code>core_jobs</code>: The job catalogue: title, family, level and pay basis of every job. A promotion is a move to a job with a higher level in the same family and department.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `job_id` | VARCHAR | PK | no |  | Short text id of the job, such as fulfilment_associate_1. |
| `job_title` | VARCHAR |  | no |  | Job title. |
| `job_family` | VARCHAR |  | no |  | Group of related jobs, such as fulfilment, support, technology or ai_automation. |
| `job_level` | INTEGER |  | no |  | Seniority level within the family, 1 the most junior. A promotion is a move to a higher level in the same job family and department; a move to another department is a transfer. |
| `pay_basis` | VARCHAR |  | no |  | hourly (shift workers who clock in and out and earn overtime) or salaried. |

</details>

<details>
<summary><code>core_employees</code>: One profile per employee: personal and contact details, hire date and, for leavers, exit date, type and reason. The only table with contact details; they never reach a mart.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `employee_id` | INTEGER | PK | no |  | Employee number, unique and never reused. |
| `first_name` | VARCHAR |  | no | personal | Given name. |
| `last_name` | VARCHAR |  | no | personal | Family name. |
| `birth_date` | DATE |  | no | personal | Date of birth. |
| `gender` | VARCHAR |  | yes | personal | Gender as self-reported: female, male or undisclosed. |
| `email` | VARCHAR |  | no | contact | Work email address. |
| `phone_number` | VARCHAR |  | yes | contact | Personal phone number. |
| `home_address` | VARCHAR |  | yes | contact | Home postal address on one line. |
| `hire_date` | DATE |  | no |  | First day of employment. |
| `exit_date` | DATE |  | yes |  | Last day of employment; null while the person still works here. Never before hire_date. |
| `exit_type` | VARCHAR |  | yes |  | voluntary (resigned) or involuntary (let go); null while employed. |
| `exit_reason` | VARCHAR |  | yes |  | Main reason recorded at exit, such as better_pay, workload, career_growth, relocation, performance or redundancy; null while employed. |

</details>

<details>
<summary><code>core_assignments</code>: Where each person sat in the organization over time: department (and so site), job and direct manager, one row per unchanged period, from the hire date (before 2023 too).</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `assignment_id` | INTEGER | PK | no |  | Id of the assignment period. |
| `employee_id` | INTEGER | FK `core_employees.employee_id` | no |  | Who held the assignment. |
| `department_id` | VARCHAR | FK `core_departments.department_id` | no |  | Department during the period; its site is the person's site. |
| `job_id` | VARCHAR | FK `core_jobs.job_id` | no |  | Job held during the period. |
| `manager_employee_id` | INTEGER | FK `core_employees.employee_id` | yes |  | Direct manager during the period, an employee at the time; null only for the chief executive. |
| `valid_from_date` | DATE |  | no |  | First day of the period. |
| `valid_to_date` | DATE |  | yes |  | Last day of the period, inclusive; null while it is current. |

</details>

<details>
<summary><code>core_compensation</code>: Base pay over time, one row per period of unchanged pay rate, with the rate turned into a yearly figure so hourly and salaried pay compare. Goes back to the hire date (before 2023 too).</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `compensation_id` | INTEGER | PK | no |  | Id of the pay period. |
| `employee_id` | INTEGER | FK `core_employees.employee_id` | no |  | Whose pay this is. |
| `hourly_rate_usd` | NUMBER(8,2) |  | yes | pay | Base hourly rate in US dollars, for hourly jobs; null for salaried jobs. |
| `annual_salary_usd` | NUMBER(12,2) |  | yes | pay | Base annual salary in US dollars, for salaried jobs; null for hourly jobs. |
| `annualized_pay_usd` | NUMBER(12,2) |  | no | pay | Base pay for a full year in US dollars: the annual salary, or the hourly rate times 2,080 hours (40 a week). |
| `change_reason` | VARCHAR |  | no |  | Why the rate was set: hire, promotion, transfer, merit_increase or market_adjustment. |
| `valid_from_date` | DATE |  | no |  | First day the rate applies. |
| `valid_to_date` | DATE |  | yes |  | Last day the rate applies, inclusive; null while it is current. |

</details>

<details>
<summary><code>core_lifecycle_events</code>: Every hire, promotion, salary adjustment, department transfer and exit, with what changed: department and job before and after, and base pay before and after. Goes back to each person's hire date (before 2023 too). Before 1 January 2023 the data holds only the career history of people employed on that day; nobody who left earlier is included, so counts before 2023 are incomplete.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `lifecycle_event_id` | INTEGER | PK | no |  | Id of the event. |
| `employee_id` | INTEGER | FK `core_employees.employee_id` | no |  | Who the event happened to. |
| `event_date` | DATE |  | no |  | Date the change took effect. |
| `event_type` | VARCHAR |  | no |  | hire, promotion, salary_adjustment, transfer or exit. A move to another department is always a transfer, whatever happens to job, level and pay, and any pay change is on that row. A promotion is a move to a higher job_level in the same department and job family. A salary_adjustment is a pay change with no job or department change. One row per event, never two for one move. A promotion always raises job level and pay. |
| `event_reason` | VARCHAR |  | yes |  | Reason recorded with the event; for an exit, the exit reason. |
| `from_department_id` | VARCHAR | FK `core_departments.department_id` | yes |  | Department just before the event; null for a hire. |
| `to_department_id` | VARCHAR | FK `core_departments.department_id` | yes |  | Department just after the event; null for an exit. |
| `from_job_id` | VARCHAR | FK `core_jobs.job_id` | yes |  | Job just before the event; null for a hire. |
| `to_job_id` | VARCHAR | FK `core_jobs.job_id` | yes |  | Job just after the event; null for an exit. |
| `old_annualized_pay_usd` | NUMBER(12,2) |  | yes | pay | Yearly base pay just before the event, in US dollars; null for a hire. |
| `new_annualized_pay_usd` | NUMBER(12,2) |  | yes | pay | Yearly base pay just after the event, in US dollars; null for an exit. |

</details>

<details>
<summary><code>core_scheduled_shifts</code>: The shift roster: who was scheduled to work, where, from when to when, and whether a manager or the AI shift planner made the roster.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `shift_id` | INTEGER | PK | no |  | Id of the scheduled shift. |
| `employee_id` | INTEGER | FK `core_employees.employee_id` | no |  | Who is scheduled. |
| `site_id` | VARCHAR | FK `core_sites.site_id` | no |  | Site where the shift is worked. |
| `shift_date` | DATE |  | no |  | Date of the shift. |
| `shift_start_time` | TIME |  | no |  | Scheduled start, site local time. |
| `shift_end_time` | TIME |  | no |  | Scheduled end, site local time, on the same day. |
| `break_minutes` | INTEGER |  | no |  | Unpaid break within the shift, in minutes. |
| `scheduled_hours` | NUMBER(5,2) |  | no |  | Paid hours scheduled: end minus start minus the break. |
| `planning_method` | VARCHAR |  | no |  | manual (a shift manager made the roster) or ai_planner (the AI shift planner did). |

</details>

<details>
<summary><code>core_clock_punches</code>: Every clock-in and clock-out on the time clocks, linked to the scheduled shift it belongs to, with the anomaly flags from staging. Nothing is deleted: anomalies stay, flagged.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `punch_id` | INTEGER | PK | no |  | Id of the punch. |
| `employee_id` | INTEGER | FK `core_employees.employee_id` | no |  | Whose badge was swiped. |
| `site_id` | VARCHAR | FK `core_sites.site_id` | no |  | Site of the clock. |
| `shift_id` | INTEGER | FK `core_scheduled_shifts.shift_id` | yes |  | Scheduled shift the punch belongs to: the person's shift on the same date; null when they had none. |
| `device_id` | VARCHAR |  | no |  | Id of the clock device; South's devices change in March 2025. |
| `punch_type` | VARCHAR |  | no |  | in (start of work) or out (end of work). |
| `punch_local_at` | TIMESTAMP_NTZ |  | no |  | Date and time of the punch, site local time. |
| `work_date` | DATE |  | no |  | Local date of the punch, the day it counts towards. |
| `is_double_punch` | BOOLEAN |  | no |  | True when this punch repeats the previous one (same person and type within 2 minutes); it is ignored when hours are counted. |
| `is_missing_clock_out` | BOOLEAN |  | no |  | True on a clock-in that has no matching clock-out, so the hours of that shift are unknown. A repeated clock-in (a double punch) never counts as one. |
| `is_late_arrival` | BOOLEAN |  | no |  | True on the day's first clock-in when it is more than 5 minutes after the scheduled start. |

</details>

<details>
<summary><code>core_leave_types</code>: The three kinds of leave: vacation, sick leave and unpaid leave.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `leave_type_id` | VARCHAR | PK | no |  | Short text id: vacation, sick or unpaid. |
| `leave_type_name` | VARCHAR |  | no |  | Display name of the leave type. |
| `is_paid` | BOOLEAN |  | no |  | True when the employee is paid during this leave. |

</details>

<details>
<summary><code>core_leave_requests</code>: Leave requests, whole days only, with their status. Approved requests of one person never overlap.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `leave_request_id` | INTEGER | PK | no |  | Id of the request. |
| `employee_id` | INTEGER | FK `core_employees.employee_id` | no |  | Who asked for the leave. |
| `leave_type_id` | VARCHAR | FK `core_leave_types.leave_type_id` | no |  | Kind of leave. |
| `start_date` | DATE |  | no |  | First day of leave. |
| `end_date` | DATE |  | no |  | Last day of leave, inclusive. |
| `leave_days` | INTEGER |  | no |  | Working days covered, not counting weekends and public holidays. |
| `request_status` | VARCHAR |  | no |  | approved, rejected or cancelled; only approved leave was taken. |
| `requested_date` | DATE |  | no |  | Date the request was made. |

</details>

<details>
<summary><code>core_public_holidays</code>: Public holidays observed at every site, for every year from 2010 to 2026, so the calendars are right in every year. Nobody is scheduled on them and they don't count as leave days.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `holiday_date` | DATE | PK | no |  | Date of the holiday. |
| `holiday_name` | VARCHAR |  | no |  | Name of the holiday. |

</details>

<details>
<summary><code>core_department_budgets</code>: Monthly people budget per department from finance: planned pay cost and planned headcount.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `department_id` | VARCHAR | PK, FK `core_departments.department_id` | no |  | Department the budget is for. |
| `month_start_date` | DATE | PK | no |  | First day of the budget month. |
| `budget_usd` | NUMBER(12,2) |  | no |  | Planned pay cost for the month in US dollars. |
| `budgeted_headcount` | INTEGER |  | no |  | Number of people the department planned to employ that month. |

</details>

<details>
<summary><code>core_company_events</code>: Dated company changes that explain movements in the data: the AI shift planner and support copilot rollouts, the new AI and Automation team, South's time-clock replacement.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `company_event_id` | VARCHAR | PK | no |  | Short text id of the event. |
| `event_date` | DATE |  | no |  | Date the change took effect. |
| `site_id` | VARCHAR | FK `core_sites.site_id` | yes |  | Site affected; null when the whole company is. |
| `event_kind` | VARCHAR |  | no |  | Kind of change, such as ai_shift_planner, support_copilot, team_formed, hiring_freeze or time_clock_replacement. |
| `event_title` | VARCHAR |  | no |  | One-line title, as shown on a dashboard marker. |
| `event_description` | VARCHAR |  | no |  | A few sentences on what changed and why. |

</details>

## Marts: the star schema for Tableau and the agent

Facts (`mart_fct_`) and dimensions (`mart_dim_`), built from core and other marts. History is one row per period (an employee-day, an employee-month, a department-month) or one row per event. No contact details.

```mermaid
erDiagram
    mart_dim_date {
        DATE calendar_date PK
        DATE month_start_date FK
    }
    mart_dim_month {
        DATE month_start_date PK
    }
    mart_dim_site {
        VARCHAR site_id PK
    }
    mart_dim_department {
        VARCHAR department_id PK
        VARCHAR site_id FK
        VARCHAR parent_department_id FK
    }
    mart_dim_job {
        VARCHAR job_id PK
    }
    mart_dim_employee {
        INTEGER employee_id PK
        VARCHAR latest_site_id FK
        VARCHAR latest_department_id FK
        VARCHAR latest_job_id FK
        INTEGER latest_manager_employee_id FK
    }
    mart_dim_leave_type {
        VARCHAR leave_type_id PK
    }
    mart_dim_company_event {
        VARCHAR company_event_id PK
        DATE event_date FK
        VARCHAR site_id FK
    }
    mart_fct_employee_day {
        INTEGER employee_id PK, FK
        DATE work_date PK, FK
        VARCHAR site_id FK
        VARCHAR department_id FK
        VARCHAR job_id FK
        INTEGER manager_employee_id FK
        VARCHAR leave_type_id FK
    }
    mart_fct_leave_day {
        INTEGER leave_request_id PK
        DATE leave_date PK, FK
        INTEGER employee_id FK
        VARCHAR leave_type_id FK
        VARCHAR site_id FK
        VARCHAR department_id FK
    }
    mart_fct_employee_month {
        INTEGER employee_id PK, FK
        DATE month_start_date PK, FK
        VARCHAR site_id FK
        VARCHAR department_id FK
        VARCHAR job_id FK
        INTEGER manager_employee_id FK
    }
    mart_fct_lifecycle_event {
        INTEGER lifecycle_event_id PK
        INTEGER employee_id FK
        DATE event_date FK
        DATE event_month_start_date FK
        VARCHAR site_id FK
        VARCHAR department_id FK
        INTEGER manager_employee_id FK
        VARCHAR from_site_id FK
        VARCHAR to_site_id FK
        VARCHAR from_department_id FK
        VARCHAR to_department_id FK
        VARCHAR from_job_id FK
        VARCHAR to_job_id FK
    }
    mart_fct_department_month {
        VARCHAR department_id PK, FK
        DATE month_start_date PK, FK
        VARCHAR site_id FK
    }
    mart_dim_date }o--|| mart_dim_month : "month_start_date"
    mart_dim_department }o--|| mart_dim_site : "site_id"
    mart_dim_department }o--o| mart_dim_department : "parent_department_id"
    mart_dim_employee }o--|| mart_dim_site : "latest_site_id"
    mart_dim_employee }o--|| mart_dim_department : "latest_department_id"
    mart_dim_employee }o--|| mart_dim_job : "latest_job_id"
    mart_dim_employee }o--o| mart_dim_employee : "latest_manager_employee_id"
    mart_dim_company_event }o--|| mart_dim_date : "event_date"
    mart_dim_company_event }o--o| mart_dim_site : "site_id"
    mart_fct_employee_day }o--|| mart_dim_employee : "employee_id"
    mart_fct_employee_day }o--|| mart_dim_date : "work_date"
    mart_fct_employee_day }o--|| mart_dim_site : "site_id"
    mart_fct_employee_day }o--|| mart_dim_department : "department_id"
    mart_fct_employee_day }o--|| mart_dim_job : "job_id"
    mart_fct_employee_day }o--o| mart_dim_employee : "manager_employee_id"
    mart_fct_employee_day }o--o| mart_dim_leave_type : "leave_type_id"
    mart_fct_leave_day }o--|| mart_dim_date : "leave_date"
    mart_fct_leave_day }o--|| mart_dim_employee : "employee_id"
    mart_fct_leave_day }o--|| mart_dim_leave_type : "leave_type_id"
    mart_fct_leave_day }o--|| mart_dim_site : "site_id"
    mart_fct_leave_day }o--|| mart_dim_department : "department_id"
    mart_fct_employee_month }o--|| mart_dim_employee : "employee_id"
    mart_fct_employee_month }o--|| mart_dim_month : "month_start_date"
    mart_fct_employee_month }o--|| mart_dim_site : "site_id"
    mart_fct_employee_month }o--|| mart_dim_department : "department_id"
    mart_fct_employee_month }o--|| mart_dim_job : "job_id"
    mart_fct_employee_month }o--o| mart_dim_employee : "manager_employee_id"
    mart_fct_lifecycle_event }o--|| mart_dim_employee : "employee_id"
    mart_fct_lifecycle_event }o--|| mart_dim_date : "event_date"
    mart_fct_lifecycle_event }o--|| mart_dim_month : "event_month_start_date"
    mart_fct_lifecycle_event }o--|| mart_dim_site : "site_id"
    mart_fct_lifecycle_event }o--|| mart_dim_department : "department_id"
    mart_fct_lifecycle_event }o--o| mart_dim_employee : "manager_employee_id"
    mart_fct_lifecycle_event }o--o| mart_dim_site : "from_site_id"
    mart_fct_lifecycle_event }o--o| mart_dim_site : "to_site_id"
    mart_fct_lifecycle_event }o--o| mart_dim_department : "from_department_id"
    mart_fct_lifecycle_event }o--o| mart_dim_department : "to_department_id"
    mart_fct_lifecycle_event }o--o| mart_dim_job : "from_job_id"
    mart_fct_lifecycle_event }o--o| mart_dim_job : "to_job_id"
    mart_fct_department_month }o--|| mart_dim_department : "department_id"
    mart_fct_department_month }o--|| mart_dim_month : "month_start_date"
    mart_fct_department_month }o--|| mart_dim_site : "site_id"
```

| Table | Grain | Built from |
| --- | --- | --- |
| `mart_dim_date` | one row per calendar day | `core_public_holidays` |
| `mart_dim_month` | one row per calendar month | `mart_dim_date` |
| `mart_dim_site` | one row per site | `core_sites` |
| `mart_dim_department` | one row per department | `core_departments` |
| `mart_dim_job` | one row per job | `core_jobs` |
| `mart_dim_employee` | one row per employee | `core_employees`, `core_assignments`, `core_jobs`, `core_departments` |
| `mart_dim_leave_type` | one row per leave type | `core_leave_types` |
| `mart_dim_company_event` | one row per company event | `core_company_events` |
| `mart_fct_employee_day` | one row per employee per date, 1 January 2023 to 30 November 2026, with a scheduled shift (at most one per day), a clock punch or a working day of approved leave | `core_scheduled_shifts`, `core_clock_punches`, `core_assignments`, `core_jobs`, `core_departments`, `mart_fct_leave_day` |
| `mart_fct_leave_day` | one row per working day covered by an approved leave request (weekends and public holidays excluded), 1 January 2023 to 30 November 2026 | `core_leave_requests`, `core_assignments`, `core_jobs`, `core_departments`, `mart_dim_date` |
| `mart_fct_employee_month` | one row per employee per calendar month, January 2023 to November 2026, in which they were employed for at least one day | `core_employees`, `core_assignments`, `core_jobs`, `core_departments`, `core_compensation`, `core_lifecycle_events`, `mart_fct_employee_day`, `mart_fct_leave_day`, `mart_dim_month` |
| `mart_fct_lifecycle_event` | one row per lifecycle event of one employee | `core_lifecycle_events`, `core_departments`, `core_jobs`, `core_assignments`, `core_employees`, `mart_dim_month` |
| `mart_fct_department_month` | one row per department per calendar month, January 2023 to November 2026, for months in which the department has a budget or anyone employed (ai_automation starts in 2024) | `core_department_budgets`, `core_departments`, `mart_fct_employee_month` |

<details>
<summary><code>mart_dim_date</code>: Calendar of every day from 1 January 2010 (Parcelo was founded in 2010, so every hire date is inside it) to 30 November 2026, with its week, month, weekend and public-holiday markers.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `calendar_date` | DATE | PK | no |  | The day. |
| `week_start_date` | DATE |  | no |  | Monday of the day's week; weeks run Monday to Sunday. |
| `month_start_date` | DATE | FK `mart_dim_month.month_start_date` | no |  | First day of the day's month. |
| `calendar_year` | INTEGER |  | no |  | Year, such as 2025. |
| `day_of_week_number` | INTEGER |  | no |  | 1 for Monday through 7 for Sunday. |
| `day_name` | VARCHAR |  | no |  | Monday to Sunday. |
| `is_weekend` | BOOLEAN |  | no |  | True on Saturday and Sunday. |
| `is_public_holiday` | BOOLEAN |  | no |  | True on a public holiday. |
| `holiday_name` | VARCHAR |  | yes |  | Name of the public holiday; null on other days. |

</details>

<details>
<summary><code>mart_dim_month</code>: Calendar months from January 2010 to November 2026, the time axis of the monthly facts and of lifecycle events back to the earliest hire.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `month_start_date` | DATE | PK | no |  | First day of the month; identifies the month. |
| `month_end_date` | DATE |  | no |  | Last day of the month. |
| `calendar_year` | INTEGER |  | no |  | Year, such as 2025. |
| `calendar_quarter` | INTEGER |  | no |  | Quarter of the year, 1 to 4. |
| `month_number` | INTEGER |  | no |  | Month of the year, 1 to 12. |
| `month_name` | VARCHAR |  | no |  | Month name and year, such as January 2025. |
| `working_days` | INTEGER |  | no |  | Weekdays in the month that are not public holidays. |

</details>

<details>
<summary><code>mart_dim_site</code>: Parcelo's four work sites, for filtering and colouring every chart.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `site_id` | VARCHAR | PK | no |  | Short text id of the site: head_office, north, south or support. |
| `site_name` | VARCHAR |  | no |  | Display name of the site. |
| `site_kind` | VARCHAR |  | no |  | head_office, fulfilment_centre or support_centre. |
| `city` | VARCHAR |  | yes |  | Fictional city the site is in. |

</details>

<details>
<summary><code>mart_dim_department</code>: Departments with their site and parent department, for filtering and grouping.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `department_id` | VARCHAR | PK | no |  | Short text id of the department, such as ai_automation. |
| `department_name` | VARCHAR |  | no |  | Display name of the department. |
| `site_id` | VARCHAR | FK `mart_dim_site.site_id` | no |  | Site the department works at. |
| `parent_department_id` | VARCHAR | FK `mart_dim_department.department_id` | yes |  | Department this one reports into; null for a top-level department. |
| `parent_department_name` | VARCHAR |  | yes |  | Display name of the parent department; null for a top-level department. |

</details>

<details>
<summary><code>mart_dim_job</code>: The job catalogue: title, family, level and pay basis.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `job_id` | VARCHAR | PK | no |  | Short text id of the job. |
| `job_title` | VARCHAR |  | no |  | Job title. |
| `job_family` | VARCHAR |  | no |  | Group of related jobs, such as fulfilment, support or ai_automation. |
| `job_level` | INTEGER |  | no |  | Seniority level within the family, 1 the most junior. |
| `pay_basis` | VARCHAR |  | no |  | hourly or salaried. |

</details>

<details>
<summary><code>mart_dim_employee</code>: One row per employee without any personal or contact details: employment dates, how they left, and their latest placement. Use employee_id to join; names and contact details stay in core.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `employee_id` | INTEGER | PK | no |  | Employee number. |
| `hire_date` | DATE |  | no |  | First day of employment. |
| `exit_date` | DATE |  | yes |  | Last day of employment; null while employed. |
| `is_active` | BOOLEAN |  | no |  | True when the person was still employed on 30 November 2026, the last day of the data. |
| `is_voluntary_exit` | BOOLEAN |  | yes |  | True when the person resigned, false when let go; null while employed. |
| `exit_reason` | VARCHAR |  | yes |  | Main reason recorded at exit; null while employed. |
| `latest_site_id` | VARCHAR | FK `mart_dim_site.site_id` | no |  | Site of the latest assignment: today's for current staff, the last one for leavers. |
| `latest_department_id` | VARCHAR | FK `mart_dim_department.department_id` | no |  | Department of the latest assignment. |
| `latest_job_id` | VARCHAR | FK `mart_dim_job.job_id` | no |  | Job of the latest assignment. |
| `latest_manager_employee_id` | INTEGER | FK `mart_dim_employee.employee_id` | yes |  | Direct manager in the latest assignment. |
| `is_people_manager` | BOOLEAN |  | no |  | True when the person was anyone's direct manager at any time. |

</details>

<details>
<summary><code>mart_dim_leave_type</code>: The three kinds of leave: vacation, sick leave and unpaid leave.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `leave_type_id` | VARCHAR | PK | no |  | vacation, sick or unpaid. |
| `leave_type_name` | VARCHAR |  | no |  | Display name of the leave type. |
| `is_paid` | BOOLEAN |  | no |  | True when the employee is paid during this leave. |

</details>

<details>
<summary><code>mart_dim_company_event</code>: Dated company changes (AI rollouts, the new AI and Automation team, South's clock replacement), so dashboards can mark them and the agent can explain a change.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `company_event_id` | VARCHAR | PK | no |  | Short text id of the event. |
| `event_date` | DATE | FK `mart_dim_date.calendar_date` | no |  | Date the change took effect. |
| `site_id` | VARCHAR | FK `mart_dim_site.site_id` | yes |  | Site affected; null when the whole company is. |
| `event_kind` | VARCHAR |  | no |  | Kind of change, such as ai_shift_planner, support_copilot, team_formed, hiring_freeze or time_clock_replacement. |
| `event_title` | VARCHAR |  | no |  | One-line title, as shown on a dashboard marker. |
| `event_description` | VARCHAR |  | no |  | A few sentences on what changed and why. |

</details>

<details>
<summary><code>mart_fct_employee_day</code>: Each person's working day: where they were placed, the shift they were scheduled for, when they actually clocked in and out, hours worked and overtime, the day's anomaly flags, and any leave taken. Head-office staff, who don't clock in, appear only on leave days.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `employee_id` | INTEGER | PK, FK `mart_dim_employee.employee_id` | no |  | Who worked. |
| `work_date` | DATE | PK, FK `mart_dim_date.calendar_date` | no |  | The day. |
| `site_id` | VARCHAR | FK `mart_dim_site.site_id` | no |  | The person's site that day. |
| `department_id` | VARCHAR | FK `mart_dim_department.department_id` | no |  | The person's department that day. |
| `job_id` | VARCHAR | FK `mart_dim_job.job_id` | no |  | The person's job that day. |
| `manager_employee_id` | INTEGER | FK `mart_dim_employee.employee_id` | yes |  | The person's direct manager that day. |
| `pay_basis` | VARCHAR |  | no |  | hourly or salaried, from the job held that day. |
| `is_scheduled` | BOOLEAN |  | no |  | True when the person had a scheduled shift that day. |
| `shift_planning_method` | VARCHAR |  | yes |  | Who made the day's roster: manual or ai_planner; null when not scheduled. |
| `scheduled_start_time` | TIME |  | yes |  | Scheduled start of the shift, site local time; null when not scheduled. |
| `scheduled_end_time` | TIME |  | yes |  | Scheduled end of the shift, site local time; null when not scheduled. |
| `scheduled_hours` | NUMBER(5,2) |  | no |  | Paid hours scheduled that day; 0 when not scheduled. |
| `first_clock_in_time` | TIME |  | yes |  | Time of the day's first clock-in, site local time; null when the person did not clock in. |
| `last_clock_out_time` | TIME |  | yes |  | Time of the day's last clock-out, site local time, repeated punches skipped; null when the person did not clock in or a clock-out is missing. |
| `punch_count` | INTEGER |  | no |  | Clock punches recorded that day, repeats included. |
| `worked_hours` | NUMBER(5,2) |  | yes |  | Paid hours worked: the time between each clock-in and its clock-out, summed over the day's pairs (repeated punches ignored), minus the scheduled break; no break is taken off on an unscheduled day. Null when a clock-out is missing, since the hours are unknown. |
| `overtime_hours` | NUMBER(5,2) |  | yes |  | Hours worked beyond the scheduled hours that day (all worked hours on an unscheduled day), never below 0. Null when worked_hours is null. |
| `late_minutes` | INTEGER |  | yes |  | Minutes between the scheduled start and the first clock-in, 0 when on time or early; null when not scheduled or no clock-in. |
| `is_late_arrival` | BOOLEAN |  | no |  | True when the first clock-in was more than 5 minutes after the scheduled start. |
| `is_missing_clock_out` | BOOLEAN |  | no |  | True when a clock-in that day has no matching clock-out. |
| `is_double_punch` | BOOLEAN |  | no |  | True when the day has at least one repeated punch. |
| `is_on_leave` | BOOLEAN |  | no |  | True when the person was on approved leave that day. |
| `leave_type_id` | VARCHAR | FK `mart_dim_leave_type.leave_type_id` | yes |  | Kind of leave taken that day; null when not on leave. |

</details>

<details>
<summary><code>mart_fct_leave_day</code>: Leave actually taken, one row per working day of approved leave, so leave can be counted by day, week or month even when a request spans months.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `leave_request_id` | INTEGER | PK | no |  | The approved request this day belongs to. |
| `leave_date` | DATE | PK, FK `mart_dim_date.calendar_date` | no |  | The day of leave. |
| `employee_id` | INTEGER | FK `mart_dim_employee.employee_id` | no |  | Who was on leave. |
| `leave_type_id` | VARCHAR | FK `mart_dim_leave_type.leave_type_id` | no |  | vacation, sick or unpaid. |
| `site_id` | VARCHAR | FK `mart_dim_site.site_id` | no |  | The person's site that day. |
| `department_id` | VARCHAR | FK `mart_dim_department.department_id` | no |  | The person's department that day. |
| `pay_basis` | VARCHAR |  | no |  | hourly or salaried, from the job held that day. |

</details>

<details>
<summary><code>mart_fct_employee_month</code>: The main analysis table: one row per person per month they were employed, with their placement at month end, whether they joined or left that month, tenure and promotion history, overtime streaks, hours, leave and pay. Headcount, hires, turnover, overtime and absence are all counted from it.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `employee_id` | INTEGER | PK, FK `mart_dim_employee.employee_id` | no |  | Who. |
| `month_start_date` | DATE | PK, FK `mart_dim_month.month_start_date` | no |  | First day of the month. |
| `site_id` | VARCHAR | FK `mart_dim_site.site_id` | no |  | Site on the person's last employed day of the month. |
| `department_id` | VARCHAR | FK `mart_dim_department.department_id` | no |  | Department on the person's last employed day of the month. |
| `job_id` | VARCHAR | FK `mart_dim_job.job_id` | no |  | Job on the person's last employed day of the month. |
| `job_level` | INTEGER |  | no |  | Level of that job, 1 the most junior. |
| `manager_employee_id` | INTEGER | FK `mart_dim_employee.employee_id` | yes |  | Direct manager on the person's last employed day of the month. |
| `pay_basis` | VARCHAR |  | no |  | hourly or salaried, from that job. |
| `employed_days` | INTEGER |  | no |  | Calendar days of the month the person was employed; divide by 7 for worker-weeks. |
| `is_active_at_month_start` | BOOLEAN |  | no |  | True when employed on the first day of the month; counts towards opening headcount. |
| `is_active_at_month_end` | BOOLEAN |  | no |  | True when employed on the last day of the month; counts towards month-end headcount. |
| `is_hired_this_month` | BOOLEAN |  | no |  | True when the hire date falls in this month. |
| `is_exited_this_month` | BOOLEAN |  | no |  | True when the exit date falls in this month. |
| `is_voluntary_exit` | BOOLEAN |  | yes |  | In the exit month, true when the person resigned and false when let go; null in every other month. |
| `exit_reason` | VARCHAR |  | yes |  | In the exit month, the main reason recorded; null in every other month. |
| `is_promoted_this_month` | BOOLEAN |  | no |  | True when a promotion took effect this month. |
| `tenure_months` | INTEGER |  | no |  | Whole months from the hire date to the last employed day of the month; exact even for people hired before 2023. |
| `months_since_last_promotion` | INTEGER |  | no |  | Whole months from the latest promotion (or from the hire date, if never promoted) to the last employed day of the month; exact, since promotions are kept back to the hire date. |
| `current_overtime_streak_weeks` | INTEGER |  | no |  | Consecutive overtime weeks, counting back from the last full Monday-to-Sunday week ending on or before the person's last employed day of the month; 0 when that week was not an overtime week. An overtime week is a Monday-to-Sunday week with at least 1.0 overtime hour. Hours data starts in 2023, so weeks before 2 January 2023 (the first full week) never count. |
| `longest_overtime_streak_weeks` | INTEGER |  | no |  | Longest run of consecutive overtime weeks among the full Monday-to-Sunday weeks from the hire date up to the last full week ending on or before the person's last employed day of the month. An overtime week is a Monday-to-Sunday week with at least 1.0 overtime hour. Hours data starts in 2023, so weeks before 2 January 2023 (the first full week) never count. |
| `scheduled_shift_days` | INTEGER |  | no |  | Days in the month with a scheduled shift (at most one shift per day); the base for an absence rate. |
| `scheduled_hours` | NUMBER(7,2) |  | no |  | Paid hours scheduled in the month. |
| `worked_hours` | NUMBER(7,2) |  | no |  | Paid hours worked in the month, from clock punches; days with a missing clock-out add nothing. |
| `overtime_hours` | NUMBER(7,2) |  | no |  | Hours worked beyond the schedule in the month. |
| `sick_leave_days` | INTEGER |  | no |  | Working days of approved sick leave in the month. |
| `vacation_leave_days` | INTEGER |  | no |  | Working days of approved vacation in the month. |
| `unpaid_leave_days` | INTEGER |  | no |  | Working days of approved unpaid leave in the month. |
| `annualized_pay_usd` | NUMBER(12,2) |  | no | pay | Yearly base pay on the last employed day of the month, in US dollars. |
| `pay_cost_usd` | NUMBER(12,2) |  | no | pay | What the person cost in pay this month, in US dollars. For each employed day of the month, the yearly base pay in effect that day (hourly workers: hourly rate times 2,080) divided by 365, so a mid-month raise applies from its date. An unpaid leave day subtracts one working day's pay: the yearly base pay in effect that day divided by 260. Paid leave changes nothing. Hourly workers add each day's overtime hours times the hourly rate in effect that day times 1.5. A day with a missing clock-out adds no overtime pay; its base pay still counts. |

</details>

<details>
<summary><code>mart_fct_lifecycle_event</code>: Every hire, promotion, salary adjustment, transfer and exit, with the site, department, job level and pay before and after, and for exits whether the person resigned and why. Goes back to each person's hire date (before 2023 too). Before 1 January 2023 the data holds only the career history of people employed on that day; nobody who left earlier is included, so counts before 2023 are incomplete.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `lifecycle_event_id` | INTEGER | PK | no |  | Id of the event. |
| `employee_id` | INTEGER | FK `mart_dim_employee.employee_id` | no |  | Who the event happened to. |
| `event_date` | DATE | FK `mart_dim_date.calendar_date` | no |  | Date the change took effect. |
| `event_month_start_date` | DATE | FK `mart_dim_month.month_start_date` | no |  | First day of the event's month, for monthly counts. |
| `event_type` | VARCHAR |  | no |  | hire, promotion, salary_adjustment, transfer or exit. A move to another department is always a transfer, whatever happens to job, level and pay, and any pay change is on that row. A promotion is a move to a higher job_level in the same department and job family. A salary_adjustment is a pay change with no job or department change. One row per event, never two for one move. |
| `event_reason` | VARCHAR |  | yes |  | Reason recorded with the event; for an exit, the exit reason. |
| `is_voluntary_exit` | BOOLEAN |  | yes |  | For an exit, true when the person resigned and false when let go; null for other events. |
| `site_id` | VARCHAR | FK `mart_dim_site.site_id` | no |  | The person's site after the event, or for an exit the site they left. Use it to count events per site. |
| `department_id` | VARCHAR | FK `mart_dim_department.department_id` | no |  | The person's department after the event, or for an exit the department they left. |
| `manager_employee_id` | INTEGER | FK `mart_dim_employee.employee_id` | yes |  | The person's direct manager just before the event (for a hire, their first manager). |
| `from_site_id` | VARCHAR | FK `mart_dim_site.site_id` | yes |  | Site just before the event; null for a hire. |
| `to_site_id` | VARCHAR | FK `mart_dim_site.site_id` | yes |  | Site just after the event; null for an exit. |
| `from_department_id` | VARCHAR | FK `mart_dim_department.department_id` | yes |  | Department just before the event; null for a hire. |
| `to_department_id` | VARCHAR | FK `mart_dim_department.department_id` | yes |  | Department just after the event; null for an exit. |
| `from_job_id` | VARCHAR | FK `mart_dim_job.job_id` | yes |  | Job just before the event; null for a hire. |
| `to_job_id` | VARCHAR | FK `mart_dim_job.job_id` | yes |  | Job just after the event; null for an exit. |
| `old_job_level` | INTEGER |  | yes |  | Job level just before the event; null for a hire. |
| `new_job_level` | INTEGER |  | yes |  | Job level just after the event; null for an exit. |
| `old_annualized_pay_usd` | NUMBER(12,2) |  | yes | pay | Yearly base pay just before the event, in US dollars; null for a hire. |
| `new_annualized_pay_usd` | NUMBER(12,2) |  | yes | pay | Yearly base pay just after the event, in US dollars; null for an exit. |
| `pay_change_usd` | NUMBER(12,2) |  | yes | pay | New minus old yearly base pay, in US dollars; null for a hire or an exit. |
| `pay_change_pct` | NUMBER(7,4) |  | yes |  | Pay change as a fraction of the old pay (0.05 is a 5% raise); null for a hire or an exit. |
| `tenure_months` | INTEGER |  | no |  | Whole months from the hire date to the event date; 0 for a hire. |

</details>

<details>
<summary><code>mart_fct_department_month</code>: Each department's month: budget against actual pay cost, and headcount, hires, exits and overtime. Budget columns come from finance (core_department_budgets). Every people, hours and pay figure is a sum over mart_fct_employee_month grouped by its department_id, the department on each person's last employed day of the month, so it always agrees with that mart.</summary>

| Column | Type | Key | Null | PII | Comment |
| --- | --- | --- | --- | --- | --- |
| `department_id` | VARCHAR | PK, FK `mart_dim_department.department_id` | no |  | The department. |
| `month_start_date` | DATE | PK, FK `mart_dim_month.month_start_date` | no |  | First day of the month. |
| `site_id` | VARCHAR | FK `mart_dim_site.site_id` | no |  | Site the department works at. |
| `budget_usd` | NUMBER(12,2) |  | yes |  | Planned pay cost for the month in US dollars, from core_department_budgets; null when finance set no budget. |
| `budgeted_headcount` | INTEGER |  | yes |  | Headcount the department planned for, from core_department_budgets; null when finance set no budget. |
| `pay_cost_usd` | NUMBER(12,2) |  | no |  | Actual pay cost in US dollars: the sum of pay_cost_usd in mart_fct_employee_month over the people placed in this department that month (their department on their last employed day of the month). |
| `budget_variance_usd` | NUMBER(12,2) |  | yes |  | budget_usd minus pay_cost_usd; negative means over budget. Null when there is no budget. |
| `headcount_at_month_start` | INTEGER |  | no |  | People employed on the first day of the month and placed in this department by the month-end rule: the sum of is_active_at_month_start in mart_fct_employee_month for this department_id. |
| `headcount_at_month_end` | INTEGER |  | no |  | People employed on the last day of the month in this department: the sum of is_active_at_month_end in mart_fct_employee_month for this department_id. |
| `hire_count` | INTEGER |  | no |  | People hired this month and placed in this department by the month-end rule: the count of is_hired_this_month in mart_fct_employee_month. |
| `exit_count` | INTEGER |  | no |  | People who left Parcelo this month from this department (their department on their last day): the count of is_exited_this_month in mart_fct_employee_month. |
| `voluntary_exit_count` | INTEGER |  | no |  | Of those, people who resigned: the count of is_voluntary_exit true in mart_fct_employee_month. |
| `overtime_hours` | NUMBER(9,2) |  | no |  | Overtime hours of the people placed in this department by the month-end rule: the sum of overtime_hours in mart_fct_employee_month, including hours worked earlier in the month in another department. |

</details>

## Raw and staging: one pair per source file

Each file a source system exports lands as `raw_<name>`: every column as text, exactly as delivered, plus `source_file_name`, `source_row_number` and `loaded_at`. It is then typed as `stg_<name>`: the declared types, plus anomaly flags as booleans. Anomalies are flagged, never deleted.

| Source file | System | Raw table | Staging table | Grain | Flags |
| --- | --- | --- | --- | --- | --- |
| `hr_sites.csv` | hr | `raw_hr_sites` | `stg_hr_sites` | one row per site |  |
| `hr_departments.csv` | hr | `raw_hr_departments` | `stg_hr_departments` | one row per department |  |
| `hr_jobs.csv` | hr | `raw_hr_jobs` | `stg_hr_jobs` | one row per job |  |
| `hr_employees.csv` | hr | `raw_hr_employees` | `stg_hr_employees` | one row per employee (a person hired twice would get a second employee_id; this data has no rehires) |  |
| `hr_assignments.csv` | hr | `raw_hr_assignments` | `stg_hr_assignments` | one row per employee per assignment period |  |
| `hr_compensation.csv` | hr | `raw_hr_compensation` | `stg_hr_compensation` | one row per employee per pay period (a period of unchanged pay rate) |  |
| `hr_lifecycle_events.csv` | hr | `raw_hr_lifecycle_events` | `stg_hr_lifecycle_events` | one row per HR action on one employee |  |
| `hr_public_holidays.csv` | hr | `raw_hr_public_holidays` | `stg_hr_public_holidays` | one row per public holiday date |  |
| `time_clock_punches.csv` | time_clock | `raw_time_clock_punches` | `stg_time_clock_punches` | one row per punch on a time clock | `is_double_punch`, `is_missing_clock_out`, `is_late_arrival` |
| `leave_types.csv` | leave | `raw_leave_types` | `stg_leave_types` | one row per leave type |  |
| `leave_requests.csv` | leave | `raw_leave_requests` | `stg_leave_requests` | one row per leave request |  |
| `finance_department_budgets.csv` | finance | `raw_finance_department_budgets` | `stg_finance_department_budgets` | one row per department per month |  |
| `operations_shifts.csv` | operations | `raw_operations_shifts` | `stg_operations_shifts` | one row per scheduled shift for one employee; at most one shift per person per day, so employee_id and shift_date are unique |  |
| `operations_company_events.csv` | operations | `raw_operations_company_events` | `stg_operations_company_events` | one row per company event |  |
