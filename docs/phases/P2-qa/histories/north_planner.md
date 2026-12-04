# A North hourly worker before and after the AI shift planner

employee_id **3971**. Fictional person; contact details left out.

## In plain words

Thomas Perez was hired on 10 July 2019 and works as a senior fulfilment associate in North picking and packing at North fulfilment centre. Pay started at $16.25 an hour ($33,800 a year) and ended at $47,216 a year, after 8 changes. Thomas is still employed.

Shifts were planned by hand until 30 June 2024 and by the AI planner from 1 July 2024. In the November-December peak of 2023 Thomas averaged 10.5 overtime hours a week, against 7.5 for North's hourly staff; in the 2024 peak, with the planner, 4.5 against 4.5. In ordinary months it fell from 7.4 (January to June 2024) to 3.9 (August to October 2024), against 4.0 and 3.5 for North.

North's hourly average of 4.0 before the planner describes nobody. Of the 125 workers there for all 36 months, 49 were heavy overtime workers (about 7.1 hours a week) and 76 light ones (about 1.5). The planner evened overtime out: the heavy group fell to 4.5 and the light group rose to 2.7 (August to October 2024; 4.1 and 2.4 in January to October 2025). Thomas is in the heavy group.

## How it fits the story

This is the split beat: after the planner goes live on 1 July 2024 North's overtime falls, in ordinary months and most in the November-December peak. For this person the table below should show lower overtime after 1 July 2024 than before, as it does for North overall. The planner also evened overtime out across workers: see the two groups below.

## Why this person

An hourly worker at North in every month from January 2023 to December 2025 (36 months), whose overtime fell after the planner in all three comparisons: August to October 2024 and January to October 2025 against January to June 2024, and the 2024 November-December peak against 2023's. Among them, the one closest to North's hourly average after the planner (the sum of the differences over August to October 2024, January to October 2025 and the 2024 peak), with North's figures computed in the query; ties go to the lower employee_id. Why not closest to North's average before the planner: see the table of the two groups below.

```sql
with periods(period, from_month, to_month) as (
  select column1, column2, column3 from values
    ('peak 2023', date '2023-11-01', date '2023-12-01'),
    ('before 2024', date '2024-01-01', date '2024-06-01'),
    ('after 2024', date '2024-08-01', date '2024-10-01'),
    ('year 2025', date '2025-01-01', date '2025-10-01'),
    ('peak 2024', date '2024-11-01', date '2024-12-01')
),
north as (
  select
    max(case when period = 'after 2024' then avg_hours end) as after_2024,
    max(case when period = 'year 2025' then avg_hours end) as year_2025,
    max(case when period = 'peak 2024' then avg_hours end) as peak_2024
  from (
    select p.period, sum(m.overtime_hours) / (sum(m.employed_days) / 7.0) as avg_hours
    from periods as p
    join mart_fct_employee_month as m
      on m.month_start_date between p.from_month and p.to_month
      and m.site_id = 'north' and m.pay_basis = 'hourly'
    group by p.period
  ) as north_by_period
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
  select employee_id,
    max(case when period = 'peak 2023' then avg_hours end) as peak_2023,
    max(case when period = 'before 2024' then avg_hours end) as before_2024,
    max(case when period = 'after 2024' then avg_hours end) as after_2024,
    max(case when period = 'year 2025' then avg_hours end) as year_2025,
    max(case when period = 'peak 2024' then avg_hours end) as peak_2024
  from (
    select m.employee_id, p.period,
      sum(m.overtime_hours) / (sum(m.employed_days) / 7.0) as avg_hours
    from workers as w
    join mart_fct_employee_month as m on m.employee_id = w.employee_id
    join periods as p on m.month_start_date between p.from_month and p.to_month
    group by m.employee_id, p.period
  ) as by_period
  group by employee_id
)
select person.employee_id
from person
cross join north
where person.after_2024 < person.before_2024
  and person.year_2025 < person.before_2024
  and person.peak_2024 < person.peak_2023
order by abs(person.after_2024 - north.after_2024)
  + abs(person.year_2025 - north.year_2025)
  + abs(person.peak_2024 - north.peak_2024),
  person.employee_id
limit 1
```

## The tables

### Profile (no contact details)

