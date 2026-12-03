# A North hourly worker before and after the AI shift planner

employee_id **3485**. Fictional person; contact details left out.

## In plain words

Laura Thompson was hired on 12 March 2018 and works as a lead fulfilment associate in North picking and packing at North fulfilment centre. Pay started at $15.50 an hour ($32,240 a year) and ended at $56,035 a year, after 9 changes. Laura left on 14 September 2026.

Shifts were planned by hand until 30 June 2024 and by the AI planner from 1 July 2024. In the November-December peak of 2023 Laura averaged 6.5 overtime hours a week, against 7.5 for North's hourly staff. In the peak of 2024, with the planner, it was 4.4 against 4.5.

## How it fits the story

This is the split beat: North's peak overtime falls after the planner goes live on 1 July 2024. For this person the November-December peak should be lower in 2024 than in 2023, as it is for North overall.

## Why this person

An hourly worker at North in every month from January 2023 to December 2025 (36 months). Among them, the one whose November-December overtime peaks are closest to North's (7.5 hours a week in 2023, 4.5 in 2024), so the person is typical of the site; ties go to the lower employee_id.

```sql
select employee_id
from (
  select employee_id, count(*) as months,
    sum(case when month_start_date between date '2023-11-01' and date '2023-12-01'
        then overtime_hours end)
      / (sum(case when month_start_date between date '2023-11-01' and date '2023-12-01'
        then employed_days end) / 7.0) as peak_2023,
    sum(case when month_start_date between date '2024-11-01' and date '2024-12-01'
        then overtime_hours end)
      / (sum(case when month_start_date between date '2024-11-01' and date '2024-12-01'
        then employed_days end) / 7.0) as peak_2024
  from mart_fct_employee_month
  where site_id = 'north' and pay_basis = 'hourly'
    and month_start_date between date '2023-01-01' and date '2025-12-01'
  group by employee_id
) as north_workers
where months = 36
order by abs(peak_2023 - 7.5) + abs(peak_2024 - 4.5), employee_id
limit 1
```

## The tables

### Profile (no contact details)

