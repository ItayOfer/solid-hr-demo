# Review: the semantic layer `parcelo_hr`

Written by `make semantic-build` from `semantic/inputs/`, the glossary and the vocabulary packs; never edited by hand. Correct the draft in `semantic/corrections.yml` (each correction with its reason) and certify with `make certify` (semantic/README.md).

- Metrics: 31 (23 from the glossary, 8 suggested by the warehouse)
- Metrics with open flags: 0
- Corrections applied: 73
- Certified: 31 of 31
- Dimensions: 27; tables: 27; joins: 42
- Data through: 2026-11-30

Fixture results compile each worked example with privacy off, on the glossary's hand-made data, as the glossary checks the computation. The server always compiles with privacy on.

## Metrics

### `exits`: Leavers

- **Area** R1 · **unit** count · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The number of people who left Parcelo in the period, whether they resigned or were let go.
- **Glossary formula:** count of employee-months with is_exited_this_month
- **Glossary filters:** No filter: resignations and dismissals both count; is_voluntary_exit tells them apart.
- **Glossary grain:** month, by site, department, job, manager or pay basis (their placement on their last day)
- **Computation:** `sum(case when is_exited_this_month then 1 else 0 end)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, exit_reason, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, exit_reason, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "exits", "time_from": "2025-01-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 2.0000 against 2 expected: matches

```sql
SELECT
  COALESCE(SUM(CASE WHEN is_exited_this_month THEN 1 ELSE 0 END), 0) AS value
FROM mart_fct_employee_month
WHERE
  month_start_date BETWEEN CAST('2025-01-01' AS DATE) AND CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `exits`; dbt `mart_fct_employee_month`; Tableau `Leavers`; columns is_exited_this_month, month_start_date
- **Corrected** `metrics.exits.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `headcount`: Headcount

- **Area** R1 · **unit** count · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The number of people employed on the last day of the month. For a period of several months, the last month's number.
- **Glossary formula:** count of employee-months with is_active_at_month_end, in the last month of the period
- **Glossary filters:** Employees only; Parcelo has no contractors in the data. A person counts once, in the department they are in on the last day of the month.
- **Glossary grain:** month, by site, department, job, manager or pay basis (month-end placement)
- **Computation:** `count(*)`
- **Snapshot:** the last period of each time bucket
- **Always-on filters:** `is_active_at_month_end`
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "headcount", "time_from": "2025-02-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 7.0000 against 7 expected: matches

```sql
SELECT
  COALESCE(COUNT(*), 0) AS value
FROM mart_fct_employee_month
WHERE
  is_active_at_month_end AND month_start_date = CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `headcount`; dbt `mart_fct_employee_month`; Tableau `Headcount`; columns is_active_at_month_end, month_start_date
- **Corrected** `metrics.headcount.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.headcount.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `hires`: Hires

- **Area** R1 · **unit** count · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The number of people who joined Parcelo in the period.
- **Glossary formula:** count of employee-months with is_hired_this_month
- **Glossary filters:** No filter: every hire in the period counts, placed by the month-end rule (their department on the last day of their first month).
- **Glossary grain:** month, by site, department, job, manager or pay basis (month-end placement)
- **Computation:** `sum(case when is_hired_this_month then 1 else 0 end)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "hires", "time_from": "2025-01-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 1.0000 against 1 expected: matches

```sql
SELECT
  COALESCE(SUM(CASE WHEN is_hired_this_month THEN 1 ELSE 0 END), 0) AS value
FROM mart_fct_employee_month
WHERE
  month_start_date BETWEEN CAST('2025-01-01' AS DATE) AND CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `hires`; dbt `mart_fct_employee_month`; Tableau `Hires`; columns is_hired_this_month, month_start_date
- **Corrected** `metrics.hires.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.hires.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `involuntary_turnover_rate`: Involuntary turnover rate (monthly)

