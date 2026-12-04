# A North hourly worker before and after the AI shift planner

employee_id **3731**. Fictional person; contact details left out.

## In plain words

Mohammed Washington was hired on 16 November 2018 and works as a lead fulfilment associate in North picking and packing at North fulfilment centre. Pay started at $16.35 an hour ($34,008 a year) and ended at $51,022 a year, after 9 changes. Mohammed left on 24 July 2026.

Shifts were planned by hand until 30 June 2024 and by the AI planner from 1 July 2024. In the November-December peak of 2023 Mohammed averaged 5.9 overtime hours a week, against 7.5 for North's hourly staff. In the peak of 2024, with the planner, it was 4.2 against 4.5.

## How it fits the story

This is the split beat: after the planner goes live on 1 July 2024 North's overtime falls, in ordinary months and most in the November-December peak. For this person the table below should show lower overtime after 1 July 2024 than before, as it does for North overall.

## Why this person

An hourly worker at North in every month from January 2023 to December 2025 (36 months). Among them, the one whose weekly overtime is closest to North's hourly average in four periods (the November-December peaks of 2023 and 2024, January to June 2024, and August to October 2024), among those whose overtime fell after the planner both in ordinary months and in the peak, as North's did; ties go to the lower employee_id.

```sql
with periods(period, from_month, to_month) as (
  select column1, column2, column3 from values
    ('peak 2023', date '2023-11-01', date '2023-12-01'),
    ('before 2024', date '2024-01-01', date '2024-06-01'),
    ('after 2024', date '2024-08-01', date '2024-10-01'),
    ('peak 2024', date '2024-11-01', date '2024-12-01')
),
north as (
  select p.period,
    sum(m.overtime_hours) / (sum(m.employed_days) / 7.0) as north_average
  from periods as p
  join mart_fct_employee_month as m
    on m.month_start_date between p.from_month and p.to_month
    and m.site_id = 'north' and m.pay_basis = 'hourly'
  group by p.period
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
  select m.employee_id, p.period,
    sum(m.overtime_hours) / (sum(m.employed_days) / 7.0) as person_average
  from workers as w
  join mart_fct_employee_month as m on m.employee_id = w.employee_id
  join periods as p on m.month_start_date between p.from_month and p.to_month
  group by m.employee_id, p.period
)
select person.employee_id
from person
join north on north.period = person.period
group by person.employee_id
having max(case when person.period = 'after 2024' then person.person_average end)
         < max(case when person.period = 'before 2024' then person.person_average end)
   and max(case when person.period = 'peak 2024' then person.person_average end)
         < max(case when person.period = 'peak 2023' then person.person_average end)
order by sum(abs(person.person_average - north.north_average)), person.employee_id
limit 1
```

## The tables

### Profile (no contact details)

