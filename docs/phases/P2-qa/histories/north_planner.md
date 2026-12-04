# A North hourly worker before and after the AI shift planner

employee_id **1767**. Fictional person; contact details left out.

## In plain words

Amelia Wilson was hired on 23 September 2012 and works as a senior fulfilment associate in North picking and packing at North fulfilment centre. Pay started at $12.55 an hour ($26,104 a year) and ended at $49,837 a year, after 14 changes. Amelia is still employed.

Shifts were planned by hand until 30 June 2024 and by the AI planner from 1 July 2024. In the November-December peak of 2023 Amelia averaged 10.2 overtime hours a week, against 7.5 for North's hourly staff. In the peak of 2024, with the planner, it was 4.5 against 4.5.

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
| 1767 | Amelia | Wilson | female | 1968-01-29 | 2012-09-23 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 1767
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 33 | north_picking | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 1123 | 2012-09-23 | 2016-08-15 |
| 127 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 1123 | 2016-08-16 | 2023-10-03 |
| 2291 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 5634 | 2023-10-04 | 2024-01-29 |
| 2554 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 5789 | 2024-01-30 | 2025-01-31 |
| 3537 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 6237 | 2025-02-01 | 2025-04-20 |
| 3803 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 6344 | 2025-04-21 | 2025-07-09 |
| 4102 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 6433 | 2025-07-10 | 2026-06-17 |
| 4981 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 6818 | 2026-06-18 | NULL |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 1767 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 52 | 12.55 | NULL | 26104.00 | hire | 2012-09-23 | 2013-03-31 |
| 82 | 13.19 | NULL | 27435.20 | merit_increase | 2013-04-01 | 2014-03-31 |
| 121 | 13.53 | NULL | 28142.40 | merit_increase | 2014-04-01 | 2015-03-31 |
| 188 | 14.09 | NULL | 29307.20 | merit_increase | 2015-04-01 | 2016-03-31 |
| 256 | 14.63 | NULL | 30430.40 | merit_increase | 2016-04-01 | 2016-08-15 |
| 317 | 16.27 | NULL | 33841.60 | promotion | 2016-08-16 | 2017-03-31 |
| 379 | 16.94 | NULL | 35235.20 | merit_increase | 2017-04-01 | 2018-03-31 |
| 533 | 18.06 | NULL | 37564.80 | market_adjustment | 2018-04-01 | 2020-03-31 |
| 1072 | 18.94 | NULL | 39395.20 | market_adjustment | 2020-04-01 | 2021-03-31 |
| 1534 | 19.39 | NULL | 40331.20 | merit_increase | 2021-04-01 | 2022-03-31 |
| 2212 | 20.58 | NULL | 42806.40 | market_adjustment | 2022-04-01 | 2023-03-31 |
| 3222 | 21.21 | NULL | 44116.80 | merit_increase | 2023-04-01 | 2024-03-31 |
| 4439 | 22.39 | NULL | 46571.20 | market_adjustment | 2024-04-01 | 2025-03-31 |
| 5733 | 23.24 | NULL | 48339.20 | merit_increase | 2025-04-01 | 2026-03-31 |
| 6942 | 23.96 | NULL | 49836.80 | merit_increase | 2026-04-01 | NULL |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 1767 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 54 | 2012-09-23 | hire | new_position | NULL | north | north_picking | 1123 | NULL | north_picking | NULL | 1 | NULL | 26104.00 | NULL |
| 84 | 2013-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1123 | north_picking | north_picking | 1 | 1 | 26104.00 | 27435.20 | 0.0510 |
| 126 | 2014-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1123 | north_picking | north_picking | 1 | 1 | 27435.20 | 28142.40 | 0.0258 |
| 194 | 2015-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1123 | north_picking | north_picking | 1 | 1 | 28142.40 | 29307.20 | 0.0414 |
| 269 | 2016-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1123 | north_picking | north_picking | 1 | 1 | 29307.20 | 30430.40 | 0.0383 |
| 331 | 2016-08-16 | promotion | career_progression | NULL | north | north_picking | 1123 | north_picking | north_picking | 1 | 2 | 30430.40 | 33841.60 | 0.1121 |
| 394 | 2017-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1123 | north_picking | north_picking | 2 | 2 | 33841.60 | 35235.20 | 0.0412 |
| 557 | 2018-04-01 | salary_adjustment | market_adjustment | NULL | north | north_picking | 1123 | north_picking | north_picking | 2 | 2 | 35235.20 | 37564.80 | 0.0661 |
| 791 | 2019-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1123 | north_picking | north_picking | 2 | 2 | 37564.80 | 37564.80 | 0.0000 |
| 1117 | 2020-04-01 | salary_adjustment | market_adjustment | NULL | north | north_picking | 1123 | north_picking | north_picking | 2 | 2 | 37564.80 | 39395.20 | 0.0487 |
| 1600 | 2021-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1123 | north_picking | north_picking | 2 | 2 | 39395.20 | 40331.20 | 0.0238 |
| 2302 | 2022-04-01 | salary_adjustment | market_adjustment | NULL | north | north_picking | 1123 | north_picking | north_picking | 2 | 2 | 40331.20 | 42806.40 | 0.0614 |
| 3452 | 2023-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 1123 | north_picking | north_picking | 2 | 2 | 42806.40 | 44116.80 | 0.0306 |
| 5163 | 2024-04-01 | salary_adjustment | market_adjustment | NULL | north | north_picking | 5789 | north_picking | north_picking | 2 | 2 | 44116.80 | 46571.20 | 0.0556 |
| 6950 | 2025-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 6237 | north_picking | north_picking | 2 | 2 | 46571.20 | 48339.20 | 0.0380 |
| 8627 | 2026-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 6433 | north_picking | north_picking | 2 | 2 | 48339.20 | 49836.80 | 0.0310 |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 1767 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 14 | vacation | 2023-01-13 | 2023-01-13 | 1 | approved |
| 1269 | vacation | 2023-05-03 | 2023-05-08 | 4 | rejected |
| 2540 | vacation | 2023-08-14 | 2023-08-14 | 1 | approved |
| 2867 | vacation | 2023-09-05 | 2023-09-15 | 9 | approved |
| 3288 | vacation | 2023-10-25 | 2023-10-26 | 2 | approved |
| 4467 | sick | 2023-12-11 | 2023-12-12 | 2 | approved |
| 4882 | sick | 2024-01-08 | 2024-01-09 | 2 | approved |
| 4574 | vacation | 2024-02-12 | 2024-02-16 | 5 | approved |
| 5402 | vacation | 2024-03-05 | 2024-03-05 | 1 | approved |
| 5580 | vacation | 2024-03-25 | 2024-03-26 | 2 | approved |
| 6830 | vacation | 2024-06-17 | 2024-06-21 | 4 | approved |
| 9043 | unpaid | 2025-01-08 | 2025-01-09 | 2 | approved |
| 9949 | vacation | 2025-04-07 | 2025-04-07 | 1 | approved |
| 9834 | vacation | 2025-04-14 | 2025-04-18 | 5 | approved |
| 11088 | sick | 2025-05-07 | 2025-05-13 | 5 | approved |
| 12585 | vacation | 2025-09-17 | 2025-09-18 | 2 | approved |
| 12305 | vacation | 2025-09-22 | 2025-09-22 | 1 | approved |
| 12593 | vacation | 2025-10-20 | 2025-10-24 | 5 | approved |
| 16157 | sick | 2026-06-17 | 2026-06-24 | 5 | approved |
| 15959 | vacation | 2026-07-06 | 2026-07-08 | 3 | approved |
| 17511 | vacation | 2026-10-26 | 2026-11-06 | 10 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 1767 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | north | north_picking | fulfilment_associate_2 | 1123 | 31 | 20 | 160.00 | 190.20 | 30.20 | 0 | 1 | 0 | 4 | 77 | 42806.40 |
| 2023-02-01 | north | north_picking | fulfilment_associate_2 | 1123 | 28 | 20 | 160.00 | 188.25 | 28.25 | 0 | 0 | 0 | 8 | 78 | 42806.40 |
| 2023-03-01 | north | north_picking | fulfilment_associate_2 | 1123 | 31 | 23 | 184.00 | 214.65 | 30.65 | 0 | 0 | 0 | 12 | 79 | 42806.40 |
| 2023-04-01 | north | north_picking | fulfilment_associate_2 | 1123 | 30 | 20 | 160.00 | 191.10 | 31.10 | 0 | 0 | 0 | 17 | 80 | 44116.80 |
| 2023-05-01 | north | north_picking | fulfilment_associate_2 | 1123 | 31 | 22 | 176.00 | 212.50 | 36.50 | 0 | 0 | 0 | 21 | 81 | 44116.80 |
| 2023-06-01 | north | north_picking | fulfilment_associate_2 | 1123 | 30 | 21 | 168.00 | 201.85 | 33.85 | 0 | 0 | 0 | 25 | 82 | 44116.80 |
| 2023-07-01 | north | north_picking | fulfilment_associate_2 | 1123 | 31 | 19 | 152.00 | 182.95 | 30.95 | 0 | 0 | 0 | 30 | 83 | 44116.80 |
| 2023-08-01 | north | north_picking | fulfilment_associate_2 | 1123 | 31 | 21 | 168.00 | 199.30 | 31.30 | 0 | 1 | 0 | 34 | 84 | 44116.80 |
| 2023-09-01 | north | north_picking | fulfilment_associate_2 | 1123 | 30 | 14 | 112.00 | 134.40 | 22.40 | 0 | 9 | 0 | 2 | 85 | 44116.80 |
| 2023-10-01 | north | north_picking | fulfilment_associate_2 | 5634 | 31 | 19 | 152.00 | 184.00 | 32.00 | 0 | 2 | 0 | 7 | 86 | 44116.80 |
| 2023-11-01 | north | north_picking | fulfilment_associate_2 | 5634 | 30 | 20 | 160.00 | 199.40 | 39.40 | 0 | 0 | 0 | 11 | 87 | 44116.80 |
| 2023-12-01 | north | north_picking | fulfilment_associate_2 | 5634 | 31 | 25 | 200.00 | 233.35 | 49.35 | 2 | 0 | 0 | 16 | 88 | 44116.80 |
| 2024-01-01 | north | north_picking | fulfilment_associate_2 | 5789 | 31 | 20 | 160.00 | 170.95 | 26.95 | 2 | 0 | 0 | 20 | 89 | 44116.80 |
| 2024-02-01 | north | north_picking | fulfilment_associate_2 | 5789 | 29 | 16 | 128.00 | 151.75 | 23.75 | 0 | 5 | 0 | 24 | 90 | 44116.80 |
| 2024-03-01 | north | north_picking | fulfilment_associate_2 | 5789 | 31 | 20 | 160.00 | 189.40 | 29.40 | 0 | 3 | 0 | 29 | 91 | 44116.80 |
| 2024-04-01 | north | north_picking | fulfilment_associate_2 | 5789 | 30 | 21 | 168.00 | 202.55 | 34.55 | 0 | 0 | 0 | 33 | 92 | 46571.20 |
| 2024-05-01 | north | north_picking | fulfilment_associate_2 | 5789 | 31 | 21 | 168.00 | 205.15 | 37.15 | 0 | 0 | 0 | 37 | 93 | 46571.20 |
| 2024-06-01 | north | north_picking | fulfilment_associate_2 | 5789 | 30 | 19 | 152.00 | 174.90 | 30.90 | 0 | 4 | 0 | 42 | 94 | 46571.20 |
| 2024-07-01 | north | north_picking | fulfilment_associate_2 | 5789 | 31 | 23 | 184.00 | 191.13 | 8.15 | 0 | 0 | 0 | 1 | 95 | 46571.20 |
| 2024-08-01 | north | north_picking | fulfilment_associate_2 | 5789 | 31 | 21 | 168.00 | 174.82 | 7.40 | 0 | 0 | 0 | 0 | 96 | 46571.20 |
| 2024-09-01 | north | north_picking | fulfilment_associate_2 | 5789 | 30 | 21 | 168.00 | 172.84 | 13.20 | 0 | 0 | 0 | 0 | 97 | 46571.20 |
| 2024-10-01 | north | north_picking | fulfilment_associate_2 | 5789 | 31 | 23 | 184.00 | 204.38 | 21.15 | 0 | 0 | 0 | 1 | 98 | 46571.20 |
| 2024-11-01 | north | north_picking | fulfilment_associate_2 | 5789 | 30 | 20 | 160.00 | 174.27 | 14.45 | 0 | 0 | 0 | 0 | 99 | 46571.20 |
| 2024-12-01 | north | north_picking | fulfilment_associate_2 | 5789 | 31 | 24 | 192.00 | 216.55 | 24.55 | 0 | 0 | 0 | 5 | 100 | 46571.20 |
| 2025-01-01 | north | north_picking | fulfilment_associate_2 | 5789 | 31 | 20 | 160.00 | 186.05 | 26.05 | 0 | 0 | 2 | 9 | 101 | 46571.20 |
| 2025-02-01 | north | north_picking | fulfilment_associate_2 | 6237 | 28 | 20 | 160.00 | 192.20 | 32.20 | 0 | 0 | 0 | 13 | 102 | 46571.20 |
| 2025-03-01 | north | north_picking | fulfilment_associate_2 | 6237 | 31 | 22 | 176.00 | 183.74 | 9.35 | 0 | 0 | 0 | 0 | 103 | 46571.20 |
| 2025-04-01 | north | north_picking | fulfilment_associate_2 | 6344 | 30 | 18 | 144.00 | 166.95 | 22.95 | 0 | 6 | 0 | 4 | 104 | 48339.20 |
| 2025-05-01 | north | north_picking | fulfilment_associate_2 | 6344 | 31 | 21 | 168.00 | 161.75 | 25.75 | 5 | 0 | 0 | 8 | 105 | 48339.20 |
| 2025-06-01 | north | north_picking | fulfilment_associate_2 | 6344 | 30 | 20 | 160.00 | 173.88 | 14.75 | 0 | 0 | 0 | 0 | 106 | 48339.20 |
| 2025-07-01 | north | north_picking | fulfilment_associate_2 | 6433 | 31 | 21 | 168.00 | 186.53 | 18.85 | 0 | 0 | 0 | 1 | 107 | 48339.20 |
| 2025-08-01 | north | north_picking | fulfilment_associate_2 | 6433 | 31 | 22 | 176.00 | 206.26 | 30.55 | 0 | 0 | 0 | 1 | 108 | 48339.20 |
| 2025-09-01 | north | north_picking | fulfilment_associate_2 | 6433 | 30 | 19 | 152.00 | 182.64 | 30.65 | 0 | 3 | 0 | 5 | 109 | 48339.20 |
| 2025-10-01 | north | north_picking | fulfilment_associate_2 | 6433 | 31 | 19 | 152.00 | 153.00 | 2.85 | 0 | 5 | 0 | 1 | 110 | 48339.20 |
| 2025-11-01 | north | north_picking | fulfilment_associate_2 | 6433 | 30 | 21 | 168.00 | 187.58 | 19.65 | 0 | 0 | 0 | 4 | 111 | 48339.20 |
| 2025-12-01 | north | north_picking | fulfilment_associate_2 | 6433 | 31 | 22 | 176.00 | 191.02 | 15.30 | 0 | 0 | 0 | 2 | 112 | 48339.20 |
| 2026-01-01 | north | north_picking | fulfilment_associate_2 | 6433 | 31 | 21 | 168.00 | 181.71 | 14.20 | 0 | 0 | 0 | 0 | 113 | 48339.20 |
| 2026-02-01 | north | north_picking | fulfilment_associate_2 | 6433 | 28 | 19 | 152.00 | 173.09 | 21.50 | 0 | 0 | 0 | 0 | 114 | 48339.20 |
| 2026-03-01 | north | north_picking | fulfilment_associate_2 | 6433 | 31 | 21 | 168.00 | 175.90 | 8.50 | 0 | 0 | 0 | 0 | 115 | 48339.20 |
| 2026-04-01 | north | north_picking | fulfilment_associate_2 | 6433 | 30 | 22 | 176.00 | 199.73 | 24.10 | 0 | 0 | 0 | 2 | 116 | 49836.80 |
| 2026-05-01 | north | north_picking | fulfilment_associate_2 | 6433 | 31 | 22 | 176.00 | 196.98 | 21.25 | 0 | 0 | 0 | 3 | 117 | 49836.80 |
| 2026-06-01 | north | north_picking | fulfilment_associate_2 | 6818 | 30 | 20 | 160.00 | 126.74 | 7.00 | 5 | 0 | 0 | 0 | 118 | 49836.80 |
| 2026-07-01 | north | north_picking | fulfilment_associate_2 | 6818 | 31 | 20 | 160.00 | 177.91 | 18.20 | 0 | 3 | 0 | 1 | 119 | 49836.80 |
| 2026-08-01 | north | north_picking | fulfilment_associate_2 | 6818 | 31 | 23 | 184.00 | 202.60 | 18.95 | 0 | 0 | 0 | 1 | 120 | 49836.80 |
| 2026-09-01 | north | north_picking | fulfilment_associate_2 | 6818 | 30 | 20 | 160.00 | 170.24 | 18.85 | 0 | 0 | 0 | 0 | 121 | 49836.80 |
| 2026-10-01 | north | north_picking | fulfilment_associate_2 | 6818 | 31 | 18 | 144.00 | 170.81 | 26.90 | 0 | 5 | 0 | 3 | 122 | 49836.80 |
| 2026-11-01 | north | north_picking | fulfilment_associate_2 | 6818 | 30 | 20 | 160.00 | 172.95 | 20.95 | 0 | 5 | 0 | 4 | 123 | 49836.80 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 1767 order by month_start_date
```

### Overtime before and after the planner (average weekly overtime hours)

| period | this_person | north_hourly_average |
| --- | --- | --- |
| Jan-Oct 2023 | 7.07 | 4.02 |
| Nov-Dec 2023 peak, before the planner | 10.18 | 7.50 |
| Jan-Jun 2024, before the planner | 7.03 | 4.01 |
| Aug-Oct 2024, with the planner | 3.18 | 3.61 |
| Nov-Dec 2024 peak, with the planner | 4.48 | 4.50 |
| Jan-Oct 2025, with the planner | 4.93 | 3.25 |
| Nov-Dec 2025 peak, with the planner | 4.01 | 4.40 |

```sql
select p.period, round(sum(case when m.employee_id = 1767 then m.overtime_hours end) / (sum(case when m.employee_id = 1767 then m.employed_days end) / 7.0), 2) as this_person, round(sum(m.overtime_hours) / (sum(m.employed_days) / 7.0), 2) as north_hourly_average from (values ('Jan-Oct 2023', date '2023-01-01', date '2023-10-01'), ('Nov-Dec 2023 peak, before the planner', date '2023-11-01', date '2023-12-01'), ('Jan-Jun 2024, before the planner', date '2024-01-01', date '2024-06-01'), ('Aug-Oct 2024, with the planner', date '2024-08-01', date '2024-10-01'), ('Nov-Dec 2024 peak, with the planner', date '2024-11-01', date '2024-12-01'), ('Jan-Oct 2025, with the planner', date '2025-01-01', date '2025-10-01'), ('Nov-Dec 2025 peak, with the planner', date '2025-11-01', date '2025-12-01')) as p(period, from_month, to_month) join mart_fct_employee_month as m on m.month_start_date between p.from_month and p.to_month and m.site_id = 'north' and m.pay_basis = 'hourly' group by p.period, p.from_month order by p.from_month
```

### Shifts by planning method

| planning_method | shifts | first_shift | last_shift | avg_scheduled_hours |
| --- | --- | --- | --- | --- |
| manual | 361 | 2023-01-03 | 2024-06-30 | 8.00 |
| ai_planner | 603 | 2024-07-01 | 2026-11-30 | 8.00 |

```sql
select planning_method, count(*) as shifts, min(shift_date) as first_shift, max(shift_date) as last_shift, round(avg(scheduled_hours), 2) as avg_scheduled_hours from core_scheduled_shifts where employee_id = 1767 group by planning_method order by first_shift, planning_method
```

### Days 2024-06-24 to 2024-07-07

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-06-24 | north | north_picking | true | manual | 8.00 | 11:53:17 | 22:59:17 | 2 | 10.60 | 2.60 | 0 | false | false | NULL |
| 2024-06-25 | north | north_picking | true | manual | 8.00 | 11:53:08 | 22:53:08 | 2 | 10.50 | 2.50 | 0 | false | false | NULL |
| 2024-06-26 | north | north_picking | true | manual | 8.00 | 11:55:27 | 21:10:27 | 2 | 8.75 | 0.75 | 0 | false | false | NULL |
| 2024-06-29 | north | north_picking | true | manual | 8.00 | 11:56:25 | 21:38:25 | 2 | 9.20 | 1.20 | 0 | false | false | NULL |
| 2024-06-30 | north | north_picking | true | manual | 8.00 | 11:58:20 | 22:34:20 | 2 | 10.10 | 2.10 | 0 | false | false | NULL |
| 2024-07-01 | north | north_picking | true | ai_planner | 8.00 | 11:53:14 | 20:22:20 | 2 | 7.99 | 0.00 | 0 | false | false | NULL |
| 2024-07-02 | north | north_picking | true | ai_planner | 8.00 | 11:53:15 | 20:23:12 | 2 | 8.00 | 0.00 | 0 | false | false | NULL |
| 2024-07-03 | north | north_picking | true | ai_planner | 8.00 | 12:21:08 | 20:27:38 | 2 | 7.61 | 0.00 | 21 | false | false | NULL |
| 2024-07-06 | north | north_picking | true | ai_planner | 8.00 | 11:57:41 | 20:24:10 | 2 | 7.94 | 0.00 | 0 | false | false | NULL |
| 2024-07-07 | north | north_picking | true | ai_planner | 8.00 | 11:53:23 | 20:21:17 | 2 | 7.97 | 0.00 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 1767 and work_date between date '2024-06-24' and date '2024-07-07' order by work_date
```