| employee_id | first_name | last_name | gender | birth_date | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3971 | Thomas | Perez | male | 1997-08-30 | 2019-07-10 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 3971
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 397 | north_picking | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 2800 | 2019-07-10 | 2024-01-23 |
| 2412 | north_picking | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 5793 | 2024-01-24 | 2025-01-24 |
| 3417 | north_picking | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 6244 | 2025-01-25 | 2025-04-14 |
| 3620 | north_picking | north | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 6244 | 2025-04-15 | NULL |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 3971 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 940 | 16.25 | NULL | 33800.00 | hire | 2019-07-10 | 2020-03-31 |
| 1250 | 17.30 | NULL | 35984.00 | market_adjustment | 2020-04-01 | 2021-03-31 |
| 1696 | 17.77 | NULL | 36961.60 | merit_increase | 2021-04-01 | 2022-03-31 |
| 2315 | 18.26 | NULL | 37980.80 | merit_increase | 2022-04-01 | 2023-03-31 |
| 3225 | 18.83 | NULL | 39166.40 | merit_increase | 2023-04-01 | 2024-03-31 |
| 4434 | 19.65 | NULL | 40872.00 | merit_increase | 2024-04-01 | 2025-03-31 |
| 5670 | 20.23 | NULL | 42078.40 | merit_increase | 2025-04-01 | 2025-04-14 |
| 6317 | 21.91 | NULL | 45572.80 | promotion | 2025-04-15 | 2026-03-31 |
| 6862 | 22.70 | NULL | 47216.00 | merit_increase | 2026-04-01 | NULL |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 3971 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 984 | 2019-07-10 | hire | new_position | NULL | north | north_picking | 2800 | NULL | north_picking | NULL | 1 | NULL | 33800.00 | NULL |
| 1304 | 2020-04-01 | salary_adjustment | market_adjustment | NULL | north | north_picking | 2800 | north_picking | north_picking | 1 | 1 | 33800.00 | 35984.00 | 0.0646 |
| 1774 | 2021-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 2800 | north_picking | north_picking | 1 | 1 | 35984.00 | 36961.60 | 0.0272 |
| 2422 | 2022-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 2800 | north_picking | north_picking | 1 | 1 | 36961.60 | 37980.80 | 0.0276 |
| 3473 | 2023-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 2800 | north_picking | north_picking | 1 | 1 | 37980.80 | 39166.40 | 0.0312 |
| 5162 | 2024-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 5793 | north_picking | north_picking | 1 | 1 | 39166.40 | 40872.00 | 0.0435 |
| 6899 | 2025-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 6244 | north_picking | north_picking | 1 | 1 | 40872.00 | 42078.40 | 0.0295 |
| 7598 | 2025-04-15 | promotion | career_progression | NULL | north | north_picking | 6244 | north_picking | north_picking | 1 | 2 | 42078.40 | 45572.80 | 0.0830 |
| 8544 | 2026-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 6244 | north_picking | north_picking | 2 | 2 | 45572.80 | 47216.00 | 0.0361 |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 3971 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 413 | vacation | 2023-02-06 | 2023-02-10 | 5 | approved |
| 620 | vacation | 2023-03-23 | 2023-03-23 | 1 | approved |
| 1878 | unpaid | 2023-05-01 | 2023-05-02 | 2 | approved |
| 2138 | vacation | 2023-06-20 | 2023-06-20 | 1 | approved |
| 2954 | vacation | 2023-08-28 | 2023-09-01 | 5 | approved |
| 2955 | vacation | 2023-09-27 | 2023-09-27 | 1 | approved |
| 6266 | sick | 2024-04-17 | 2024-04-17 | 1 | approved |
| 6253 | unpaid | 2024-05-01 | 2024-05-01 | 1 | approved |
| 7097 | vacation | 2024-07-31 | 2024-07-31 | 1 | approved |
| 7052 | vacation | 2024-08-12 | 2024-08-13 | 2 | cancelled |
| 7879 | vacation | 2024-09-23 | 2024-09-27 | 5 | approved |
| 8072 | vacation | 2024-09-30 | 2024-10-04 | 5 | approved |
| 8905 | sick | 2024-12-02 | 2024-12-04 | 3 | approved |
| 9240 | vacation | 2025-02-18 | 2025-02-19 | 2 | approved |
| 10580 | unpaid | 2025-04-28 | 2025-04-28 | 1 | approved |
| 10906 | vacation | 2025-06-05 | 2025-06-09 | 3 | rejected |
| 11520 | sick | 2025-06-13 | 2025-06-20 | 5 | approved |
| 11455 | vacation | 2025-07-28 | 2025-08-08 | 10 | approved |
| 12293 | vacation | 2025-09-10 | 2025-09-10 | 1 | approved |
| 12948 | unpaid | 2025-10-10 | 2025-10-10 | 1 | approved |
| 14194 | unpaid | 2026-02-11 | 2026-02-12 | 2 | approved |
| 14875 | vacation | 2026-05-06 | 2026-05-07 | 2 | approved |
| 16556 | vacation | 2026-08-17 | 2026-08-28 | 10 | approved |
| 17097 | vacation | 2026-10-22 | 2026-10-22 | 1 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 3971 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 22 | 176.00 | 198.30 | 30.30 | 0 | 0 | 0 | 4 | 42 | 37980.80 |
| 2023-02-01 | north | north_picking | fulfilment_associate_1 | 2800 | 28 | 16 | 128.00 | 150.50 | 22.50 | 0 | 5 | 0 | 8 | 43 | 37980.80 |
| 2023-03-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 21 | 168.00 | 196.20 | 28.20 | 0 | 1 | 0 | 12 | 44 | 37980.80 |
| 2023-04-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 21 | 168.00 | 201.35 | 33.35 | 0 | 0 | 0 | 17 | 45 | 39166.40 |
| 2023-05-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 20 | 160.00 | 192.90 | 32.90 | 0 | 0 | 2 | 21 | 46 | 39166.40 |
| 2023-06-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 19 | 152.00 | 181.75 | 29.75 | 0 | 1 | 0 | 25 | 47 | 39166.40 |
| 2023-07-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 21 | 168.00 | 203.55 | 35.55 | 0 | 0 | 0 | 30 | 48 | 39166.40 |
| 2023-08-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 19 | 152.00 | 179.85 | 27.85 | 0 | 4 | 0 | 34 | 49 | 39166.40 |
| 2023-09-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 20 | 160.00 | 192.70 | 32.70 | 0 | 2 | 0 | 38 | 50 | 39166.40 |
| 2023-10-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 21 | 168.00 | 195.00 | 35.00 | 0 | 0 | 0 | 43 | 51 | 39166.40 |
| 2023-11-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 22 | 176.00 | 219.70 | 43.70 | 0 | 0 | 0 | 47 | 52 | 39166.40 |
| 2023-12-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 21 | 168.00 | 216.00 | 48.00 | 0 | 0 | 0 | 52 | 53 | 39166.40 |
| 2024-01-01 | north | north_picking | fulfilment_associate_1 | 5793 | 31 | 20 | 160.00 | 190.70 | 30.70 | 0 | 0 | 0 | 56 | 54 | 39166.40 |
| 2024-02-01 | north | north_picking | fulfilment_associate_1 | 5793 | 29 | 20 | 160.00 | 190.00 | 30.00 | 0 | 0 | 0 | 60 | 55 | 39166.40 |
| 2024-03-01 | north | north_picking | fulfilment_associate_1 | 5793 | 31 | 23 | 184.00 | 217.00 | 33.00 | 0 | 0 | 0 | 65 | 56 | 39166.40 |
| 2024-04-01 | north | north_picking | fulfilment_associate_1 | 5793 | 30 | 20 | 160.00 | 181.90 | 29.90 | 1 | 0 | 0 | 69 | 57 | 40872.00 |
| 2024-05-01 | north | north_picking | fulfilment_associate_1 | 5793 | 31 | 21 | 168.00 | 202.80 | 34.80 | 0 | 0 | 1 | 73 | 58 | 40872.00 |
| 2024-06-01 | north | north_picking | fulfilment_associate_1 | 5793 | 30 | 21 | 168.00 | 202.80 | 34.80 | 0 | 0 | 0 | 78 | 59 | 40872.00 |
| 2024-07-01 | north | north_picking | fulfilment_associate_1 | 5793 | 31 | 20 | 160.00 | 185.22 | 25.35 | 0 | 1 | 0 | 3 | 60 | 40872.00 |
| 2024-08-01 | north | north_picking | fulfilment_associate_1 | 5793 | 31 | 22 | 176.00 | 188.67 | 13.20 | 0 | 0 | 0 | 1 | 61 | 40872.00 |
| 2024-09-01 | north | north_picking | fulfilment_associate_1 | 5793 | 30 | 17 | 136.00 | 150.38 | 15.05 | 0 | 6 | 0 | 0 | 62 | 40872.00 |
| 2024-10-01 | north | north_picking | fulfilment_associate_1 | 5793 | 31 | 19 | 152.00 | 174.31 | 22.50 | 0 | 4 | 0 | 2 | 63 | 40872.00 |
| 2024-11-01 | north | north_picking | fulfilment_associate_1 | 5793 | 30 | 22 | 176.00 | 191.25 | 23.25 | 0 | 0 | 0 | 6 | 64 | 40872.00 |
| 2024-12-01 | north | north_picking | fulfilment_associate_1 | 5793 | 31 | 23 | 184.00 | 191.81 | 16.00 | 3 | 0 | 0 | 2 | 65 | 40872.00 |
| 2025-01-01 | north | north_picking | fulfilment_associate_1 | 6244 | 31 | 21 | 168.00 | 176.14 | 8.50 | 0 | 0 | 0 | 0 | 66 | 40872.00 |
| 2025-02-01 | north | north_picking | fulfilment_associate_1 | 6244 | 28 | 17 | 136.00 | 131.31 | 11.50 | 0 | 2 | 0 | 1 | 67 | 40872.00 |
| 2025-03-01 | north | north_picking | fulfilment_associate_1 | 6244 | 31 | 23 | 184.00 | 173.03 | 6.35 | 0 | 0 | 0 | 0 | 68 | 40872.00 |
| 2025-04-01 | north | north_picking | fulfilment_associate_2 | 6244 | 30 | 21 | 168.00 | 176.70 | 9.55 | 0 | 0 | 1 | 0 | 0 | 45572.80 |
| 2025-05-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 21 | 168.00 | 176.63 | 9.40 | 0 | 0 | 0 | 0 | 1 | 45572.80 |
| 2025-06-01 | north | north_picking | fulfilment_associate_2 | 6244 | 30 | 19 | 152.00 | 149.87 | 21.90 | 5 | 0 | 0 | 2 | 2 | 45572.80 |
| 2025-07-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 18 | 144.00 | 147.35 | 11.60 | 0 | 4 | 0 | 0 | 3 | 45572.80 |
| 2025-08-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 15 | 120.00 | 146.10 | 26.10 | 0 | 6 | 0 | 3 | 4 | 45572.80 |
| 2025-09-01 | north | north_picking | fulfilment_associate_2 | 6244 | 30 | 21 | 168.00 | 193.02 | 25.25 | 0 | 1 | 0 | 3 | 5 | 45572.80 |
| 2025-10-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 21 | 168.00 | 176.11 | 16.80 | 0 | 0 | 1 | 0 | 6 | 45572.80 |
| 2025-11-01 | north | north_picking | fulfilment_associate_2 | 6244 | 30 | 22 | 176.00 | 188.76 | 20.80 | 0 | 0 | 0 | 4 | 7 | 45572.80 |
| 2025-12-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 24 | 192.00 | 216.70 | 24.70 | 0 | 0 | 0 | 8 | 8 | 45572.80 |
| 2026-01-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 21 | 168.00 | 186.45 | 18.75 | 0 | 0 | 0 | 0 | 9 | 45572.80 |
| 2026-02-01 | north | north_picking | fulfilment_associate_2 | 6244 | 28 | 18 | 144.00 | 160.89 | 17.45 | 0 | 0 | 2 | 3 | 10 | 45572.80 |
| 2026-03-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 21 | 168.00 | 183.79 | 16.15 | 0 | 0 | 0 | 1 | 11 | 45572.80 |
| 2026-04-01 | north | north_picking | fulfilment_associate_2 | 6244 | 30 | 22 | 176.00 | 203.09 | 27.25 | 0 | 0 | 0 | 0 | 12 | 47216.00 |
| 2026-05-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 20 | 160.00 | 191.80 | 31.80 | 0 | 2 | 0 | 5 | 13 | 47216.00 |
| 2026-06-01 | north | north_picking | fulfilment_associate_2 | 6244 | 30 | 19 | 152.00 | 168.14 | 16.45 | 0 | 0 | 0 | 1 | 14 | 47216.00 |
| 2026-07-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 22 | 176.00 | 186.58 | 19.05 | 0 | 0 | 0 | 0 | 15 | 47216.00 |
| 2026-08-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 14 | 112.00 | 122.97 | 11.60 | 0 | 10 | 0 | 1 | 16 | 47216.00 |
| 2026-09-01 | north | north_picking | fulfilment_associate_2 | 6244 | 30 | 19 | 152.00 | 173.58 | 21.75 | 0 | 0 | 0 | 3 | 17 | 47216.00 |
| 2026-10-01 | north | north_picking | fulfilment_associate_2 | 6244 | 31 | 22 | 176.00 | 195.47 | 20.15 | 0 | 1 | 0 | 2 | 18 | 47216.00 |
| 2026-11-01 | north | north_picking | fulfilment_associate_2 | 6244 | 30 | 20 | 160.00 | 180.80 | 20.80 | 0 | 0 | 0 | 7 | 19 | 47216.00 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 3971 order by month_start_date
```

### Overtime before and after the planner (average weekly overtime hours)

| period | this_person | north_hourly_average |
| --- | --- | --- |
| Jan-Oct 2023 | 7.09 | 4.05 |
| Nov-Dec 2023 peak, before the planner | 10.52 | 7.50 |
| Jan-Jun 2024, before the planner | 7.43 | 4.03 |
| Aug-Oct 2024, with the planner | 3.86 | 3.51 |
| Nov-Dec 2024 peak, with the planner | 4.50 | 4.50 |
| Jan-Oct 2025, with the planner | 3.38 | 3.23 |
| Nov-Dec 2025 peak, with the planner | 5.22 | 4.40 |

```sql
select p.period, round(sum(case when m.employee_id = 3971 then m.overtime_hours end) / (sum(case when m.employee_id = 3971 then m.employed_days end) / 7.0), 2) as this_person, round(sum(m.overtime_hours) / (sum(m.employed_days) / 7.0), 2) as north_hourly_average from (values ('Jan-Oct 2023', date '2023-01-01', date '2023-10-01'), ('Nov-Dec 2023 peak, before the planner', date '2023-11-01', date '2023-12-01'), ('Jan-Jun 2024, before the planner', date '2024-01-01', date '2024-06-01'), ('Aug-Oct 2024, with the planner', date '2024-08-01', date '2024-10-01'), ('Nov-Dec 2024 peak, with the planner', date '2024-11-01', date '2024-12-01'), ('Jan-Oct 2025, with the planner', date '2025-01-01', date '2025-10-01'), ('Nov-Dec 2025 peak, with the planner', date '2025-11-01', date '2025-12-01')) as p(period, from_month, to_month) join mart_fct_employee_month as m on m.month_start_date between p.from_month and p.to_month and m.site_id = 'north' and m.pay_basis = 'hourly' group by p.period, p.from_month order by p.from_month
```

### Two groups of North workers (present all 36 months, January 2023 to December 2025)

| overtime_group | workers | jan_jun_2024 | aug_oct_2024 | jan_oct_2025 |
| --- | --- | --- | --- | --- |
| heavy | 49 | 7.14 | 4.45 | 4.11 |
| light | 76 | 1.49 | 2.66 | 2.42 |

```sql
with workers as (select employee_id from mart_fct_employee_month where site_id = 'north' and pay_basis = 'hourly' and month_start_date between date '2023-01-01' and date '2025-12-01' group by employee_id having count(*) = 36), person as (select m.employee_id, sum(case when m.month_start_date between date '2024-01-01' and date '2024-06-01' then m.overtime_hours end) / (sum(case when m.month_start_date between date '2024-01-01' and date '2024-06-01' then m.employed_days end) / 7.0) as before_2024, sum(case when m.month_start_date between date '2024-08-01' and date '2024-10-01' then m.overtime_hours end) / (sum(case when m.month_start_date between date '2024-08-01' and date '2024-10-01' then m.employed_days end) / 7.0) as after_2024, sum(case when m.month_start_date between date '2025-01-01' and date '2025-10-01' then m.overtime_hours end) / (sum(case when m.month_start_date between date '2025-01-01' and date '2025-10-01' then m.employed_days end) / 7.0) as year_2025 from workers as w join mart_fct_employee_month as m on m.employee_id = w.employee_id group by m.employee_id), north as (select sum(overtime_hours) / (sum(employed_days) / 7.0) as before_2024 from mart_fct_employee_month where site_id = 'north' and pay_basis = 'hourly' and month_start_date between date '2024-01-01' and date '2024-06-01') select case when person.before_2024 > north.before_2024 then 'heavy' else 'light' end as overtime_group, count(*) as workers, round(avg(person.before_2024), 2) as jan_jun_2024, round(avg(person.after_2024), 2) as aug_oct_2024, round(avg(person.year_2025), 2) as jan_oct_2025 from person cross join north group by 1 order by 1
```

### Shifts by planning method

| planning_method | shifts | first_shift | last_shift | avg_scheduled_hours |
| --- | --- | --- | --- | --- |
| manual | 368 | 2023-01-01 | 2024-06-30 | 8.00 |
| ai_planner | 584 | 2024-07-01 | 2026-11-30 | 8.00 |

```sql
select planning_method, count(*) as shifts, min(shift_date) as first_shift, max(shift_date) as last_shift, round(avg(scheduled_hours), 2) as avg_scheduled_hours from core_scheduled_shifts where employee_id = 3971 group by planning_method order by first_shift, planning_method
```

### Days 2024-06-24 to 2024-07-07

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-06-24 | north | north_picking | true | manual | 8.00 | 05:54:41 | 16:30:41 | 2 | 10.10 | 2.10 | 0 | false | false | NULL |
| 2024-06-25 | north | north_picking | true | manual | 8.00 | 05:53:07 | 16:44:07 | 2 | 10.35 | 2.35 | 0 | false | false | NULL |
| 2024-06-26 | north | north_picking | true | manual | 8.00 | 05:53:33 | 15:47:33 | 2 | 9.40 | 1.40 | 0 | false | false | NULL |
| 2024-06-27 | north | north_picking | true | manual | 8.00 | 05:56:10 | 15:47:10 | 2 | 9.35 | 1.35 | 0 | false | false | NULL |
| 2024-06-30 | north | north_picking | true | manual | 8.00 | 05:55:45 | 15:52:45 | 2 | 9.45 | 1.45 | 0 | false | false | NULL |
| 2024-07-01 | north | north_picking | true | ai_planner | 8.00 | 05:57:03 | 14:26:14 | 2 | 7.99 | 0.00 | 0 | false | false | NULL |
| 2024-07-02 | north | north_picking | true | ai_planner | 8.00 | 05:54:01 | 14:22:26 | 2 | 7.97 | 0.00 | 0 | false | false | NULL |
| 2024-07-03 | north | north_picking | true | ai_planner | 8.00 | 05:53:00 | 14:20:33 | 2 | 7.96 | 0.00 | 0 | false | false | NULL |
| 2024-07-07 | north | north_picking | true | ai_planner | 8.00 | 05:56:05 | 14:22:48 | 2 | 7.95 | 0.00 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 3971 and work_date between date '2024-06-24' and date '2024-07-07' order by work_date
```