| employee_id | first_name | last_name | gender | birth_date | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3731 | Mohammed | Washington | male | 1989-12-13 | 2018-11-16 | 2026-07-24 | voluntary | better_pay |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 3731
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 313 | north_picking | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 1672 | 2018-11-16 | 2022-04-23 |
| 1100 | north_picking | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 5027 | 2022-04-24 | 2022-10-24 |
| 1322 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 5027 | 2022-10-25 | 2023-01-13 |
| 1428 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 5357 | 2023-01-14 | 2023-07-25 |
| 1932 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 5557 | 2023-07-26 | 2024-04-24 |
| 2693 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 5557 | 2024-04-25 | 2024-07-30 |
| 2950 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 6028 | 2024-07-31 | 2026-04-04 |
| 4550 | north_picking | north | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 6735 | 2026-04-05 | 2026-07-24 |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 3731 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 681 | 16.35 | NULL | 34008.00 | hire | 2018-11-16 | 2019-03-31 |
| 895 | 17.08 | NULL | 35526.40 | merit_increase | 2019-04-01 | 2020-03-31 |
| 1201 | 17.69 | NULL | 36795.20 | merit_increase | 2020-04-01 | 2021-03-31 |
| 1649 | 18.25 | NULL | 37960.00 | merit_increase | 2021-04-01 | 2022-03-31 |
| 2266 | 18.66 | NULL | 38812.80 | merit_increase | 2022-04-01 | 2022-10-24 |
| 2844 | 20.02 | NULL | 41641.60 | promotion | 2022-10-25 | 2023-03-31 |
| 3180 | 20.81 | NULL | 43284.80 | merit_increase | 2023-04-01 | 2024-03-31 |
| 4397 | 22.06 | NULL | 45884.80 | market_adjustment | 2024-04-01 | 2024-04-24 |
| 5042 | 23.89 | NULL | 49691.20 | promotion | 2024-04-25 | 2025-03-31 |
| 5644 | 24.53 | NULL | 51022.40 | merit_increase | 2025-04-01 | 2026-07-24 |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 3731 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 717 | 2018-11-16 | hire | new_position | NULL | north | north_picking | 1672 | NULL | north_picking | NULL | 1 | NULL | 34008.00 | NULL |
| 938 | 2019-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1672 | north_picking | north_picking | 1 | 1 | 34008.00 | 35526.40 | 0.0446 |
| 1253 | 2020-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1672 | north_picking | north_picking | 1 | 1 | 35526.40 | 36795.20 | 0.0357 |
| 1723 | 2021-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1672 | north_picking | north_picking | 1 | 1 | 36795.20 | 37960.00 | 0.0317 |
| 2371 | 2022-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1672 | north_picking | north_picking | 1 | 1 | 37960.00 | 38812.80 | 0.0225 |
| 2970 | 2022-10-25 | promotion | career_progression | NULL | north | north_picking | 5027 | north_picking | north_picking | 1 | 2 | 38812.80 | 41641.60 | 0.0729 |
| 3426 | 2023-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 5357 | north_picking | north_picking | 2 | 2 | 41641.60 | 43284.80 | 0.0395 |
| 5123 | 2024-04-01 | salary_adjustment | market_adjustment | NULL | north | north_picking | 5557 | north_picking | north_picking | 2 | 2 | 43284.80 | 45884.80 | 0.0601 |
| 5826 | 2024-04-25 | promotion | career_progression | NULL | north | north_picking | 5557 | north_picking | north_picking | 2 | 3 | 45884.80 | 49691.20 | 0.0830 |
| 6869 | 2025-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 6028 | north_picking | north_picking | 3 | 3 | 49691.20 | 51022.40 | 0.0268 |
| 8521 | 2026-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 6028 | north_picking | north_picking | 3 | 3 | 51022.40 | 51022.40 | 0.0000 |
| 9551 | 2026-07-24 | exit | better_pay | true | north | north_picking | 6735 | north_picking | NULL | 3 | NULL | 51022.40 | NULL | NULL |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 3731 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 650 | vacation | 2023-02-15 | 2023-02-21 | 4 | rejected |
| 1964 | vacation | 2023-07-03 | 2023-07-07 | 4 | approved |
| 2581 | vacation | 2023-07-31 | 2023-08-04 | 5 | approved |
| 3197 | vacation | 2023-10-20 | 2023-10-23 | 2 | approved |
| 4904 | sick | 2024-01-08 | 2024-01-09 | 2 | approved |
| 5691 | vacation | 2024-04-08 | 2024-04-12 | 5 | approved |
| 5805 | vacation | 2024-04-22 | 2024-04-23 | 2 | approved |
| 6624 | unpaid | 2024-05-17 | 2024-05-17 | 1 | approved |
| 7436 | unpaid | 2024-08-08 | 2024-08-09 | 2 | approved |
| 7822 | sick | 2024-08-21 | 2024-08-22 | 2 | approved |
| 7096 | vacation | 2024-09-03 | 2024-09-06 | 4 | approved |
| 7656 | vacation | 2024-10-14 | 2024-10-14 | 1 | approved |
| 8489 | sick | 2024-10-15 | 2024-10-17 | 3 | approved |
| 8460 | vacation | 2024-10-31 | 2024-10-31 | 1 | approved |
| 9184 | vacation | 2025-01-27 | 2025-01-27 | 1 | approved |
| 9967 | vacation | 2025-03-31 | 2025-04-01 | 2 | approved |
| 10777 | vacation | 2025-05-12 | 2025-05-16 | 5 | approved |
| 10600 | vacation | 2025-05-27 | 2025-05-30 | 4 | approved |
| 11841 | vacation | 2025-08-25 | 2025-08-26 | 2 | approved |
| 14003 | vacation | 2026-02-02 | 2026-02-06 | 5 | approved |
| 14794 | vacation | 2026-04-21 | 2026-04-22 | 2 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 3731 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | north | north_picking | fulfilment_associate_2 | 5357 | 31 | 21 | 168.00 | 180.36 | 13.25 | 0 | 0 | 0 | 2 | 3 | 41641.60 |
| 2023-02-01 | north | north_picking | fulfilment_associate_2 | 5357 | 28 | 20 | 160.00 | 164.91 | 5.35 | 0 | 0 | 0 | 0 | 4 | 41641.60 |
| 2023-03-01 | north | north_picking | fulfilment_associate_2 | 5357 | 31 | 23 | 184.00 | 189.60 | 6.00 | 0 | 0 | 0 | 0 | 5 | 41641.60 |
| 2023-04-01 | north | north_picking | fulfilment_associate_2 | 5357 | 30 | 20 | 160.00 | 168.75 | 9.55 | 0 | 0 | 0 | 0 | 6 | 43284.80 |
| 2023-05-01 | north | north_picking | fulfilment_associate_2 | 5357 | 31 | 22 | 176.00 | 175.33 | 0.00 | 0 | 0 | 0 | 0 | 7 | 43284.80 |
| 2023-06-01 | north | north_picking | fulfilment_associate_2 | 5357 | 30 | 21 | 168.00 | 177.25 | 9.55 | 0 | 0 | 0 | 0 | 8 | 43284.80 |
| 2023-07-01 | north | north_picking | fulfilment_associate_2 | 5557 | 31 | 15 | 120.00 | 119.03 | 0.00 | 0 | 5 | 0 | 0 | 9 | 43284.80 |
| 2023-08-01 | north | north_picking | fulfilment_associate_2 | 5557 | 31 | 19 | 152.00 | 147.54 | 4.45 | 0 | 4 | 0 | 0 | 10 | 43284.80 |
| 2023-09-01 | north | north_picking | fulfilment_associate_2 | 5557 | 30 | 21 | 168.00 | 171.50 | 4.85 | 0 | 0 | 0 | 0 | 11 | 43284.80 |
| 2023-10-01 | north | north_picking | fulfilment_associate_2 | 5557 | 31 | 19 | 152.00 | 148.42 | 5.25 | 0 | 2 | 0 | 1 | 12 | 43284.80 |
| 2023-11-01 | north | north_picking | fulfilment_associate_2 | 5557 | 30 | 21 | 168.00 | 192.55 | 24.55 | 0 | 0 | 0 | 5 | 13 | 43284.80 |
| 2023-12-01 | north | north_picking | fulfilment_associate_2 | 5557 | 31 | 25 | 200.00 | 226.99 | 27.15 | 0 | 0 | 0 | 3 | 14 | 43284.80 |
| 2024-01-01 | north | north_picking | fulfilment_associate_2 | 5557 | 31 | 20 | 160.00 | 150.36 | 6.65 | 2 | 0 | 0 | 1 | 15 | 43284.80 |
| 2024-02-01 | north | north_picking | fulfilment_associate_2 | 5557 | 29 | 19 | 152.00 | 162.94 | 11.15 | 0 | 0 | 0 | 1 | 16 | 43284.80 |
| 2024-03-01 | north | north_picking | fulfilment_associate_2 | 5557 | 31 | 23 | 184.00 | 195.80 | 12.75 | 0 | 0 | 0 | 0 | 17 | 43284.80 |
| 2024-04-01 | north | north_picking | fulfilment_associate_3 | 5557 | 30 | 15 | 120.00 | 126.75 | 7.35 | 0 | 7 | 0 | 0 | 0 | 49691.20 |
| 2024-05-01 | north | north_picking | fulfilment_associate_3 | 5557 | 31 | 20 | 160.00 | 170.46 | 11.30 | 0 | 0 | 1 | 1 | 1 | 49691.20 |
| 2024-06-01 | north | north_picking | fulfilment_associate_3 | 5557 | 30 | 22 | 176.00 | 187.50 | 11.80 | 0 | 0 | 0 | 0 | 2 | 49691.20 |
| 2024-07-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 23 | 184.00 | 191.01 | 8.20 | 0 | 0 | 0 | 1 | 3 | 49691.20 |
| 2024-08-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 19 | 152.00 | 127.26 | 0.00 | 2 | 0 | 2 | 0 | 4 | 49691.20 |
| 2024-09-01 | north | north_picking | fulfilment_associate_3 | 6028 | 30 | 19 | 152.00 | 167.56 | 16.00 | 0 | 4 | 0 | 1 | 5 | 49691.20 |
| 2024-10-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 21 | 168.00 | 145.03 | 9.80 | 3 | 2 | 0 | 1 | 6 | 49691.20 |
| 2024-11-01 | north | north_picking | fulfilment_associate_3 | 6028 | 30 | 20 | 160.00 | 177.85 | 18.00 | 0 | 0 | 0 | 3 | 7 | 49691.20 |
| 2024-12-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 25 | 200.00 | 218.75 | 19.00 | 0 | 0 | 0 | 3 | 8 | 49691.20 |
| 2025-01-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 20 | 160.00 | 172.47 | 12.75 | 0 | 1 | 0 | 1 | 9 | 49691.20 |
| 2025-02-01 | north | north_picking | fulfilment_associate_3 | 6028 | 28 | 20 | 160.00 | 184.83 | 24.95 | 0 | 0 | 0 | 5 | 10 | 49691.20 |
| 2025-03-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 21 | 168.00 | 182.33 | 15.25 | 0 | 1 | 0 | 2 | 11 | 49691.20 |
| 2025-04-01 | north | north_picking | fulfilment_associate_3 | 6028 | 30 | 21 | 168.00 | 179.48 | 12.25 | 0 | 1 | 0 | 1 | 12 | 51022.40 |
| 2025-05-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 13 | 104.00 | 103.12 | 0.00 | 0 | 9 | 0 | 0 | 13 | 51022.40 |
| 2025-06-01 | north | north_picking | fulfilment_associate_3 | 6028 | 30 | 20 | 160.00 | 151.32 | 0.00 | 0 | 0 | 0 | 0 | 14 | 51022.40 |
| 2025-07-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 21 | 168.00 | 175.15 | 7.95 | 0 | 0 | 0 | 1 | 15 | 51022.40 |
| 2025-08-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 20 | 160.00 | 167.72 | 8.30 | 0 | 2 | 0 | 0 | 16 | 51022.40 |
| 2025-09-01 | north | north_picking | fulfilment_associate_3 | 6028 | 30 | 21 | 168.00 | 173.47 | 14.25 | 0 | 0 | 0 | 1 | 17 | 51022.40 |
| 2025-10-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 22 | 176.00 | 179.57 | 4.50 | 0 | 0 | 0 | 0 | 18 | 51022.40 |
| 2025-11-01 | north | north_picking | fulfilment_associate_3 | 6028 | 30 | 21 | 168.00 | 180.65 | 20.65 | 0 | 0 | 0 | 5 | 19 | 51022.40 |
| 2025-12-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 22 | 176.00 | 184.47 | 9.15 | 0 | 0 | 0 | 1 | 20 | 51022.40 |
| 2026-01-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 21 | 168.00 | 159.40 | 0.00 | 0 | 0 | 0 | 0 | 21 | 51022.40 |
| 2026-02-01 | north | north_picking | fulfilment_associate_3 | 6028 | 28 | 16 | 128.00 | 140.52 | 12.75 | 0 | 5 | 0 | 1 | 22 | 51022.40 |
| 2026-03-01 | north | north_picking | fulfilment_associate_3 | 6028 | 31 | 21 | 168.00 | 183.22 | 16.05 | 0 | 0 | 0 | 1 | 23 | 51022.40 |
| 2026-04-01 | north | north_picking | fulfilment_associate_3 | 6735 | 30 | 22 | 176.00 | 175.55 | 16.15 | 0 | 2 | 0 | 0 | 24 | 51022.40 |
| 2026-05-01 | north | north_picking | fulfilment_associate_3 | 6735 | 31 | 22 | 176.00 | 188.92 | 21.10 | 0 | 0 | 0 | 1 | 25 | 51022.40 |
| 2026-06-01 | north | north_picking | fulfilment_associate_3 | 6735 | 30 | 20 | 160.00 | 166.65 | 7.90 | 0 | 0 | 0 | 0 | 26 | 51022.40 |
| 2026-07-01 | north | north_picking | fulfilment_associate_3 | 6735 | 24 | 16 | 128.00 | 143.50 | 15.70 | 0 | 0 | 0 | 0 | 26 | 51022.40 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 3731 order by month_start_date
```

### Overtime before and after the planner (average weekly overtime hours)

| period | this_person | north_hourly_average |
| --- | --- | --- |
| Jan-Oct 2023 | 1.34 | 4.05 |
| Nov-Dec 2023 peak, before the planner | 5.93 | 7.50 |
| Jan-Jun 2024, before the planner | 2.35 | 4.03 |
| Aug-Oct 2024, with the planner | 1.96 | 3.51 |
| Nov-Dec 2024 peak, with the planner | 4.25 | 4.50 |
| Jan-Oct 2025, with the planner | 2.31 | 3.23 |
| Nov-Dec 2025 peak, with the planner | 3.42 | 4.40 |

```sql
select p.period, round(sum(case when m.employee_id = 3731 then m.overtime_hours end) / (sum(case when m.employee_id = 3731 then m.employed_days end) / 7.0), 2) as this_person, round(sum(m.overtime_hours) / (sum(m.employed_days) / 7.0), 2) as north_hourly_average from (values ('Jan-Oct 2023', date '2023-01-01', date '2023-10-01'), ('Nov-Dec 2023 peak, before the planner', date '2023-11-01', date '2023-12-01'), ('Jan-Jun 2024, before the planner', date '2024-01-01', date '2024-06-01'), ('Aug-Oct 2024, with the planner', date '2024-08-01', date '2024-10-01'), ('Nov-Dec 2024 peak, with the planner', date '2024-11-01', date '2024-12-01'), ('Jan-Oct 2025, with the planner', date '2025-01-01', date '2025-10-01'), ('Nov-Dec 2025 peak, with the planner', date '2025-11-01', date '2025-12-01')) as p(period, from_month, to_month) join mart_fct_employee_month as m on m.month_start_date between p.from_month and p.to_month and m.site_id = 'north' and m.pay_basis = 'hourly' group by p.period, p.from_month order by p.from_month
```

### Shifts by planning method

| planning_method | shifts | first_shift | last_shift | avg_scheduled_hours |
| --- | --- | --- | --- | --- |
| manual | 366 | 2023-01-03 | 2024-06-30 | 8.00 |
| ai_planner | 507 | 2024-07-01 | 2026-07-24 | 8.00 |

```sql
select planning_method, count(*) as shifts, min(shift_date) as first_shift, max(shift_date) as last_shift, round(avg(scheduled_hours), 2) as avg_scheduled_hours from core_scheduled_shifts where employee_id = 3731 group by planning_method order by first_shift, planning_method
```

### Days 2024-06-24 to 2024-07-07

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-06-24 | north | north_picking | true | manual | 8.00 | 11:55:27 | 20:24:43 | 2 | 7.99 | 0.00 | 0 | false | false | NULL |
| 2024-06-25 | north | north_picking | true | manual | 8.00 | 11:56:12 | 20:23:28 | 2 | 7.95 | 0.00 | 0 | false | false | NULL |
| 2024-06-26 | north | north_picking | true | manual | 8.00 | 11:55:03 | 20:21:14 | 2 | 7.94 | 0.00 | 0 | false | false | NULL |
| 2024-06-29 | north | north_picking | true | manual | 8.00 | 11:54:44 | 20:23:07 | 2 | 7.97 | 0.00 | 0 | false | false | NULL |
| 2024-06-30 | north | north_picking | true | manual | 8.00 | 11:57:18 | 20:26:50 | 2 | 7.99 | 0.00 | 0 | false | false | NULL |
| 2024-07-01 | north | north_picking | true | ai_planner | 8.00 | 11:58:27 | 20:24:53 | 2 | 7.94 | 0.00 | 0 | false | false | NULL |
| 2024-07-02 | north | north_picking | true | ai_planner | 8.00 | 12:09:27 | 20:29:35 | 2 | 7.84 | 0.00 | 9 | false | false | NULL |
| 2024-07-03 | north | north_picking | true | ai_planner | 8.00 | 12:25:37 | 20:30:05 | 2 | 7.57 | 0.00 | 25 | false | false | NULL |
| 2024-07-06 | north | north_picking | true | ai_planner | 8.00 | 11:55:22 | 20:21:51 | 2 | 7.94 | 0.00 | 0 | false | false | NULL |
| 2024-07-07 | north | north_picking | true | ai_planner | 8.00 | 11:57:51 | 20:26:16 | 2 | 7.97 | 0.00 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 3731 and work_date between date '2024-06-24' and date '2024-07-07' order by work_date
```