### Punches 2024-06-24 to 2024-07-07

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 517096 | north | 261661 | N-TC-02 | in | 2024-06-24 11:53:17 | false | false | false |
| 517792 | north | 261661 | N-TC-03 | out | 2024-06-24 22:59:17 | false | false | false |
| 518169 | north | 262205 | N-TC-02 | in | 2024-06-25 11:53:08 | false | false | false |
| 518853 | north | 262205 | N-TC-01 | out | 2024-06-25 22:53:08 | false | false | false |
| 519277 | north | 262743 | N-TC-04 | in | 2024-06-26 11:55:27 | false | false | false |
| 519828 | north | 262743 | N-TC-02 | out | 2024-06-26 21:10:27 | false | false | false |
| 522434 | north | 264381 | N-TC-03 | in | 2024-06-29 11:56:25 | false | false | false |
| 522847 | north | 264381 | N-TC-02 | out | 2024-06-29 21:38:25 | false | false | false |
| 523324 | north | 264792 | N-TC-03 | in | 2024-06-30 11:58:20 | false | false | false |
| 523746 | north | 264792 | N-TC-03 | out | 2024-06-30 22:34:20 | false | false | false |
| 524130 | north | 265219 | N-TC-03 | in | 2024-07-01 11:53:14 | false | false | false |
| 524672 | north | 265219 | N-TC-01 | out | 2024-07-01 20:22:20 | false | false | false |
| 525185 | north | 265760 | N-TC-02 | in | 2024-07-02 11:53:15 | false | false | false |
| 525726 | north | 265760 | N-TC-04 | out | 2024-07-02 20:23:12 | false | false | false |
| 526379 | north | 266289 | N-TC-01 | in | 2024-07-03 12:21:08 | false | false | true |
| 526807 | north | 266289 | N-TC-04 | out | 2024-07-03 20:27:38 | false | false | false |
| 528329 | north | 267345 | N-TC-03 | in | 2024-07-06 11:57:41 | false | false | false |
| 528659 | north | 267345 | N-TC-03 | out | 2024-07-06 20:24:10 | false | false | false |
| 529067 | north | 267758 | N-TC-04 | in | 2024-07-07 11:53:23 | false | false | false |
| 529487 | north | 267758 | N-TC-01 | out | 2024-07-07 20:21:17 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 1767 and work_date between date '2024-06-24' and date '2024-07-07' order by punch_local_at, punch_id
```