- **Area** R1 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Of the people we had in an average month, the share who were let go that month (layoffs and dismissals). Over several months it is one ratio, as for voluntary turnover.
- **Glossary formula:** dismissals in the period ÷ the sum, over its months, of average headcount ((people at the month's start + people at its end) ÷ 2)
- **Glossary filters:** Dismissals only (is_voluntary_exit false); resignations are not counted. The denominator is the same group the filters select, month by month.
- **Glossary grain:** month, by site, department, manager or pay basis (each month placed by the month-end rule)
- **Computation:** `sum(case when is_voluntary_exit = false then 1 else 0 end)` ÷ `(sum(case when is_active_at_month_start then 1 else 0 end) + sum(case when is_active_at_month_end then 1 else 0 end)) / 2.0`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "involuntary_turnover_rate", "time_from": "2025-01-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 0.0690 against 0.069 expected: matches

```sql
SELECT
  SUM(CASE WHEN is_voluntary_exit = FALSE THEN 1 ELSE 0 END) / NULLIF(
    (
      SUM(CASE WHEN is_active_at_month_start THEN 1 ELSE 0 END) + SUM(CASE WHEN is_active_at_month_end THEN 1 ELSE 0 END)
    ) / 2.0,
    0
  ) AS value,
  SUM(CASE WHEN is_voluntary_exit = FALSE THEN 1 ELSE 0 END) AS numerator,
  (
    SUM(CASE WHEN is_active_at_month_start THEN 1 ELSE 0 END) + SUM(CASE WHEN is_active_at_month_end THEN 1 ELSE 0 END)
  ) / 2.0 AS denominator
FROM mart_fct_employee_month
WHERE
  month_start_date BETWEEN CAST('2025-01-01' AS DATE) AND CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `involuntary_turnover_rate`; dbt `mart_fct_employee_month`; columns is_active_at_month_end, is_active_at_month_start, is_voluntary_exit, month_start_date
- **Corrected** `metrics.involuntary_turnover_rate.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.involuntary_turnover_rate.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `turnover_rate`: Total turnover rate (monthly)

- **Area** R1 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Of the people we had in an average month, the share who left that month for any reason. Over several months it is one ratio, total leavers over total average headcount, as for voluntary turnover.
- **Glossary formula:** leavers in the period ÷ the sum, over its months, of average headcount ((people at the month's start + people at its end) ÷ 2)
- **Glossary filters:** Resignations and dismissals both count. The denominator is the same group the filters select, month by month.
- **Glossary grain:** month, by site, department, manager or pay basis (each month placed by the month-end rule)
- **Computation:** `sum(case when is_exited_this_month then 1 else 0 end)` ÷ `(sum(case when is_active_at_month_start then 1 else 0 end) + sum(case when is_active_at_month_end then 1 else 0 end)) / 2.0`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "turnover_rate", "time_from": "2025-02-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 0.1429 against 0.1429 expected: matches

```sql
SELECT
  SUM(CASE WHEN is_exited_this_month THEN 1 ELSE 0 END) / NULLIF(
    (
      SUM(CASE WHEN is_active_at_month_start THEN 1 ELSE 0 END) + SUM(CASE WHEN is_active_at_month_end THEN 1 ELSE 0 END)
    ) / 2.0,
    0
  ) AS value,
  SUM(CASE WHEN is_exited_this_month THEN 1 ELSE 0 END) AS numerator,
  (
    SUM(CASE WHEN is_active_at_month_start THEN 1 ELSE 0 END) + SUM(CASE WHEN is_active_at_month_end THEN 1 ELSE 0 END)
  ) / 2.0 AS denominator
FROM mart_fct_employee_month
WHERE
  month_start_date = CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `turnover_rate`; dbt `mart_fct_employee_month`; columns is_active_at_month_end, is_active_at_month_start, is_exited_this_month, month_start_date
- **Corrected** `metrics.turnover_rate.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.turnover_rate.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `voluntary_turnover_rate`: Voluntary turnover rate (monthly)

- **Area** R1 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Of the people we had in an average month, the share who resigned that month. Over several months it is one ratio, total resignations over total average headcount, which weights busier months more; it equals the plain average of the monthly rates only when headcount is flat. Tableau must compute it as that one ratio.
- **Glossary formula:** resignations in the period ÷ the sum, over its months, of average headcount ((people at the month's start + people at its end) ÷ 2)
- **Glossary filters:** Resignations only (is_voluntary_exit true); people let go are not counted. The denominator is the same group the filters select, month by month.
- **Glossary grain:** month, by site, department, manager or pay basis (each month placed by the month-end rule)
- **Computation:** `sum(case when is_voluntary_exit then 1 else 0 end)` ÷ `(sum(case when is_active_at_month_start then 1 else 0 end) + sum(case when is_active_at_month_end then 1 else 0 end)) / 2.0`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "voluntary_turnover_rate", "time_from": "2025-01-01", "time_to": "2025-01-31", "filters": [{"dimension": "site", "op": "eq", "values": ["south"]}]}`
- **On the glossary fixture:** 0.2857 against 0.2857 expected: matches

```sql
SELECT
  SUM(CASE WHEN is_voluntary_exit THEN 1 ELSE 0 END) / NULLIF(
    (
      SUM(CASE WHEN is_active_at_month_start THEN 1 ELSE 0 END) + SUM(CASE WHEN is_active_at_month_end THEN 1 ELSE 0 END)
    ) / 2.0,
    0
  ) AS value,
  SUM(CASE WHEN is_voluntary_exit THEN 1 ELSE 0 END) AS numerator,
  (
    SUM(CASE WHEN is_active_at_month_start THEN 1 ELSE 0 END) + SUM(CASE WHEN is_active_at_month_end THEN 1 ELSE 0 END)
  ) / 2.0 AS denominator
FROM mart_fct_employee_month
WHERE
  site_id = 'south' AND month_start_date = CAST('2025-01-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `voluntary_turnover_rate`; dbt `mart_fct_employee_month`; Tableau `Voluntary turnover rate (monthly)`; columns is_active_at_month_end, is_active_at_month_start, is_voluntary_exit, month_start_date, site_id
- **Corrected** `metrics.voluntary_turnover_rate.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.voluntary_turnover_rate.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `avg_span_of_control`: Average span of control

- **Area** R2 · **unit** count · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** How many people the average manager directly manages at the end of the month.
- **Glossary formula:** people employed at month end who have a manager ÷ the number of distinct managers they report to
- **Glossary filters:** Direct reports only; a manager's manager is not counted twice. People with no manager (the top of the tree) are left out.
- **Glossary grain:** month, by site or department of the people managed
- **Computation:** `count(*)` ÷ `count(distinct manager_employee_id)`
- **Snapshot:** the last period of each time bucket
- **Always-on filters:** `is_active_at_month_end`, `manager_employee_id is not null`
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, pay_basis, site_kind, tenure_months
- **Worked example:** `{"metric": "avg_span_of_control", "time_from": "2025-02-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 2.5000 against 2.5 expected: matches

```sql
SELECT
  COUNT(*) / NULLIF(COUNT(DISTINCT manager_employee_id), 0) AS value,
  COUNT(*) AS numerator,
  COUNT(DISTINCT manager_employee_id) AS denominator
FROM mart_fct_employee_month
WHERE
  is_active_at_month_end
  AND NOT manager_employee_id IS NULL
  AND month_start_date = CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `avg_span_of_control`; dbt `mart_fct_employee_month`; columns is_active_at_month_end, manager_employee_id, month_start_date
- **Corrected** `metrics.avg_span_of_control.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0); manager: a span of control per manager is just that manager's team size, not an average.
- **Corrected** `metrics.avg_span_of_control.flags`: Settled at certification: kept as a snapshot: a span of control is a point-in-time count, like headcount; dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `budget_used_rate`: Budget used

- **Area** R2 · **unit** percent · **origin** glossary · **table** `mart_fct_department_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The share of the planned pay budget that departments actually spent on pay. Above 100% means over budget.
- **Glossary formula:** pay cost ÷ budget, summed over the department-months selected
- **Glossary filters:** Only department-months that have a budget (budget_usd not null).
- **Glossary grain:** month, by department or site
- **Computation:** `sum(pay_cost_usd)` ÷ `sum(budget_usd)`
- **Always-on filters:** `budget_usd is not null`
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, department, parent_department_name, site, site_kind
- **Dimensions outside the glossary's grain:** city, parent_department_name, site_kind
- **Worked example:** `{"metric": "budget_used_rate", "time_from": "2025-01-01", "time_to": "2025-01-31"}`
- **On the glossary fixture:** 0.9575 against 0.9575 expected: matches

```sql
SELECT
  SUM(pay_cost_usd) / NULLIF(SUM(budget_usd), 0) AS value,
  SUM(pay_cost_usd) AS numerator,
  SUM(budget_usd) AS denominator
FROM mart_fct_department_month
WHERE
  NOT budget_usd IS NULL AND month_start_date = CAST('2025-01-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `budget_used_rate`; dbt `mart_fct_department_month`; Tableau `Budget used`; columns budget_usd, month_start_date, pay_cost_usd
- **Corrected** `metrics.budget_used_rate.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `pay_cost_usd`: Pay cost

- **Area** R2 · **unit** usd · **origin** glossary · **table** `mart_fct_department_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** What the people in a department cost in pay in the period, in US dollars, including overtime pay.
- **Glossary formula:** sum of pay_cost_usd over the department-months selected
- **Glossary filters:** No filter: every department-month counts, with or without a budget.
- **Glossary grain:** month, by department or site
- **Computation:** `sum(pay_cost_usd)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, department, parent_department_name, site, site_kind
- **Dimensions outside the glossary's grain:** city, parent_department_name, site_kind
- **Worked example:** `{"metric": "pay_cost_usd", "time_from": "2025-01-01", "time_to": "2025-01-31"}`
- **On the glossary fixture:** 76600.0000 against 76600 expected: matches

```sql
SELECT
  SUM(pay_cost_usd) AS value
FROM mart_fct_department_month
WHERE
  month_start_date = CAST('2025-01-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `pay_cost_usd`; dbt `mart_fct_department_month`; columns month_start_date, pay_cost_usd
- **Corrected** `metrics.pay_cost_usd.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `avg_weekly_overtime_hours`: Average weekly overtime per hourly worker

- **Area** R3 · **unit** hours · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The overtime hours an average hourly worker puts in each week they are employed. Salaried staff log no overtime and are not part of it.
- **Glossary formula:** overtime hours of hourly workers ÷ their worker-weeks, where worker-weeks are employed days ÷ 7
- **Glossary filters:** Hourly workers only (pay_basis = 'hourly'), always; it is part of the metric, not a choice. Overtime is time worked beyond the scheduled shift; days with a missing clock-out add none.
- **Glossary grain:** month, by site, department or manager
- **Computation:** `sum(overtime_hours)` ÷ `sum(employed_days) / 7.0`
- **Always-on filters:** `pay_basis = 'hourly'`
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, pay_basis, site_kind, tenure_months
- **Worked example:** `{"metric": "avg_weekly_overtime_hours", "time_from": "2025-01-01", "time_to": "2025-01-31", "filters": [{"dimension": "site", "op": "eq", "values": ["north"]}]}`
- **On the glossary fixture:** 0.9032 against 0.9032 expected: matches

```sql
SELECT
  SUM(overtime_hours) / NULLIF(SUM(employed_days) / 7.0, 0) AS value,
  SUM(overtime_hours) AS numerator,
  SUM(employed_days) / 7.0 AS denominator
FROM mart_fct_employee_month
WHERE
  pay_basis = 'hourly'
  AND site_id = 'north'
  AND month_start_date = CAST('2025-01-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `avg_weekly_overtime_hours`; dbt `mart_fct_employee_month`; Tableau `Average weekly overtime per hourly worker`; columns employed_days, month_start_date, overtime_hours, pay_basis, site_id
- **Corrected** `metrics.avg_weekly_overtime_hours.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.avg_weekly_overtime_hours.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `double_punch_rate`: Double-punch rate

- **Area** R3 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_day` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The share of clocked-in days with at least one repeated punch, a sign of a faulty clock or a mistake at the clock.
- **Glossary formula:** days with a double punch ÷ days with at least one clock punch
- **Glossary filters:** Days the person clocked in on.
- **Glossary grain:** day, by site, department, manager or pay basis
- **Computation:** `sum(case when is_double_punch then 1 else 0 end)` ÷ `sum(case when punch_count > 0 then 1 else 0 end)`
- **Always-on filters:** none
- **Time:** `work_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, job, job_family, job_level, manager, parent_department_name, pay_basis, shift_planning_method, site, site_kind
- **Dimensions outside the glossary's grain:** city, job, job_family, job_level, parent_department_name, shift_planning_method, site_kind
- **Worked example:** `{"metric": "double_punch_rate"}`
- **On the glossary fixture:** 0.0690 against 0.069 expected: matches

```sql
SELECT
  SUM(CASE WHEN is_double_punch THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN punch_count > 0 THEN 1 ELSE 0 END), 0) AS value,
  SUM(CASE WHEN is_double_punch THEN 1 ELSE 0 END) AS numerator,
  SUM(CASE WHEN punch_count > 0 THEN 1 ELSE 0 END) AS denominator
FROM mart_fct_employee_day
```

- **Flags:** none
- **Sources:** glossary `double_punch_rate`; dbt `mart_fct_employee_day`; columns is_double_punch, punch_count, work_date
- **Corrected** `metrics.double_punch_rate.dimensions`: Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- **Corrected** `metrics.double_punch_rate.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `late_arrival_rate`: Late-arrival rate

- **Area** R3 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_day` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The share of scheduled shifts where the person clocked in more than 5 minutes after the shift's start.
- **Glossary formula:** late arrivals ÷ scheduled days with at least one clock punch
- **Glossary filters:** Scheduled days the person clocked in on; leave days and days with no punch are left out.
- **Glossary grain:** day, by site, department, manager or pay basis
- **Computation:** `sum(case when is_late_arrival then 1 else 0 end)` ÷ `sum(case when is_scheduled and punch_count > 0 then 1 else 0 end)`
- **Always-on filters:** none
- **Time:** `work_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, job, job_family, job_level, manager, parent_department_name, pay_basis, shift_planning_method, site, site_kind
- **Dimensions outside the glossary's grain:** city, job, job_family, job_level, parent_department_name, shift_planning_method, site_kind
- **Worked example:** `{"metric": "late_arrival_rate"}`
- **On the glossary fixture:** 0.1034 against 0.1034 expected: matches

```sql
SELECT
  SUM(CASE WHEN is_late_arrival THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN is_scheduled AND punch_count > 0 THEN 1 ELSE 0 END), 0) AS value,
  SUM(CASE WHEN is_late_arrival THEN 1 ELSE 0 END) AS numerator,
  SUM(CASE WHEN is_scheduled AND punch_count > 0 THEN 1 ELSE 0 END) AS denominator
FROM mart_fct_employee_day
```

- **Flags:** none
- **Sources:** glossary `late_arrival_rate`; dbt `mart_fct_employee_day`; Tableau `Late-arrival rate`; columns is_late_arrival, is_scheduled, punch_count, work_date
- **Corrected** `metrics.late_arrival_rate.dimensions`: Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- **Corrected** `metrics.late_arrival_rate.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `missing_clock_out_rate`: Missing clock-out rate

- **Area** R3 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_day` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The share of clocked-in days where a clock-in has no matching clock-out, so the hours worked are unknown.
- **Glossary formula:** days with a missing clock-out ÷ days with at least one clock punch
- **Glossary filters:** Days the person clocked in on; a double punch never counts as a missing clock-out.
- **Glossary grain:** day, by site, department, manager or pay basis
- **Computation:** `sum(case when is_missing_clock_out then 1 else 0 end)` ÷ `sum(case when punch_count > 0 then 1 else 0 end)`
- **Always-on filters:** none
- **Time:** `work_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, job, job_family, job_level, manager, parent_department_name, pay_basis, shift_planning_method, site, site_kind
- **Dimensions outside the glossary's grain:** city, job, job_family, job_level, parent_department_name, shift_planning_method, site_kind
- **Worked example:** `{"metric": "missing_clock_out_rate", "filters": [{"dimension": "site", "op": "eq", "values": ["south"]}]}`
- **On the glossary fixture:** 0.1053 against 0.1053 expected: matches

```sql
SELECT
  SUM(CASE WHEN is_missing_clock_out THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN punch_count > 0 THEN 1 ELSE 0 END), 0) AS value,
  SUM(CASE WHEN is_missing_clock_out THEN 1 ELSE 0 END) AS numerator,
  SUM(CASE WHEN punch_count > 0 THEN 1 ELSE 0 END) AS denominator
FROM mart_fct_employee_day
WHERE
  site_id = 'south'
```

- **Flags:** none
- **Sources:** glossary `missing_clock_out_rate`; dbt `mart_fct_employee_day`; Tableau `Missing clock-out rate`; columns is_missing_clock_out, punch_count, site_id, work_date
- **Corrected** `metrics.missing_clock_out_rate.dimensions`: Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- **Corrected** `metrics.missing_clock_out_rate.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `overtime_hours`: Overtime hours

- **Area** R3 · **unit** hours · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Total hours worked beyond the scheduled shifts in the period.
- **Glossary formula:** sum of overtime_hours
- **Glossary filters:** No filter: every employee-month counts; days with a missing clock-out add none.
- **Glossary grain:** month, by site, department, manager or pay basis
- **Computation:** `sum(overtime_hours)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "overtime_hours", "time_from": "2025-02-01", "time_to": "2025-02-28", "filters": [{"dimension": "site", "op": "eq", "values": ["south"]}]}`
- **On the glossary fixture:** 20.0000 against 20 expected: matches

```sql
SELECT
  SUM(overtime_hours) AS value
FROM mart_fct_employee_month
WHERE
  site_id = 'south' AND month_start_date = CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `overtime_hours`; dbt `mart_fct_employee_month`; columns month_start_date, overtime_hours, site_id
- **Corrected** `metrics.overtime_hours.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.overtime_hours.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `worked_hours`: Worked hours

- **Area** R3 · **unit** hours · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Total paid hours worked in the period, from the time clocks.
- **Glossary formula:** sum of worked_hours
- **Glossary filters:** No filter: every employee-month counts; days with a missing clock-out add nothing, since their hours are unknown, and head-office staff, who do not clock in, add none.
- **Glossary grain:** month, by site, department, manager or pay basis
- **Computation:** `sum(worked_hours)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "worked_hours", "time_from": "2025-01-01", "time_to": "2025-01-31", "filters": [{"dimension": "site", "op": "eq", "values": ["north"]}]}`
- **On the glossary fixture:** 664.0000 against 664 expected: matches

```sql
SELECT
  SUM(worked_hours) AS value
FROM mart_fct_employee_month
WHERE
  site_id = 'north' AND month_start_date = CAST('2025-01-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `worked_hours`; dbt `mart_fct_employee_month`; columns month_start_date, site_id, worked_hours
- **Corrected** `metrics.worked_hours.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.worked_hours.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `absence_rate_weekly`: Absence rate (weekly)

- **Area** R4 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_day` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The share of people on a roster who were absent from work for at least one day in a given week, for illness or other unplanned reasons. Planned vacation does not count. It matches how the US Bureau of Labor Statistics measures absence.
- **Glossary formula:** person-weeks with at least one day of sick or unpaid leave ÷ person-weeks with any scheduled day or leave, at the rostered sites (North, South and support), in Monday-to-Sunday weeks
- **Glossary filters:** Sick and unpaid leave count; vacation does not. Rostered sites only. Head-office staff have no rosters and appear in the day mart only on leave days, so counting them would inflate the rate. A week belongs to the period that contains its Monday.
- **Glossary grain:** week, by site, department or pay basis
- **Computation:** `max(case when leave_type_id in ('sick', 'unpaid') then 1.0 else 0.0 end)`
- **Two-step:** averaged over employee_id by week
- **Always-on filters:** `(is_scheduled or is_on_leave)`, `site_id <> 'head_office'`
- **Time:** `work_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, job, job_family, job_level, manager, parent_department_name, pay_basis, shift_planning_method, site, site_kind
- **Dimensions outside the glossary's grain:** city, job, job_family, job_level, manager, parent_department_name, shift_planning_method, site_kind
- **Worked example:** `{"metric": "absence_rate_weekly"}`
- **On the glossary fixture:** 0.3333 against 0.3333 expected: matches

```sql
SELECT
  AVG(value) AS value
FROM (
  SELECT
    f.employee_id AS per_entity,
    c.week_start_date AS per_week,
    MAX(CASE WHEN f.leave_type_id IN ('sick', 'unpaid') THEN 1.0 ELSE 0.0 END) AS value
  FROM mart_fct_employee_day AS f
  JOIN mart_dim_date AS c
    ON c.calendar_date = f.work_date
  WHERE
    (
      f.is_scheduled OR f.is_on_leave
    ) AND f.site_id <> 'head_office'
  GROUP BY
    1,
    2
) AS per_entity_week
```

- **Flags:** none
- **Sources:** glossary `absence_rate_weekly`; dbt `mart_fct_employee_day`; Tableau `Absence rate (weekly)`; columns employee_id, is_on_leave, is_scheduled, leave_type_id, site_id, work_date
- **Corrected** `metrics.absence_rate_weekly.dimensions`: Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- **Corrected** `metrics.absence_rate_weekly.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `illness_absence_rate_weekly`: Sick-leave absence rate (weekly)

- **Area** R4 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_day` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The share of people on a roster who were off sick for at least one day in a given week.
- **Glossary formula:** person-weeks with at least one day of sick leave ÷ person-weeks with any scheduled day or leave, at the rostered sites (North, South and support), in Monday-to-Sunday weeks
- **Glossary filters:** Sick leave only. Rostered sites only, as for the absence rate. A week belongs to the period that contains its Monday.
- **Glossary grain:** week, by site, department or pay basis
- **Computation:** `max(case when leave_type_id = 'sick' then 1.0 else 0.0 end)`
- **Two-step:** averaged over employee_id by week
- **Always-on filters:** `(is_scheduled or is_on_leave)`, `site_id <> 'head_office'`
- **Time:** `work_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, job, job_family, job_level, manager, parent_department_name, pay_basis, shift_planning_method, site, site_kind
- **Dimensions outside the glossary's grain:** city, job, job_family, job_level, manager, parent_department_name, shift_planning_method, site_kind
- **Worked example:** `{"metric": "illness_absence_rate_weekly"}`
- **On the glossary fixture:** 0.1667 against 0.1667 expected: matches

```sql
SELECT
  AVG(value) AS value
FROM (
  SELECT
    f.employee_id AS per_entity,
    c.week_start_date AS per_week,
    MAX(CASE WHEN f.leave_type_id = 'sick' THEN 1.0 ELSE 0.0 END) AS value
  FROM mart_fct_employee_day AS f
  JOIN mart_dim_date AS c
    ON c.calendar_date = f.work_date
  WHERE
    (
      f.is_scheduled OR f.is_on_leave
    ) AND f.site_id <> 'head_office'
  GROUP BY
    1,
    2
) AS per_entity_week
```

- **Flags:** none
- **Sources:** glossary `illness_absence_rate_weekly`; dbt `mart_fct_employee_day`; columns employee_id, is_on_leave, is_scheduled, leave_type_id, site_id, work_date
- **Corrected** `metrics.illness_absence_rate_weekly.dimensions`: Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- **Corrected** `metrics.illness_absence_rate_weekly.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `sick_days_per_employee_month`: Sick days per employee per month

- **Area** R4 · **unit** days · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The average number of working days of sick leave a person takes in a month.
- **Glossary formula:** working days of sick leave ÷ employee-months
- **Glossary filters:** Approved sick leave only; vacation and unpaid leave are not counted. Every employee-month counts in the denominator, including partial months.
- **Glossary grain:** month, by site, department, manager or pay basis
- **Computation:** `sum(sick_leave_days)` ÷ `count(*)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "sick_days_per_employee_month", "time_from": "2025-01-01", "time_to": "2025-01-31"}`
- **On the glossary fixture:** 0.3750 against 0.375 expected: matches

```sql
SELECT
  SUM(sick_leave_days) / NULLIF(COUNT(*), 0) AS value,
  SUM(sick_leave_days) AS numerator,
  COUNT(*) AS denominator
FROM mart_fct_employee_month
WHERE
  month_start_date = CAST('2025-01-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `sick_days_per_employee_month`; dbt `mart_fct_employee_month`; columns month_start_date, sick_leave_days
- **Corrected** `metrics.sick_days_per_employee_month.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.sick_days_per_employee_month.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `vacation_days_per_employee_year`: Vacation days per employee per year

- **Area** R4 · **unit** days · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** How many working days of vacation a person who has been with us at least a year takes in a year.
- **Glossary formula:** working days of vacation ÷ person-years (employee-months ÷ 12), for people with at least 12 months' tenure
- **Glossary filters:** People with at least 12 months' tenure in that month (tenure_months >= 12), as the benchmark counts days after a year of service. Approved vacation only; sick and unpaid leave are not counted.
- **Glossary grain:** month or year, by site, department or pay basis
- **Computation:** `sum(vacation_leave_days)` ÷ `count(*) / 12.0`
- **Always-on filters:** `tenure_months >= 12`
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "vacation_days_per_employee_year", "time_from": "2025-01-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 2.7692 against 2.7692 expected: matches

```sql
SELECT
  SUM(vacation_leave_days) / NULLIF(COUNT(*) / 12.0, 0) AS value,
  SUM(vacation_leave_days) AS numerator,
  COUNT(*) / 12.0 AS denominator
FROM mart_fct_employee_month
WHERE
  tenure_months >= 12
  AND month_start_date BETWEEN CAST('2025-01-01' AS DATE) AND CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `vacation_days_per_employee_year`; dbt `mart_fct_employee_month`; columns month_start_date, tenure_months, vacation_leave_days
- **Corrected** `metrics.vacation_days_per_employee_year.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.vacation_days_per_employee_year.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `avg_pay_change_pct`: Average pay change

- **Area** R5 · **unit** percent · **origin** glossary · **table** `mart_fct_lifecycle_event` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The average change in yearly base pay that came with an event, as a fraction of the old pay. Filter on the event type to get raises from promotions, transfers or pay reviews.
- **Glossary formula:** average of pay_change_pct over the events selected
- **Glossary filters:** Hires and exits have no pay change and are left out. Usually filtered to one event type (promotion, salary_adjustment or transfer). The salary-increase benchmark is a payroll-wide budget that includes people with no raise. It matches this metric over salary_adjustment events because the generator writes one pay-review event for every person every year, 0% raises included.
- **Glossary grain:** event date, by event type, site or department
- **Computation:** `avg(pay_change_pct)`
- **Always-on filters:** `pay_change_pct is not null`, `event_date >= CAST('2023-01-01' AS DATE)`
- **Time:** `event_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, event_reason, event_type, from_department, from_job, from_site, job_family, job_level, manager, new_job_level, old_job_level, parent_department_name, pay_basis, site, site_kind, tenure_months, to_department, to_job, to_site
- **Dimensions outside the glossary's grain:** city, event_reason, from_department, from_job, from_site, job_family, job_level, manager, new_job_level, old_job_level, parent_department_name, pay_basis, site_kind, tenure_months, to_department, to_job, to_site
- **Worked example:** `{"metric": "avg_pay_change_pct", "time_from": "2025-01-01", "time_to": "2025-02-28", "filters": [{"dimension": "event_type", "op": "eq", "values": ["transfer"]}, {"dimension": "to_department", "op": "eq", "values": ["ai_automation"]}]}`
- **On the glossary fixture:** 0.1100 against 0.11 expected: matches

```sql
SELECT
  AVG(pay_change_pct) AS value,
  COUNT(DISTINCT employee_id) AS group_size
FROM mart_fct_lifecycle_event
WHERE
  NOT pay_change_pct IS NULL
  AND event_date >= CAST('2023-01-01' AS DATE)
  AND event_type = 'transfer'
  AND to_department_id = 'ai_automation'
  AND event_date BETWEEN CAST('2025-01-01' AS DATE) AND CAST('2025-02-28' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `avg_pay_change_pct`; dbt `mart_fct_lifecycle_event`; columns event_date, event_type, pay_change_pct, to_department_id
- **Corrected** `metrics.avg_pay_change_pct.filters`: Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts would understate those years; every other fact starts on 1 January 2023.
- **Corrected** `metrics.avg_pay_change_pct.time.first`: The metric's data starts on 1 January 2023, after the filter above.
- **Corrected** `metrics.avg_pay_change_pct.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above; job attributes are the job after the event: promotions, transfers and pay reviews always have one; exits have none and fall into an empty group; early history settled by the 2023 filter above.

### `promotion_rate`: Promotion rate

- **Area** R5 · **unit** percent · **origin** glossary · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The share of people promoted in the period. Over a year it is the yearly promotion rate. It is one ratio, total promotions over average month-end headcount, not an average of monthly rates.
- **Glossary formula:** promotions in the period ÷ average month-end headcount over the period's months
- **Glossary filters:** The denominator is the same group the filters select.
- **Glossary grain:** month, by site, department or pay basis
- **Computation:** `sum(case when is_promoted_this_month then 1 else 0 end)` ÷ `sum(case when is_active_at_month_end then 1 else 0 end) / count(distinct month_start_date)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Dimensions outside the glossary's grain:** city, current_overtime_streak_weeks, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, site_kind, tenure_months
- **Worked example:** `{"metric": "promotion_rate", "time_from": "2025-01-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 0.1429 against 0.1429 expected: matches

```sql
SELECT
  SUM(CASE WHEN is_promoted_this_month THEN 1 ELSE 0 END) / NULLIF(
    SUM(CASE WHEN is_active_at_month_end THEN 1 ELSE 0 END) / COUNT(DISTINCT month_start_date),
    0
  ) AS value,
  SUM(CASE WHEN is_promoted_this_month THEN 1 ELSE 0 END) AS numerator,
  SUM(CASE WHEN is_active_at_month_end THEN 1 ELSE 0 END) / COUNT(DISTINCT month_start_date) AS denominator
FROM mart_fct_employee_month
WHERE
  month_start_date BETWEEN CAST('2025-01-01' AS DATE) AND CAST('2025-02-01' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `promotion_rate`; dbt `mart_fct_employee_month`; columns is_active_at_month_end, is_promoted_this_month, month_start_date
- **Corrected** `metrics.promotion_rate.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.promotion_rate.flags`: Settled at certification: kept: exactly the glossary's worked example (average month-end headcount over the months in the selection); dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.

### `promotions`: Promotions

- **Area** R5 · **unit** count · **origin** glossary · **table** `mart_fct_lifecycle_event` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The number of promotions in the period, where a promotion is a move to a higher job level in the same department and job family.
- **Glossary formula:** count of lifecycle events of type promotion
- **Glossary filters:** Promotions only; a move to another department is a transfer, even with a higher level.
- **Glossary grain:** event date, by site or department after the event
- **Computation:** `count(*)`
- **Always-on filters:** `event_type = 'promotion'`, `event_date >= CAST('2023-01-01' AS DATE)`
- **Time:** `event_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, event_reason, from_department, from_job, from_site, job_family, job_level, manager, new_job_level, old_job_level, parent_department_name, pay_basis, site, site_kind, tenure_months, to_department, to_job, to_site
- **Dimensions outside the glossary's grain:** city, event_reason, from_department, from_job, from_site, job_family, job_level, manager, new_job_level, old_job_level, parent_department_name, pay_basis, site_kind, tenure_months, to_department, to_job, to_site
- **Worked example:** `{"metric": "promotions", "time_from": "2025-01-01", "time_to": "2025-02-28"}`
- **On the glossary fixture:** 1.0000 against 1 expected: matches

```sql
SELECT
  COALESCE(COUNT(*), 0) AS value
FROM mart_fct_lifecycle_event
WHERE
  event_type = 'promotion'
  AND event_date >= CAST('2023-01-01' AS DATE)
  AND event_date BETWEEN CAST('2025-01-01' AS DATE) AND CAST('2025-02-28' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `promotions`; dbt `mart_fct_lifecycle_event`; columns event_date, event_type
- **Corrected** `metrics.promotions.dimensions`: Dropped event_type: already fixed by the metric's own filter.
- **Corrected** `metrics.promotions.filters`: Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts would understate those years; every other fact starts on 1 January 2023.
- **Corrected** `metrics.promotions.time.first`: The metric's data starts on 1 January 2023, after the filter above.
- **Corrected** `metrics.promotions.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above; job attributes are the job after the event: promotions, transfers and pay reviews always have one; exits have none and fall into an empty group; early history settled by the 2023 filter above.

### `transfers`: Transfers

- **Area** R5 · **unit** count · **origin** glossary · **table** `mart_fct_lifecycle_event` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The number of moves from one department to another in the period, whatever happened to job and pay with them.
- **Glossary formula:** count of lifecycle events of type transfer
- **Glossary filters:** Transfers only; filter on to_department_id or from_department_id for moves into or out of a department.
- **Glossary grain:** event date, by the department or site moved from or to
- **Computation:** `count(*)`
- **Always-on filters:** `event_type = 'transfer'`, `event_date >= CAST('2023-01-01' AS DATE)`
- **Time:** `event_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, event_reason, from_department, from_job, from_site, job_family, job_level, manager, new_job_level, old_job_level, parent_department_name, pay_basis, site, site_kind, tenure_months, to_department, to_job, to_site
- **Dimensions outside the glossary's grain:** city, event_reason, from_job, job_family, job_level, manager, new_job_level, old_job_level, parent_department_name, pay_basis, site_kind, tenure_months, to_job
- **Worked example:** `{"metric": "transfers", "time_from": "2025-01-01", "time_to": "2025-02-28", "filters": [{"dimension": "to_department", "op": "eq", "values": ["ai_automation"]}]}`
- **On the glossary fixture:** 2.0000 against 2 expected: matches

```sql
SELECT
  COALESCE(COUNT(*), 0) AS value
FROM mart_fct_lifecycle_event
WHERE
  event_type = 'transfer'
  AND event_date >= CAST('2023-01-01' AS DATE)
  AND to_department_id = 'ai_automation'
  AND event_date BETWEEN CAST('2025-01-01' AS DATE) AND CAST('2025-02-28' AS DATE)
```

- **Flags:** none
- **Sources:** glossary `transfers`; dbt `mart_fct_lifecycle_event`; columns event_date, event_type, to_department_id
- **Corrected** `metrics.transfers.dimensions`: Dropped event_type: already fixed by the metric's own filter.
- **Corrected** `metrics.transfers.filters`: Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts would understate those years; every other fact starts on 1 January 2023.
- **Corrected** `metrics.transfers.time.first`: The metric's data starts on 1 January 2023, after the filter above.
- **Corrected** `metrics.transfers.flags`: Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above; job attributes are the job after the event: promotions, transfers and pay reviews always have one; exits have none and fall into an empty group; early history settled by the 2023 filter above.

### `sum_budget_usd`: Total budget in US dollars

- **Area** R2 · **unit** usd · **origin** warehouse · **table** `mart_fct_department_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Sum of budget_usd in mart_fct_department_month: Planned pay cost for the month in US dollars, from core_department_budgets; null when finance set no budget.
- **Computation:** `sum(budget_usd)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, department, parent_department_name, site, site_kind
- **Flags:** none
- **Sources:** dbt `mart_fct_department_month`; columns budget_usd, month_start_date
- **Corrected** `metrics.sum_budget_usd.flags`: Settled at certification: kept for certification: the planned pay budget.

### `sum_budget_variance_usd`: Total budget variance in US dollars

- **Area** R2 · **unit** usd · **origin** warehouse · **table** `mart_fct_department_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Sum of budget_variance_usd in mart_fct_department_month: budget_usd minus pay_cost_usd; negative means over budget. Null when there is no budget.
- **Computation:** `sum(budget_variance_usd)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, department, parent_department_name, site, site_kind
- **Flags:** none
- **Sources:** dbt `mart_fct_department_month`; columns budget_variance_usd, month_start_date
- **Corrected** `metrics.sum_budget_variance_usd.flags`: Settled at certification: kept for certification: how far departments were over or under budget.

### `sum_scheduled_hours_employee_month`: Total scheduled hours (employee month)

- **Area** R3 · **unit** hours · **origin** warehouse · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Sum of scheduled_hours in mart_fct_employee_month: Paid hours scheduled in the month.
- **Computation:** `sum(scheduled_hours)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Flags:** none
- **Sources:** dbt `mart_fct_employee_month`; columns month_start_date, scheduled_hours
- **Corrected** `metrics.sum_scheduled_hours_employee_month.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.sum_scheduled_hours_employee_month.flags`: Settled at certification: kept for certification: the hours people were rostered for.

### `leave_day_count`: Leave day count

- **Area** R4 · **unit** count · **origin** warehouse · **table** `mart_fct_leave_day` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The number of rows of mart_fct_leave_day. Leave actually taken, one row per working day of approved leave, so leave can be counted by day, week or month even when a request spans months.
- **Computation:** `count(*)`
- **Always-on filters:** none
- **Time:** `leave_date` by day, 2023-01-03 to 2026-11-30
- **Dimensions:** city, department, leave_type, parent_department_name, pay_basis, site, site_kind
- **Flags:** none
- **Sources:** dbt `mart_fct_leave_day`; columns leave_date
- **Corrected** `metrics.leave_day_count.flags`: Settled at certification: kept for certification: leave days actually taken, by leave type.

### `sum_sick_leave_days`: Total sick leave days

- **Area** R4 · **unit** days · **origin** warehouse · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Sum of sick_leave_days in mart_fct_employee_month: Working days of approved sick leave in the month.
- **Computation:** `sum(sick_leave_days)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Flags:** none
- **Sources:** dbt `mart_fct_employee_month`; columns month_start_date, sick_leave_days
- **Corrected** `metrics.sum_sick_leave_days.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.sum_sick_leave_days.flags`: Settled at certification: kept for certification: sick days in total, by any breakdown.

### `sum_unpaid_leave_days`: Total unpaid leave days

- **Area** R4 · **unit** days · **origin** warehouse · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Sum of unpaid_leave_days in mart_fct_employee_month: Working days of approved unpaid leave in the month.
- **Computation:** `sum(unpaid_leave_days)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Flags:** none
- **Sources:** dbt `mart_fct_employee_month`; columns month_start_date, unpaid_leave_days
- **Corrected** `metrics.sum_unpaid_leave_days.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.sum_unpaid_leave_days.flags`: Settled at certification: kept for certification: unpaid leave days in total.

### `sum_vacation_leave_days`: Total vacation leave days

- **Area** R4 · **unit** days · **origin** warehouse · **table** `mart_fct_employee_month` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** Sum of vacation_leave_days in mart_fct_employee_month: Working days of approved vacation in the month.
- **Computation:** `sum(vacation_leave_days)`
- **Always-on filters:** none
- **Time:** `month_start_date` by month, 2023-01-01 to 2026-11-01
- **Dimensions:** city, current_overtime_streak_weeks, department, job, job_family, job_level, longest_overtime_streak_weeks, manager, months_since_last_promotion, parent_department_name, pay_basis, site, site_kind, tenure_months
- **Flags:** none
- **Sources:** dbt `mart_fct_employee_month`; columns month_start_date, vacation_leave_days
- **Corrected** `metrics.sum_vacation_leave_days.dimensions`: Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- **Corrected** `metrics.sum_vacation_leave_days.flags`: Settled at certification: kept for certification: vacation days in total.

### `lifecycle_event_count`: Lifecycle event count

- **Area** R5 · **unit** count · **origin** warehouse · **table** `mart_fct_lifecycle_event` · **certified by Itay Ofer on 2026-12-04**
- **Definition:** The number of rows of mart_fct_lifecycle_event. Every hire, promotion, salary adjustment, transfer and exit, with the site, department, job level and pay before and after, and for exits whether the person resigned and why.
- **Computation:** `count(*)`
- **Always-on filters:** `event_date >= CAST('2023-01-01' AS DATE)`
- **Time:** `event_date` by day, 2023-01-01 to 2026-11-30
- **Dimensions:** city, department, event_reason, event_type, from_department, from_job, from_site, job_family, job_level, manager, new_job_level, old_job_level, parent_department_name, pay_basis, site, site_kind, tenure_months, to_department, to_job, to_site
- **Flags:** none
- **Sources:** dbt `mart_fct_lifecycle_event`; columns event_date
- **Corrected** `metrics.lifecycle_event_count.filters`: Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts would understate those years; every other fact starts on 1 January 2023.
- **Corrected** `metrics.lifecycle_event_count.time.first`: The metric's data starts on 1 January 2023, after the filter above.
- **Corrected** `metrics.lifecycle_event_count.flags`: Settled at certification: kept for certification: HR events by type (hires, promotions, transfers, pay reviews, exits); job attributes are the job after the event: promotions, transfers and pay reviews always have one; exits have none and fall into an empty group; early history settled by the 2023 filter above.

## Privacy

Every column whose privacy isn't `none`. Personal and contact columns are never read; pay columns only through a certified metric, with groups of fewer than 5 people hidden.

| Table | Column | Privacy | Description |
| --- | --- | --- | --- |
| core_compensation | hourly_rate_usd | pay | Base hourly rate in US dollars, for hourly jobs; null for salaried jobs. |
| core_compensation | annual_salary_usd | pay | Base annual salary in US dollars, for salaried jobs; null for hourly jobs. |
| core_compensation | annualized_pay_usd | pay | Base pay for a full year in US dollars: the annual salary, or the hourly rate times 2,080 hours (40 a week). |
| core_employees | first_name | personal | Given name. |
| core_employees | last_name | personal | Family name. |
| core_employees | birth_date | personal | Date of birth. |
| core_employees | gender | personal | Gender as self-reported: female, male or undisclosed. |
| core_employees | email | contact | Work email address. |
| core_employees | phone_number | contact | Personal phone number. |
| core_employees | home_address | contact | Home postal address on one line. |
| core_lifecycle_events | old_annualized_pay_usd | pay | Yearly base pay just before the event, in US dollars; null for a hire. |
| core_lifecycle_events | new_annualized_pay_usd | pay | Yearly base pay just after the event, in US dollars; null for an exit. |
| mart_fct_employee_month | annualized_pay_usd | pay | Yearly base pay on the last employed day of the month, in US dollars. |
| mart_fct_employee_month | pay_cost_usd | pay | What the person cost in pay this month, in US dollars. For each employed day of the month, the yearly base pay in effect that day (hourly workers: hourly rate times 2,080) divided by 365, so a mid-month raise applies from its date. An unpaid leave day subtracts one working day's pay: the yearly base pay in effect that day divided by 260. Paid leave changes nothing. Hourly workers add each day's overtime hours times the hourly rate in effect that day times 1.5. A day with a missing clock-out adds no overtime pay; its base pay still counts. |
| mart_fct_lifecycle_event | old_annualized_pay_usd | pay | Yearly base pay just before the event, in US dollars; null for a hire. |
| mart_fct_lifecycle_event | new_annualized_pay_usd | pay | Yearly base pay just after the event, in US dollars; null for an exit. |
| mart_fct_lifecycle_event | pay_change_usd | pay | New minus old yearly base pay, in US dollars; null for a hire or an exit. |
| mart_fct_lifecycle_event | pay_change_pct | pay | Pay change as a fraction of the old pay (0.05 is a 5% raise); null for a hire or an exit. |

## Dimensions

| Dimension | Kind | Synonyms | Paths | Values |
| --- | --- | --- | --- | --- |
| city | category | town | mart_fct_department_month: site_id → mart_dim_site.city; mart_fct_employee_day: site_id → mart_dim_site.city; mart_fct_employee_month: site_id → mart_dim_site.city; mart_fct_leave_day: site_id → mart_dim_site.city; mart_fct_lifecycle_event: site_id → mart_dim_site.city | 4 |
| current_overtime_streak_weeks | number | current consecutive overtime weeks, current overtime run in weeks | mart_fct_employee_month: current_overtime_streak_weeks | none listed |
| department | category | team, unit | mart_fct_department_month: department_id; mart_fct_employee_day: department_id; mart_fct_employee_month: department_id; mart_fct_leave_day: department_id; mart_fct_lifecycle_event: department_id | 14 |
| event_reason | category | reason for the change | mart_fct_lifecycle_event: event_reason | 16 |
| event_type | category | kind of change, change type | mart_fct_lifecycle_event: event_type | 5 |
| exit_reason | category | reason for leaving, leaving reason | mart_fct_employee_month: exit_reason | 9 |
| from_department | category | from team, from unit | mart_fct_lifecycle_event: from_department_id | 14 |
| from_job | category | from role, from position | mart_fct_lifecycle_event: from_job_id | 43 |
| from_site | category | from location, from facility | mart_fct_lifecycle_event: from_site_id | 4 |
| job | category | role, position | mart_fct_employee_day: job_id; mart_fct_employee_month: job_id | 43 |
| job_family | category | job group, function | mart_fct_employee_day: job_id → mart_dim_job.job_family; mart_fct_employee_month: job_id → mart_dim_job.job_family; mart_fct_lifecycle_event: to_job_id → mart_dim_job.job_family | 9 |
| job_level | number | grade, seniority level | mart_fct_employee_day: job_id → mart_dim_job.job_level; mart_fct_employee_month: job_level; mart_fct_lifecycle_event: to_job_id → mart_dim_job.job_level | none listed |
| leave_type | category | kind of leave, absence type | mart_fct_employee_day: leave_type_id; mart_fct_leave_day: leave_type_id | 3 |
| longest_overtime_streak_weeks | number | longest consecutive overtime weeks, longest overtime run in weeks | mart_fct_employee_month: longest_overtime_streak_weeks | none listed |
| manager | category | line manager, supervisor, boss | mart_fct_employee_day: manager_employee_id; mart_fct_employee_month: manager_employee_id; mart_fct_lifecycle_event: manager_employee_id | none listed |
| months_since_last_promotion | number | time since promotion, months without promotion | mart_fct_employee_month: months_since_last_promotion | none listed |
| new_job_level | number | new grade, new seniority level | mart_fct_lifecycle_event: new_job_level | none listed |
| old_job_level | number | old grade, old seniority level | mart_fct_lifecycle_event: old_job_level | none listed |
| parent_department_name | category | division name, parent team name | mart_fct_department_month: department_id → mart_dim_department.parent_department_name; mart_fct_employee_day: department_id → mart_dim_department.parent_department_name; mart_fct_employee_month: department_id → mart_dim_department.parent_department_name; mart_fct_leave_day: department_id → mart_dim_department.parent_department_name; mart_fct_lifecycle_event: department_id → mart_dim_department.parent_department_name | 3 |
| pay_basis | category | hourly or salaried, pay type | mart_fct_employee_day: pay_basis; mart_fct_employee_month: pay_basis; mart_fct_leave_day: pay_basis; mart_fct_lifecycle_event: to_job_id → mart_dim_job.pay_basis | 2 |
| shift_planning_method | category | roster method, how shifts were planned | mart_fct_employee_day: shift_planning_method | 2 |
| site | category | location, facility | mart_fct_department_month: site_id; mart_fct_employee_day: site_id; mart_fct_employee_month: site_id; mart_fct_leave_day: site_id; mart_fct_lifecycle_event: site_id | 4 |
| site_kind | category | site type, kind of site | mart_fct_department_month: site_id → mart_dim_site.site_kind; mart_fct_employee_day: site_id → mart_dim_site.site_kind; mart_fct_employee_month: site_id → mart_dim_site.site_kind; mart_fct_leave_day: site_id → mart_dim_site.site_kind; mart_fct_lifecycle_event: site_id → mart_dim_site.site_kind | 3 |
| tenure_months | number | months of service, length of service in months | mart_fct_employee_month: tenure_months; mart_fct_lifecycle_event: tenure_months | none listed |
| to_department | category | to team, to unit | mart_fct_lifecycle_event: to_department_id | 14 |
| to_job | category | to role, to position | mart_fct_lifecycle_event: to_job_id | 43 |
| to_site | category | to location, to facility | mart_fct_lifecycle_event: to_site_id | 4 |

Paths a rule had to pick:

- `job_family`: On mart_fct_lifecycle_event it goes through to_job_id, chosen over from_job_id: mart_fct_lifecycle_event has no job_id. to_job_id: Job just after the event; null for an exit. Rows with no to_job_id fall into the empty group. Check the path.
- `job_level`: On mart_fct_lifecycle_event it goes through to_job_id, chosen over from_job_id: mart_fct_lifecycle_event has no job_id. to_job_id: Job just after the event; null for an exit. Rows with no to_job_id fall into the empty group. Check the path.
- `pay_basis`: On mart_fct_lifecycle_event it goes through to_job_id, chosen over from_job_id: mart_fct_lifecycle_event has no job_id. to_job_id: Job just after the event; null for an exit. Rows with no to_job_id fall into the empty group. Check the path.

## Table notes

- `mart_dim_company_event`: No fact joins to this table. Read it through the ad hoc SQL fallback, for example to explain a change in a metric.
- `mart_dim_date`: Tableau helper `date range (week)` (date range): listed, not mapped.
- `mart_fct_department_month`: Tableau helper `date range (department month)` (date range): listed, not mapped.
- `mart_fct_employee_day`: Tableau helper `data as of` (data as of): listed, not mapped. Tableau helper `date range (day)` (date range): listed, not mapped.
- `mart_fct_employee_month`: Tableau helper `date range (month)` (date range): listed, not mapped. Tableau helper `min_team_size` (min_team_size): listed, not mapped. Tableau band `overtime streak band` groups current_overtime_streak_weeks; mapped to the dimension `current_overtime_streak_weeks`. Tableau band `promotion gap band` groups months_since_last_promotion; mapped to the dimension `months_since_last_promotion`.
- `mart_fct_lifecycle_event`: Its data starts on 2010-03-01, before the other facts' 2023-01-01; every metric on it carries a flag.

## Corrections

73 corrections applied to the draft.

- `metrics.department_month_count` (drop): Not certified by Itay: a technical row count; HR never asks for it.
- `metrics.employee_day_count` (drop): Not certified by Itay: a technical row count; HR never asks for it.
- `metrics.employee_month_count` (drop): Not certified by Itay: a technical row count; headcount is the HR number.
- `metrics.sum_employed_days` (drop): Not certified by Itay: a building block of other metrics, not a number HR asks for.
- `metrics.sum_overtime_hours_department_month` (drop): Not certified by Itay: duplicates the glossary's overtime_hours.
- `metrics.sum_overtime_hours_employee_day` (drop): Not certified by Itay: duplicates the glossary's overtime_hours.
- `metrics.sum_pay_change_usd` (drop): Not certified by Itay: a sum of individual raises in dollars; the glossary's avg_pay_change_pct is the approved pay-change number.
- `metrics.sum_pay_cost_usd` (drop): Not certified by Itay: duplicates the glossary's pay_cost_usd (department-month pay cost).
- `metrics.sum_scheduled_hours_employee_day` (drop): Not certified by Itay: duplicates the employee-month scheduled hours, which is kept.
- `metrics.sum_scheduled_shift_days` (drop): Not certified by Itay: a roster building block, not a number HR asks for.
- `metrics.sum_worked_hours` (drop): Not certified by Itay: duplicates the glossary's worked_hours.
- `metrics.absence_rate_weekly.dimensions` (set): Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- `metrics.avg_span_of_control.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0); manager: a span of control per manager is just that manager's team size, not an average.
- `metrics.avg_weekly_overtime_hours.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.double_punch_rate.dimensions` (set): Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- `metrics.headcount.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.hires.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.illness_absence_rate_weekly.dimensions` (set): Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- `metrics.involuntary_turnover_rate.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.late_arrival_rate.dimensions` (set): Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- `metrics.missing_clock_out_rate.dimensions` (set): Dropped leave_type: the outcome these rates count, not a breakdown of the people rostered.
- `metrics.overtime_hours.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.promotion_rate.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.promotions.dimensions` (set): Dropped event_type: already fixed by the metric's own filter.
- `metrics.sick_days_per_employee_month.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.sum_scheduled_hours_employee_month.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.sum_sick_leave_days.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.sum_unpaid_leave_days.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.sum_vacation_leave_days.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.transfers.dimensions` (set): Dropped event_type: already fixed by the metric's own filter.
- `metrics.turnover_rate.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.vacation_days_per_employee_year.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.voluntary_turnover_rate.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.worked_hours.dimensions` (set): Dropped exit_reason: an outcome of leaving, not a breakdown of the people counted (turnover by exit reason came out near 2.0).
- `metrics.promotions.filters` (set): Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts would understate those years; every other fact starts on 1 January 2023.
- `metrics.promotions.time.first` (set): The metric's data starts on 1 January 2023, after the filter above.
- `metrics.transfers.filters` (set): Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts would understate those years; every other fact starts on 1 January 2023.
- `metrics.transfers.time.first` (set): The metric's data starts on 1 January 2023, after the filter above.
- `metrics.avg_pay_change_pct.filters` (set): Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts would understate those years; every other fact starts on 1 January 2023.
- `metrics.avg_pay_change_pct.time.first` (set): The metric's data starts on 1 January 2023, after the filter above.
- `metrics.lifecycle_event_count.filters` (set): Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts would understate those years; every other fact starts on 1 January 2023.
- `metrics.lifecycle_event_count.time.first` (set): The metric's data starts on 1 January 2023, after the filter above.
- `metrics.absence_rate_weekly.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.avg_pay_change_pct.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above; job attributes are the job after the event: promotions, transfers and pay reviews always have one; exits have none and fall into an empty group; early history settled by the 2023 filter above.
- `metrics.avg_span_of_control.flags` (set): Settled at certification: kept as a snapshot: a span of control is a point-in-time count, like headcount; dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.avg_weekly_overtime_hours.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.budget_used_rate.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.double_punch_rate.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.exits.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.headcount.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.hires.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.illness_absence_rate_weekly.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.involuntary_turnover_rate.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.late_arrival_rate.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.leave_day_count.flags` (set): Settled at certification: kept for certification: leave days actually taken, by leave type.
- `metrics.lifecycle_event_count.flags` (set): Settled at certification: kept for certification: HR events by type (hires, promotions, transfers, pay reviews, exits); job attributes are the job after the event: promotions, transfers and pay reviews always have one; exits have none and fall into an empty group; early history settled by the 2023 filter above.
- `metrics.missing_clock_out_rate.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.overtime_hours.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.pay_cost_usd.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.promotion_rate.flags` (set): Settled at certification: kept: exactly the glossary's worked example (average month-end headcount over the months in the selection); dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.promotions.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above; job attributes are the job after the event: promotions, transfers and pay reviews always have one; exits have none and fall into an empty group; early history settled by the 2023 filter above.
- `metrics.sick_days_per_employee_month.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.sum_budget_usd.flags` (set): Settled at certification: kept for certification: the planned pay budget.
- `metrics.sum_budget_variance_usd.flags` (set): Settled at certification: kept for certification: how far departments were over or under budget.
- `metrics.sum_scheduled_hours_employee_month.flags` (set): Settled at certification: kept for certification: the hours people were rostered for.
- `metrics.sum_sick_leave_days.flags` (set): Settled at certification: kept for certification: sick days in total, by any breakdown.
- `metrics.sum_unpaid_leave_days.flags` (set): Settled at certification: kept for certification: unpaid leave days in total.
- `metrics.sum_vacation_leave_days.flags` (set): Settled at certification: kept for certification: vacation days in total.
- `metrics.transfers.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above; job attributes are the job after the event: promotions, transfers and pay reviews always have one; exits have none and fall into an empty group; early history settled by the 2023 filter above.
- `metrics.turnover_rate.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.vacation_days_per_employee_year.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.voluntary_turnover_rate.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
- `metrics.worked_hours.flags` (set): Settled at certification: dimensions outside the grain kept: they describe the people or events counted (job, tenure, overtime streak, promotion gap, site kind, planner method and the like); outcomes dropped above.