### Punches 2024-06-24 to 2024-07-07

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 516234 | north | 261228 | N-TC-02 | in | 2024-06-24 11:55:27 | false | false | false |
| 516736 | north | 261228 | N-TC-02 | out | 2024-06-24 20:24:43 | false | false | false |
| 517333 | north | 261769 | N-TC-04 | in | 2024-06-25 11:56:12 | false | false | false |
| 517803 | north | 261769 | N-TC-02 | out | 2024-06-25 20:23:28 | false | false | false |
| 518378 | north | 262314 | N-TC-04 | in | 2024-06-26 11:55:03 | false | false | false |
| 518847 | north | 262314 | N-TC-04 | out | 2024-06-26 20:21:14 | false | false | false |
| 521429 | north | 263898 | N-TC-01 | in | 2024-06-29 11:54:44 | false | false | false |
| 521808 | north | 263898 | N-TC-04 | out | 2024-06-29 20:23:07 | false | false | false |
| 522313 | north | 264313 | N-TC-04 | in | 2024-06-30 11:57:18 | false | false | false |
| 522643 | north | 264313 | N-TC-02 | out | 2024-06-30 20:26:50 | false | false | false |
| 523270 | north | 264738 | N-TC-04 | in | 2024-07-01 11:58:27 | false | false | false |
| 523692 | north | 264738 | N-TC-04 | out | 2024-07-01 20:24:53 | false | false | false |
| 524333 | north | 265269 | N-TC-01 | in | 2024-07-02 12:09:27 | false | false | true |
| 524788 | north | 265269 | N-TC-01 | out | 2024-07-02 20:29:35 | false | false | false |
| 525412 | north | 265806 | N-TC-02 | in | 2024-07-03 12:25:37 | false | false | true |
| 525858 | north | 265806 | N-TC-04 | out | 2024-07-03 20:30:05 | false | false | false |
| 527323 | north | 266857 | N-TC-02 | in | 2024-07-06 11:55:22 | false | false | false |
| 527682 | north | 266857 | N-TC-04 | out | 2024-07-06 20:21:51 | false | false | false |
| 528196 | north | 267272 | N-TC-01 | in | 2024-07-07 11:57:51 | false | false | false |
| 528524 | north | 267272 | N-TC-04 | out | 2024-07-07 20:26:16 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 3731 and work_date between date '2024-06-24' and date '2024-07-07' order by punch_local_at, punch_id
```