| employee_id | first_name | last_name | gender | birth_date | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3485 | Laura | Thompson | female | 1997-03-20 | 2018-03-12 | 2026-09-14 | voluntary | personal_reasons |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 3485
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 247 | north_picking | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 1293 | 2018-03-12 | 2020-03-04 |
| 486 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 1293 | 2020-03-05 | 2021-04-08 |
| 692 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 1293 | 2021-04-09 | 2021-10-19 |
| 867 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 4816 | 2021-10-20 | 2023-07-18 |
| 1926 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 5534 | 2023-07-19 | 2023-10-27 |
| 2263 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 5667 | 2023-10-28 | 2024-05-07 |
| 2801 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 5908 | 2024-05-08 | 2025-04-03 |
| 3701 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 6334 | 2025-04-04 | 2026-02-08 |
| 4490 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 6666 | 2026-02-09 | 2026-09-02 |
| 5218 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 6913 | 2026-09-03 | 2026-09-14 |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 3485 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 507 | 15.50 | NULL | 32240.00 | hire | 2018-03-12 | 2019-03-31 |
| 875 | 16.17 | NULL | 33633.60 | merit_increase | 2019-04-01 | 2020-03-04 |
| 1026 | 18.42 | NULL | 38313.60 | promotion | 2020-03-05 | 2021-03-31 |
| 1651 | 18.91 | NULL | 39332.80 | merit_increase | 2021-04-01 | 2021-04-08 |
| 1905 | 20.93 | NULL | 43534.40 | promotion | 2021-04-09 | 2022-03-31 |
| 2326 | 21.92 | NULL | 45593.60 | merit_increase | 2022-04-01 | 2023-03-31 |
| 3321 | 23.50 | NULL | 48880.00 | market_adjustment | 2023-04-01 | 2024-03-31 |
| 4523 | 24.67 | NULL | 51313.60 | merit_increase | 2024-04-01 | 2025-03-31 |
| 5793 | 25.54 | NULL | 53123.20 | merit_increase | 2025-04-01 | 2026-03-31 |
| 6990 | 26.94 | NULL | 56035.20 | market_adjustment | 2026-04-01 | 2026-09-14 |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 3485 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 532 | 2018-03-12 | hire | new_position | NULL | north | north_picking | 1293 | NULL | north_picking | NULL | 1 | NULL | 32240.00 | NULL |
| 933 | 2019-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1293 | north_picking | north_picking | 1 | 1 | 32240.00 | 33633.60 | 0.0432 |
| 1086 | 2020-03-05 | promotion | career_progression | NULL | north | north_picking | 1293 | north_picking | north_picking | 1 | 2 | 33633.60 | 38313.60 | 0.1391 |
| 1255 | 2020-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1293 | north_picking | north_picking | 2 | 2 | 38313.60 | 38313.60 | 0.0000 |
| 1742 | 2021-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1293 | north_picking | north_picking | 2 | 2 | 38313.60 | 39332.80 | 0.0266 |
| 2016 | 2021-04-09 | promotion | career_progression | NULL | north | north_picking | 1293 | north_picking | north_picking | 2 | 3 | 39332.80 | 43534.40 | 0.1068 |
| 2446 | 2022-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 4816 | north_picking | north_picking | 3 | 3 | 43534.40 | 45593.60 | 0.0473 |
| 3584 | 2023-04-01 | salary_adjustment | market_adjustment | NULL | north | north_picking | 4816 | north_picking | north_picking | 3 | 3 | 45593.60 | 48880.00 | 0.0721 |
| 5279 | 2024-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 5667 | north_picking | north_picking | 3 | 3 | 48880.00 | 51313.60 | 0.0498 |
| 7040 | 2025-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 5908 | north_picking | north_picking | 3 | 3 | 51313.60 | 53123.20 | 0.0353 |
| 8694 | 2026-04-01 | salary_adjustment | market_adjustment | NULL | north | north_picking | 6666 | north_picking | north_picking | 3 | 3 | 53123.20 | 56035.20 | 0.0548 |
| 9877 | 2026-09-14 | exit | personal_reasons | true | north | north_picking | 6913 | north_picking | NULL | 3 | NULL | 56035.20 | NULL | NULL |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 3485 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 226 | vacation | 2023-01-04 | 2023-01-05 | 2 | approved |
| 127 | vacation | 2023-01-23 | 2023-01-27 | 5 | approved |
| 187 | vacation | 2023-01-30 | 2023-02-03 | 5 | approved |
| 4975 | vacation | 2024-01-23 | 2024-01-23 | 1 | approved |
| 5410 | vacation | 2024-03-07 | 2024-03-07 | 1 | approved |
| 6133 | sick | 2024-04-08 | 2024-04-11 | 4 | approved |
| 7275 | sick | 2024-07-08 | 2024-07-17 | 8 | approved |
| 7138 | vacation | 2024-07-25 | 2024-07-25 | 1 | approved |
| 7108 | vacation | 2024-08-26 | 2024-08-30 | 5 | approved |
| 8066 | vacation | 2024-10-07 | 2024-10-11 | 5 | approved |
| 8548 | vacation | 2024-11-04 | 2024-11-08 | 5 | rejected |
| 8403 | vacation | 2024-11-19 | 2024-11-21 | 3 | rejected |
| 9352 | unpaid | 2025-01-21 | 2025-01-21 | 1 | approved |
| 9557 | vacation | 2025-03-24 | 2025-03-28 | 5 | approved |
| 12139 | vacation | 2025-08-18 | 2025-08-22 | 5 | approved |
| 12669 | sick | 2025-09-05 | 2025-09-18 | 10 | approved |
| 12900 | sick | 2025-09-23 | 2025-09-26 | 4 | approved |
| 12981 | sick | 2025-10-01 | 2025-10-03 | 3 | approved |
| 12652 | vacation | 2025-10-10 | 2025-10-10 | 1 | approved |
| 12567 | vacation | 2025-11-06 | 2025-11-10 | 3 | approved |
| 14416 | sick | 2026-02-03 | 2026-02-03 | 1 | approved |
| 14273 | vacation | 2026-02-09 | 2026-02-09 | 1 | approved |
| 15222 | vacation | 2026-05-11 | 2026-05-22 | 10 | approved |
| 16125 | unpaid | 2026-06-30 | 2026-06-30 | 1 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 3485 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | north | north_picking | fulfilment_associate_3 | 4816 | 31 | 14 | 112.00 | 115.13 | 3.60 | 0 | 9 | 0 | 0 | 21 | 45593.60 |
| 2023-02-01 | north | north_picking | fulfilment_associate_3 | 4816 | 28 | 18 | 144.00 | 148.32 | 4.65 | 0 | 3 | 0 | 0 | 22 | 45593.60 |
| 2023-03-01 | north | north_picking | fulfilment_associate_3 | 4816 | 31 | 22 | 176.00 | 185.80 | 10.15 | 0 | 0 | 0 | 1 | 23 | 45593.60 |
| 2023-04-01 | north | north_picking | fulfilment_associate_3 | 4816 | 30 | 21 | 168.00 | 176.55 | 9.10 | 0 | 0 | 0 | 1 | 24 | 48880.00 |
| 2023-05-01 | north | north_picking | fulfilment_associate_3 | 4816 | 31 | 21 | 168.00 | 176.99 | 9.35 | 0 | 0 | 0 | 1 | 25 | 48880.00 |
| 2023-06-01 | north | north_picking | fulfilment_associate_3 | 4816 | 30 | 21 | 168.00 | 176.36 | 8.65 | 0 | 0 | 0 | 0 | 26 | 48880.00 |
| 2023-07-01 | north | north_picking | fulfilment_associate_3 | 5534 | 31 | 20 | 160.00 | 165.00 | 6.30 | 0 | 0 | 0 | 1 | 27 | 48880.00 |
| 2023-08-01 | north | north_picking | fulfilment_associate_3 | 5534 | 31 | 22 | 176.00 | 188.75 | 13.00 | 0 | 0 | 0 | 2 | 28 | 48880.00 |
| 2023-09-01 | north | north_picking | fulfilment_associate_3 | 5534 | 30 | 21 | 168.00 | 171.38 | 4.45 | 0 | 0 | 0 | 0 | 29 | 48880.00 |
| 2023-10-01 | north | north_picking | fulfilment_associate_3 | 5667 | 31 | 22 | 176.00 | 160.31 | 1.15 | 0 | 0 | 0 | 0 | 30 | 48880.00 |
| 2023-11-01 | north | north_picking | fulfilment_associate_3 | 5667 | 30 | 20 | 160.00 | 183.40 | 23.40 | 0 | 0 | 0 | 4 | 31 | 48880.00 |
| 2023-12-01 | north | north_picking | fulfilment_associate_3 | 5667 | 31 | 25 | 200.00 | 233.10 | 33.10 | 0 | 0 | 0 | 9 | 32 | 48880.00 |
| 2024-01-01 | north | north_picking | fulfilment_associate_3 | 5667 | 31 | 20 | 160.00 | 151.45 | 0.00 | 0 | 1 | 0 | 0 | 33 | 48880.00 |
| 2024-02-01 | north | north_picking | fulfilment_associate_3 | 5667 | 29 | 19 | 152.00 | 159.53 | 8.10 | 0 | 0 | 0 | 2 | 34 | 48880.00 |
| 2024-03-01 | north | north_picking | fulfilment_associate_3 | 5667 | 31 | 22 | 176.00 | 166.85 | 0.00 | 0 | 1 | 0 | 0 | 35 | 48880.00 |
| 2024-04-01 | north | north_picking | fulfilment_associate_3 | 5667 | 30 | 22 | 176.00 | 151.05 | 0.00 | 4 | 0 | 0 | 0 | 36 | 51313.60 |
| 2024-05-01 | north | north_picking | fulfilment_associate_3 | 5908 | 31 | 21 | 168.00 | 171.53 | 4.25 | 0 | 0 | 0 | 0 | 37 | 51313.60 |
| 2024-06-01 | north | north_picking | fulfilment_associate_3 | 5908 | 30 | 22 | 176.00 | 177.92 | 10.20 | 0 | 0 | 0 | 0 | 38 | 51313.60 |
| 2024-07-01 | north | north_picking | fulfilment_associate_3 | 5908 | 31 | 20 | 160.00 | 124.43 | 12.60 | 8 | 1 | 0 | 0 | 39 | 51313.60 |
| 2024-08-01 | north | north_picking | fulfilment_associate_3 | 5908 | 31 | 18 | 144.00 | 157.35 | 13.90 | 0 | 5 | 0 | 1 | 40 | 51313.60 |
| 2024-09-01 | north | north_picking | fulfilment_associate_3 | 5908 | 30 | 21 | 168.00 | 167.20 | 0.00 | 0 | 0 | 0 | 0 | 41 | 51313.60 |
| 2024-10-01 | north | north_picking | fulfilment_associate_3 | 5908 | 31 | 20 | 160.00 | 167.19 | 7.75 | 0 | 5 | 0 | 0 | 42 | 51313.60 |
| 2024-11-01 | north | north_picking | fulfilment_associate_3 | 5908 | 30 | 21 | 168.00 | 175.15 | 15.35 | 0 | 0 | 0 | 0 | 43 | 51313.60 |
| 2024-12-01 | north | north_picking | fulfilment_associate_3 | 5908 | 31 | 22 | 176.00 | 199.30 | 23.30 | 0 | 0 | 0 | 5 | 44 | 51313.60 |
| 2025-01-01 | north | north_picking | fulfilment_associate_3 | 5908 | 31 | 20 | 160.00 | 170.90 | 11.40 | 0 | 0 | 1 | 1 | 45 | 51313.60 |
| 2025-02-01 | north | north_picking | fulfilment_associate_3 | 5908 | 28 | 21 | 168.00 | 175.70 | 8.75 | 0 | 0 | 0 | 0 | 46 | 51313.60 |
| 2025-03-01 | north | north_picking | fulfilment_associate_3 | 5908 | 31 | 18 | 144.00 | 156.90 | 13.20 | 0 | 5 | 0 | 0 | 47 | 51313.60 |
| 2025-04-01 | north | north_picking | fulfilment_associate_3 | 6334 | 30 | 22 | 176.00 | 189.23 | 13.80 | 0 | 0 | 0 | 2 | 48 | 53123.20 |
| 2025-05-01 | north | north_picking | fulfilment_associate_3 | 6334 | 31 | 21 | 168.00 | 182.72 | 15.05 | 0 | 0 | 0 | 2 | 49 | 53123.20 |
| 2025-06-01 | north | north_picking | fulfilment_associate_3 | 6334 | 30 | 19 | 152.00 | 160.70 | 9.50 | 0 | 0 | 0 | 0 | 50 | 53123.20 |
| 2025-07-01 | north | north_picking | fulfilment_associate_3 | 6334 | 31 | 21 | 168.00 | 176.22 | 8.90 | 0 | 0 | 0 | 0 | 51 | 53123.20 |
| 2025-08-01 | north | north_picking | fulfilment_associate_3 | 6334 | 31 | 19 | 152.00 | 167.13 | 15.85 | 0 | 5 | 0 | 1 | 52 | 53123.20 |
| 2025-09-01 | north | north_picking | fulfilment_associate_3 | 6334 | 30 | 19 | 152.00 | 49.30 | 1.50 | 14 | 0 | 0 | 1 | 53 | 53123.20 |
| 2025-10-01 | north | north_picking | fulfilment_associate_3 | 6334 | 31 | 22 | 176.00 | 165.26 | 13.95 | 3 | 1 | 0 | 0 | 54 | 53123.20 |
| 2025-11-01 | north | north_picking | fulfilment_associate_3 | 6334 | 30 | 17 | 136.00 | 143.88 | 15.90 | 0 | 3 | 0 | 3 | 55 | 53123.20 |
| 2025-12-01 | north | north_picking | fulfilment_associate_3 | 6334 | 31 | 24 | 192.00 | 217.05 | 25.05 | 0 | 0 | 0 | 7 | 56 | 53123.20 |
| 2026-01-01 | north | north_picking | fulfilment_associate_3 | 6334 | 31 | 20 | 160.00 | 168.00 | 8.70 | 0 | 0 | 0 | 0 | 57 | 53123.20 |
| 2026-02-01 | north | north_picking | fulfilment_associate_3 | 6666 | 28 | 18 | 144.00 | 141.69 | 6.95 | 1 | 1 | 0 | 0 | 58 | 53123.20 |
| 2026-03-01 | north | north_picking | fulfilment_associate_3 | 6666 | 31 | 22 | 176.00 | 182.31 | 7.15 | 0 | 0 | 0 | 0 | 59 | 53123.20 |
| 2026-04-01 | north | north_picking | fulfilment_associate_3 | 6666 | 30 | 21 | 168.00 | 183.70 | 16.10 | 0 | 0 | 0 | 1 | 60 | 56035.20 |
| 2026-05-01 | north | north_picking | fulfilment_associate_3 | 6666 | 31 | 14 | 112.00 | 121.26 | 10.25 | 0 | 10 | 0 | 0 | 61 | 56035.20 |
| 2026-06-01 | north | north_picking | fulfilment_associate_3 | 6666 | 30 | 21 | 168.00 | 175.04 | 7.60 | 0 | 0 | 1 | 0 | 62 | 56035.20 |
| 2026-07-01 | north | north_picking | fulfilment_associate_3 | 6666 | 31 | 20 | 160.00 | 158.89 | 0.00 | 0 | 0 | 0 | 0 | 63 | 56035.20 |
| 2026-08-01 | north | north_picking | fulfilment_associate_3 | 6666 | 31 | 23 | 184.00 | 182.54 | 0.00 | 0 | 0 | 0 | 0 | 64 | 56035.20 |
| 2026-09-01 | north | north_picking | fulfilment_associate_3 | 6913 | 14 | 9 | 72.00 | 80.80 | 8.90 | 0 | 0 | 0 | 1 | 65 | 56035.20 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 3485 order by month_start_date
```

### Overtime before and after the planner (average weekly overtime hours)

| period | this_person | north_hourly_average |
| --- | --- | --- |
| Jan-Oct 2023 | 1.62 | 3.76 |
| Nov-Dec 2023 peak, before the planner | 6.48 | 7.50 |
| Jan-Jun 2024, before the planner | 0.87 | 3.63 |
| Aug-Oct 2024, with the planner | 1.65 | 3.99 |
| Nov-Dec 2024 peak, with the planner | 4.44 | 4.50 |
| Jan-Oct 2025, with the planner | 2.58 | 3.40 |
| Nov-Dec 2025 peak, with the planner | 4.70 | 4.40 |

```sql
select p.period, round(sum(case when m.employee_id = 3485 then m.overtime_hours end) / (sum(case when m.employee_id = 3485 then m.employed_days end) / 7.0), 2) as this_person, round(sum(m.overtime_hours) / (sum(m.employed_days) / 7.0), 2) as north_hourly_average from (values ('Jan-Oct 2023', date '2023-01-01', date '2023-10-01'), ('Nov-Dec 2023 peak, before the planner', date '2023-11-01', date '2023-12-01'), ('Jan-Jun 2024, before the planner', date '2024-01-01', date '2024-06-01'), ('Aug-Oct 2024, with the planner', date '2024-08-01', date '2024-10-01'), ('Nov-Dec 2024 peak, with the planner', date '2024-11-01', date '2024-12-01'), ('Jan-Oct 2025, with the planner', date '2025-01-01', date '2025-10-01'), ('Nov-Dec 2025 peak, with the planner', date '2025-11-01', date '2025-12-01')) as p(period, from_month, to_month) join mart_fct_employee_month as m on m.month_start_date between p.from_month and p.to_month and m.site_id = 'north' and m.pay_basis = 'hourly' group by p.period, p.from_month order by p.from_month
```

### Shifts by planning method

| planning_method | shifts | first_shift | last_shift | avg_scheduled_hours |
| --- | --- | --- | --- | --- |
| manual | 373 | 2023-01-03 | 2024-06-30 | 8.00 |
| ai_planner | 533 | 2024-07-01 | 2026-09-14 | 8.00 |

```sql
select planning_method, count(*) as shifts, min(shift_date) as first_shift, max(shift_date) as last_shift, round(avg(scheduled_hours), 2) as avg_scheduled_hours from core_scheduled_shifts where employee_id = 3485 group by planning_method order by first_shift, planning_method
```

### Days 2024-06-24 to 2024-07-07

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-06-24 | north | north_picking | true | manual | 8.00 | 07:58:24 | 16:26:10 | 2 | 7.96 | 0.00 | 0 | false | false | NULL |
| 2024-06-25 | north | north_picking | true | manual | 8.00 | 07:57:29 | 16:26:50 | 2 | 7.99 | 0.00 | 0 | false | false | NULL |
| 2024-06-28 | north | north_picking | true | manual | 8.00 | 07:58:13 | 16:24:43 | 2 | 7.94 | 0.00 | 0 | false | false | NULL |
| 2024-06-29 | north | north_picking | true | manual | 8.00 | 07:58:24 | 16:27:11 | 2 | 7.98 | 0.00 | 0 | false | false | NULL |
| 2024-06-30 | north | north_picking | true | manual | 8.00 | 07:58:53 | 16:28:17 | 2 | 7.99 | 0.00 | 0 | false | false | NULL |
| 2024-07-01 | north | north_picking | true | ai_planner | 8.00 | 07:56:52 | 18:08:52 | 2 | 9.70 | 1.70 | 0 | false | false | NULL |
| 2024-07-02 | north | north_picking | true | ai_planner | 8.00 | 07:53:53 | 18:29:53 | 2 | 10.10 | 2.10 | 0 | false | false | NULL |
| 2024-07-05 | north | north_picking | true | ai_planner | 8.00 | 07:54:44 | 17:03:44 | 2 | 8.65 | 0.65 | 0 | false | false | NULL |
| 2024-07-06 | north | north_picking | true | ai_planner | 8.00 | 07:55:03 | 17:34:03 | 2 | 9.15 | 1.15 | 0 | false | false | NULL |
| 2024-07-07 | north | north_picking | true | ai_planner | 8.00 | 07:58:44 | 18:16:44 | 2 | 9.80 | 1.80 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 3485 and work_date between date '2024-06-24' and date '2024-07-07' order by work_date
```