### Punches 2024-06-24 to 2024-07-07

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 515850 | north | 261246 | N-TC-02 | in | 2024-06-24 05:54:41 | false | false | false |
| 516565 | north | 261246 | N-TC-01 | out | 2024-06-24 16:30:41 | false | false | false |
| 516877 | north | 261790 | N-TC-01 | in | 2024-06-25 05:53:07 | false | false | false |
| 517647 | north | 261790 | N-TC-02 | out | 2024-06-25 16:44:07 | false | false | false |
| 517961 | north | 262338 | N-TC-02 | in | 2024-06-26 05:53:33 | false | false | false |
| 518583 | north | 262338 | N-TC-02 | out | 2024-06-26 15:47:33 | false | false | false |
| 519078 | north | 262866 | N-TC-02 | in | 2024-06-27 05:56:10 | false | false | false |
| 519646 | north | 262866 | N-TC-01 | out | 2024-06-27 15:47:10 | false | false | false |
| 521992 | north | 264328 | N-TC-02 | in | 2024-06-30 05:55:45 | false | false | false |
| 522453 | north | 264328 | N-TC-02 | out | 2024-06-30 15:52:45 | false | false | false |
| 522840 | north | 264754 | N-TC-01 | in | 2024-07-01 05:57:03 | false | false | false |
| 523322 | north | 264754 | N-TC-01 | out | 2024-07-01 14:26:14 | false | false | false |
| 523835 | north | 265289 | N-TC-04 | in | 2024-07-02 05:54:01 | false | false | false |
| 524355 | north | 265289 | N-TC-03 | out | 2024-07-02 14:22:26 | false | false | false |
| 524878 | north | 265830 | N-TC-01 | in | 2024-07-03 05:53:00 | false | false | false |
| 525416 | north | 265830 | N-TC-01 | out | 2024-07-03 14:20:33 | false | false | false |
| 527885 | north | 267286 | N-TC-02 | in | 2024-07-07 05:56:05 | false | false | false |
| 528238 | north | 267286 | N-TC-03 | out | 2024-07-07 14:22:48 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 3971 and work_date between date '2024-06-24' and date '2024-07-07' order by punch_local_at, punch_id
```