### Punches 2024-06-24 to 2024-07-07

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 516628 | north | 261479 | N-TC-04 | in | 2024-06-24 07:58:24 | false | false | false |
| 517058 | north | 261479 | N-TC-03 | out | 2024-06-24 16:26:10 | false | false | false |
| 517691 | north | 262019 | N-TC-03 | in | 2024-06-25 07:57:29 | false | false | false |
| 518156 | north | 262019 | N-TC-03 | out | 2024-06-25 16:26:50 | false | false | false |
| 520940 | north | 263670 | N-TC-01 | in | 2024-06-28 07:58:13 | false | false | false |
| 521368 | north | 263670 | N-TC-02 | out | 2024-06-28 16:24:43 | false | false | false |
| 521952 | north | 264178 | N-TC-03 | in | 2024-06-29 07:58:24 | false | false | false |
| 522264 | north | 264178 | N-TC-01 | out | 2024-06-29 16:27:11 | false | false | false |
| 522764 | north | 264579 | N-TC-04 | in | 2024-06-30 07:58:53 | false | false | false |
| 523082 | north | 264579 | N-TC-02 | out | 2024-06-30 16:28:17 | false | false | false |
| 523558 | north | 265000 | N-TC-01 | in | 2024-07-01 07:56:52 | false | false | false |
| 524133 | north | 265000 | N-TC-01 | out | 2024-07-01 18:08:52 | false | false | false |
| 524534 | north | 265536 | N-TC-03 | in | 2024-07-02 07:53:53 | false | false | false |
| 525286 | north | 265536 | N-TC-03 | out | 2024-07-02 18:29:53 | false | false | false |
| 526740 | north | 266642 | N-TC-04 | in | 2024-07-05 07:54:44 | false | false | false |
| 527309 | north | 266642 | N-TC-04 | out | 2024-07-05 17:03:44 | false | false | false |
| 527768 | north | 267154 | N-TC-01 | in | 2024-07-06 07:55:03 | false | false | false |
| 528203 | north | 267154 | N-TC-03 | out | 2024-07-06 17:34:03 | false | false | false |
| 528640 | north | 267549 | N-TC-01 | in | 2024-07-07 07:58:44 | false | false | false |
| 529030 | north | 267549 | N-TC-04 | out | 2024-07-07 18:16:44 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 3485 and work_date between date '2024-06-24' and date '2024-07-07' order by punch_local_at, punch_id
```
