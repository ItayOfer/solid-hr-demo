# A North hourly worker before and after the AI shift planner

employee_id **3971**. Fictional person; contact details left out.

## In plain words

Thomas Perez was hired on 10 July 2019 and works as a fulfilment associate in North receiving at North fulfilment centre. Pay started at $16.25 an hour ($33,800 a year) and ended at $44,470 a year, after 7 changes. Thomas is still employed.

Shifts were planned by hand until 30 June 2024 and by the AI planner from 1 July 2024. In the November-December peak of 2023 Thomas averaged 9.0 overtime hours a week, against 7.5 for North's hourly staff; in the 2024 peak, with the planner, 4.4 against 4.5. In ordinary months it fell from 6.2 (January to June 2024) to 3.8 (August to October 2024), against 4.0 and 3.5 for North.

North's hourly average of 4.0 before the planner describes nobody. Of the 110 workers there for all 36 months, 50 were heavy overtime workers (about 6.7 hours a week) and 60 light ones (about 1.3). The planner evened overtime out: the heavy group fell to 4.5 and the light group rose to 2.8 (August to October 2024; 4.0 and 2.5 in January to October 2025). Thomas is in the heavy group.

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
| 397 | north_picking | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 2800 | 2019-07-10 | 2026-04-19 |
| 4677 | north_receiving | north | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 6753 | 2026-04-20 | NULL |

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
| 3229 | 19.01 | NULL | 39540.80 | merit_increase | 2023-04-01 | 2024-03-31 |
| 4437 | 19.80 | NULL | 41184.00 | merit_increase | 2024-04-01 | 2025-03-31 |
| 5680 | 20.64 | NULL | 42931.20 | merit_increase | 2025-04-01 | 2026-03-31 |
| 6861 | 21.38 | NULL | 44470.40 | merit_increase | 2026-04-01 | NULL |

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
| 3475 | 2023-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 2800 | north_picking | north_picking | 1 | 1 | 37980.80 | 39540.80 | 0.0411 |
| 5172 | 2024-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 2800 | north_picking | north_picking | 1 | 1 | 39540.80 | 41184.00 | 0.0416 |
| 6914 | 2025-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 2800 | north_picking | north_picking | 1 | 1 | 41184.00 | 42931.20 | 0.0424 |
| 8555 | 2026-04-01 | salary_adjustment | merit_increase | NULL | north | north_picking | 2800 | north_picking | north_picking | 1 | 1 | 42931.20 | 44470.40 | 0.0359 |
| 9312 | 2026-04-20 | transfer | internal_move | NULL | north | north_receiving | 2800 | north_picking | north_receiving | 1 | 1 | 44470.40 | 44470.40 | 0.0000 |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 3971 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 673 | vacation | 2023-02-16 | 2023-02-16 | 1 | approved |
| 830 | vacation | 2023-02-27 | 2023-03-03 | 5 | approved |
| 2108 | sick | 2023-05-15 | 2023-05-17 | 3 | approved |
| 2802 | sick | 2023-07-13 | 2023-07-13 | 1 | approved |
| 2852 | unpaid | 2023-07-28 | 2023-07-28 | 1 | approved |
| 3907 | vacation | 2023-11-06 | 2023-11-09 | 4 | approved |
| 4175 | unpaid | 2023-11-20 | 2023-11-21 | 2 | approved |
| 4488 | vacation | 2024-01-22 | 2024-01-26 | 5 | approved |
| 5355 | vacation | 2024-03-04 | 2024-03-05 | 2 | approved |
| 6110 | sick | 2024-04-08 | 2024-04-11 | 4 | approved |
| 6322 | sick | 2024-04-23 | 2024-04-25 | 3 | approved |
| 6616 | sick | 2024-05-13 | 2024-05-17 | 5 | approved |
| 6588 | vacation | 2024-06-10 | 2024-06-10 | 1 | approved |
| 6546 | vacation | 2024-07-15 | 2024-07-19 | 5 | approved |
| 9070 | sick | 2024-12-17 | 2024-12-20 | 4 | approved |
| 8795 | vacation | 2025-01-06 | 2025-01-06 | 1 | approved |
| 9836 | vacation | 2025-03-03 | 2025-03-07 | 5 | approved |
| 10387 | sick | 2025-03-18 | 2025-03-19 | 2 | approved |
| 10798 | sick | 2025-04-15 | 2025-04-17 | 3 | approved |
| 10242 | vacation | 2025-05-08 | 2025-05-12 | 3 | rejected |
| 10950 | vacation | 2025-05-16 | 2025-05-19 | 2 | approved |
| 11916 | vacation | 2025-07-28 | 2025-07-29 | 2 | approved |
| 12088 | vacation | 2025-08-04 | 2025-08-08 | 5 | approved |
| 12468 | sick | 2025-08-21 | 2025-08-21 | 1 | approved |
| 14275 | sick | 2026-01-21 | 2026-01-26 | 4 | approved |
| 13950 | vacation | 2026-03-04 | 2026-03-04 | 1 | approved |
| 14599 | vacation | 2026-03-09 | 2026-03-09 | 1 | approved |
| 15542 | vacation | 2026-06-01 | 2026-06-01 | 1 | approved |
| 15904 | unpaid | 2026-06-11 | 2026-06-11 | 1 | approved |
| 16683 | sick | 2026-08-03 | 2026-08-03 | 1 | approved |
| 16886 | vacation | 2026-10-26 | 2026-11-06 | 10 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 3971 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 22 | 176.00 | 207.90 | 31.90 | 0 | 0 | 0 | 4 | 42 | 37980.80 |
| 2023-02-01 | north | north_picking | fulfilment_associate_1 | 2800 | 28 | 17 | 136.00 | 160.20 | 24.20 | 0 | 3 | 0 | 8 | 43 | 37980.80 |
| 2023-03-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 20 | 160.00 | 187.30 | 27.30 | 0 | 3 | 0 | 12 | 44 | 37980.80 |
| 2023-04-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 21 | 168.00 | 200.35 | 32.35 | 0 | 0 | 0 | 17 | 45 | 39540.80 |
| 2023-05-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 22 | 176.00 | 181.15 | 29.15 | 3 | 0 | 0 | 21 | 46 | 39540.80 |
| 2023-06-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 20 | 160.00 | 190.65 | 30.65 | 0 | 0 | 0 | 25 | 47 | 39540.80 |
| 2023-07-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 20 | 160.00 | 183.15 | 31.15 | 1 | 0 | 1 | 30 | 48 | 39540.80 |
| 2023-08-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 22 | 176.00 | 206.75 | 30.75 | 0 | 0 | 0 | 34 | 49 | 39540.80 |
| 2023-09-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 21 | 168.00 | 200.85 | 32.85 | 0 | 0 | 0 | 38 | 50 | 39540.80 |
| 2023-10-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 21 | 168.00 | 203.00 | 35.00 | 0 | 0 | 0 | 43 | 51 | 39540.80 |
| 2023-11-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 18 | 144.00 | 169.50 | 33.50 | 0 | 4 | 2 | 47 | 52 | 39540.80 |
| 2023-12-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 21 | 168.00 | 213.30 | 45.30 | 0 | 0 | 0 | 52 | 53 | 39540.80 |
| 2024-01-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 17 | 136.00 | 159.95 | 23.95 | 0 | 5 | 0 | 56 | 54 | 39540.80 |
| 2024-02-01 | north | north_picking | fulfilment_associate_1 | 2800 | 29 | 20 | 160.00 | 188.40 | 28.40 | 0 | 0 | 0 | 60 | 55 | 39540.80 |
| 2024-03-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 21 | 168.00 | 187.75 | 27.75 | 0 | 2 | 0 | 65 | 56 | 39540.80 |
| 2024-04-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 20 | 160.00 | 124.05 | 20.05 | 7 | 0 | 0 | 69 | 57 | 41184.00 |
| 2024-05-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 22 | 176.00 | 172.75 | 28.75 | 5 | 0 | 0 | 73 | 58 | 41184.00 |
| 2024-06-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 20 | 160.00 | 192.15 | 32.15 | 0 | 1 | 0 | 78 | 59 | 41184.00 |
| 2024-07-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 16 | 128.00 | 146.01 | 18.65 | 0 | 5 | 0 | 1 | 60 | 41184.00 |
| 2024-08-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 22 | 176.00 | 188.32 | 12.95 | 0 | 0 | 0 | 1 | 61 | 41184.00 |
| 2024-09-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 21 | 168.00 | 182.64 | 15.05 | 0 | 0 | 0 | 0 | 62 | 41184.00 |
| 2024-10-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 22 | 176.00 | 197.18 | 21.40 | 0 | 0 | 0 | 2 | 63 | 41184.00 |
| 2024-11-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 22 | 176.00 | 199.65 | 23.65 | 0 | 0 | 0 | 6 | 64 | 41184.00 |
| 2024-12-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 23 | 184.00 | 182.77 | 14.90 | 4 | 0 | 0 | 2 | 65 | 41184.00 |
| 2025-01-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 20 | 160.00 | 167.88 | 8.30 | 0 | 1 | 0 | 0 | 66 | 41184.00 |
| 2025-02-01 | north | north_picking | fulfilment_associate_1 | 2800 | 28 | 18 | 144.00 | 158.45 | 14.65 | 0 | 0 | 0 | 1 | 67 | 41184.00 |
| 2025-03-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 20 | 160.00 | 159.34 | 7.70 | 2 | 5 | 0 | 0 | 68 | 41184.00 |
| 2025-04-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 22 | 176.00 | 157.99 | 6.85 | 3 | 0 | 0 | 0 | 69 | 42931.20 |
| 2025-05-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 19 | 152.00 | 141.73 | 6.20 | 0 | 2 | 0 | 0 | 70 | 42931.20 |
| 2025-06-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 21 | 168.00 | 192.80 | 25.05 | 0 | 0 | 0 | 2 | 71 | 42931.20 |
| 2025-07-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 20 | 160.00 | 173.31 | 13.70 | 0 | 2 | 0 | 0 | 72 | 42931.20 |
| 2025-08-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 16 | 128.00 | 146.35 | 26.35 | 1 | 5 | 0 | 3 | 73 | 42931.20 |
| 2025-09-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 22 | 176.00 | 202.99 | 27.15 | 0 | 0 | 0 | 3 | 74 | 42931.20 |
| 2025-10-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 22 | 176.00 | 195.37 | 19.95 | 0 | 0 | 0 | 0 | 75 | 42931.20 |
| 2025-11-01 | north | north_picking | fulfilment_associate_1 | 2800 | 30 | 22 | 176.00 | 197.41 | 21.45 | 0 | 0 | 0 | 4 | 76 | 42931.20 |
| 2025-12-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 24 | 192.00 | 216.35 | 24.35 | 0 | 0 | 0 | 8 | 77 | 42931.20 |
| 2026-01-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 19 | 152.00 | 153.86 | 18.00 | 4 | 0 | 0 | 0 | 78 | 42931.20 |
| 2026-02-01 | north | north_picking | fulfilment_associate_1 | 2800 | 28 | 20 | 160.00 | 179.95 | 20.30 | 0 | 0 | 0 | 3 | 79 | 42931.20 |
| 2026-03-01 | north | north_picking | fulfilment_associate_1 | 2800 | 31 | 20 | 160.00 | 176.33 | 16.60 | 0 | 2 | 0 | 1 | 80 | 42931.20 |
| 2026-04-01 | north | north_receiving | fulfilment_associate_1 | 6753 | 30 | 22 | 176.00 | 192.43 | 24.95 | 0 | 0 | 0 | 0 | 81 | 44470.40 |
| 2026-05-01 | north | north_receiving | fulfilment_associate_1 | 6753 | 31 | 21 | 168.00 | 200.95 | 32.95 | 0 | 0 | 0 | 5 | 82 | 44470.40 |
| 2026-06-01 | north | north_receiving | fulfilment_associate_1 | 6753 | 30 | 17 | 136.00 | 149.60 | 14.00 | 0 | 1 | 1 | 1 | 83 | 44470.40 |
| 2026-07-01 | north | north_receiving | fulfilment_associate_1 | 6753 | 31 | 22 | 176.00 | 195.22 | 19.50 | 0 | 0 | 0 | 0 | 84 | 44470.40 |
| 2026-08-01 | north | north_receiving | fulfilment_associate_1 | 6753 | 31 | 23 | 184.00 | 179.76 | 20.00 | 1 | 0 | 0 | 2 | 85 | 44470.40 |
| 2026-09-01 | north | north_receiving | fulfilment_associate_1 | 6753 | 30 | 19 | 152.00 | 162.94 | 19.15 | 0 | 0 | 0 | 3 | 86 | 44470.40 |
| 2026-10-01 | north | north_receiving | fulfilment_associate_1 | 6753 | 31 | 19 | 152.00 | 158.57 | 15.20 | 0 | 5 | 0 | 2 | 87 | 44470.40 |
| 2026-11-01 | north | north_receiving | fulfilment_associate_1 | 6753 | 30 | 16 | 128.00 | 145.25 | 17.25 | 0 | 5 | 0 | 4 | 88 | 44470.40 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 3971 order by month_start_date
```

### Overtime before and after the planner (average weekly overtime hours)

| period | this_person | north_hourly_average |
| --- | --- | --- |
| Jan-Oct 2023 | 7.03 | 4.05 |
| Nov-Dec 2023 peak, before the planner | 9.04 | 7.50 |
| Jan-Jun 2024, before the planner | 6.19 | 4.03 |
| Aug-Oct 2024, with the planner | 3.76 | 3.51 |
| Nov-Dec 2024 peak, with the planner | 4.42 | 4.50 |
| Jan-Oct 2025, with the planner | 3.59 | 3.23 |
| Nov-Dec 2025 peak, with the planner | 5.26 | 4.40 |

```sql
select p.period, round(sum(case when m.employee_id = 3971 then m.overtime_hours end) / (sum(case when m.employee_id = 3971 then m.employed_days end) / 7.0), 2) as this_person, round(sum(m.overtime_hours) / (sum(m.employed_days) / 7.0), 2) as north_hourly_average from (values ('Jan-Oct 2023', date '2023-01-01', date '2023-10-01'), ('Nov-Dec 2023 peak, before the planner', date '2023-11-01', date '2023-12-01'), ('Jan-Jun 2024, before the planner', date '2024-01-01', date '2024-06-01'), ('Aug-Oct 2024, with the planner', date '2024-08-01', date '2024-10-01'), ('Nov-Dec 2024 peak, with the planner', date '2024-11-01', date '2024-12-01'), ('Jan-Oct 2025, with the planner', date '2025-01-01', date '2025-10-01'), ('Nov-Dec 2025 peak, with the planner', date '2025-11-01', date '2025-12-01')) as p(period, from_month, to_month) join mart_fct_employee_month as m on m.month_start_date between p.from_month and p.to_month and m.site_id = 'north' and m.pay_basis = 'hourly' group by p.period, p.from_month order by p.from_month
```

### Two groups of North workers (present all 36 months, January 2023 to December 2025)

| overtime_group | workers | jan_jun_2024 | aug_oct_2024 | jan_oct_2025 |
| --- | --- | --- | --- | --- |
| heavy | 50 | 6.72 | 4.55 | 4.02 |
| light | 60 | 1.31 | 2.78 | 2.45 |

```sql
with workers as (select employee_id from mart_fct_employee_month where site_id = 'north' and pay_basis = 'hourly' and month_start_date between date '2023-01-01' and date '2025-12-01' group by employee_id having count(*) = 36), person as (select m.employee_id, sum(case when m.month_start_date between date '2024-01-01' and date '2024-06-01' then m.overtime_hours end) / (sum(case when m.month_start_date between date '2024-01-01' and date '2024-06-01' then m.employed_days end) / 7.0) as before_2024, sum(case when m.month_start_date between date '2024-08-01' and date '2024-10-01' then m.overtime_hours end) / (sum(case when m.month_start_date between date '2024-08-01' and date '2024-10-01' then m.employed_days end) / 7.0) as after_2024, sum(case when m.month_start_date between date '2025-01-01' and date '2025-10-01' then m.overtime_hours end) / (sum(case when m.month_start_date between date '2025-01-01' and date '2025-10-01' then m.employed_days end) / 7.0) as year_2025 from workers as w join mart_fct_employee_month as m on m.employee_id = w.employee_id group by m.employee_id), north as (select sum(overtime_hours) / (sum(employed_days) / 7.0) as before_2024 from mart_fct_employee_month where site_id = 'north' and pay_basis = 'hourly' and month_start_date between date '2024-01-01' and date '2024-06-01') select case when person.before_2024 > north.before_2024 then 'heavy' else 'light' end as overtime_group, count(*) as workers, round(avg(person.before_2024), 2) as jan_jun_2024, round(avg(person.after_2024), 2) as aug_oct_2024, round(avg(person.year_2025), 2) as jan_oct_2025 from person cross join north group by 1 order by 1
```

### Shifts by planning method

| planning_method | shifts | first_shift | last_shift | avg_scheduled_hours |
| --- | --- | --- | --- | --- |
| manual | 365 | 2023-01-01 | 2024-06-30 | 8.00 |
| ai_planner | 590 | 2024-07-01 | 2026-11-30 | 8.00 |

```sql
select planning_method, count(*) as shifts, min(shift_date) as first_shift, max(shift_date) as last_shift, round(avg(scheduled_hours), 2) as avg_scheduled_hours from core_scheduled_shifts where employee_id = 3971 group by planning_method order by first_shift, planning_method
```

### Days 2024-06-24 to 2024-07-07

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-06-24 | north | north_picking | true | manual | 8.00 | 05:56:34 | 16:02:31 | 2 | 9.60 | 1.60 | 0 | false | false | NULL |
| 2024-06-25 | north | north_picking | true | manual | 8.00 | 05:58:39 | 16:28:26 | 2 | 10.00 | 2.00 | 0 | false | false | NULL |
| 2024-06-26 | north | north_picking | true | manual | 8.00 | 05:55:41 | 15:01:37 | 2 | 8.60 | 0.60 | 0 | false | false | NULL |
| 2024-06-27 | north | north_picking | true | manual | 8.00 | 05:54:59 | 16:33:59 | 2 | 10.15 | 2.15 | 0 | false | false | NULL |
| 2024-06-30 | north | north_picking | true | manual | 8.00 | 05:54:46 | 16:24:58 | 2 | 10.00 | 2.00 | 0 | false | false | NULL |
| 2024-07-01 | north | north_picking | true | ai_planner | 8.00 | 05:54:15 | 14:20:18 | 2 | 7.93 | 0.00 | 0 | false | false | NULL |
| 2024-07-02 | north | north_picking | true | ai_planner | 8.00 | 05:57:33 | 14:23:50 | 2 | 7.94 | 0.00 | 0 | false | false | NULL |
| 2024-07-03 | north | north_picking | true | ai_planner | 8.00 | 06:07:26 | 14:31:04 | 2 | 7.89 | 0.00 | 7 | false | false | NULL |
| 2024-07-07 | north | north_picking | true | ai_planner | 8.00 | 06:23:44 | 14:29:30 | 2 | 7.60 | 0.00 | 23 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 3971 and work_date between date '2024-06-24' and date '2024-07-07' order by work_date
```

### Punches 2024-06-24 to 2024-07-07

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 517374 | north | 261982 | N-TC-02 | in | 2024-06-24 05:56:34 | false | false | false |
| 517904 | north | 261982 | N-TC-04 | out | 2024-06-24 16:02:31 | false | false | false |
| 518446 | north | 262512 | N-TC-01 | in | 2024-06-25 05:58:39 | false | false | false |
| 519060 | north | 262512 | N-TC-01 | out | 2024-06-25 16:28:26 | false | false | false |
| 519452 | north | 263049 | N-TC-04 | in | 2024-06-26 05:55:41 | false | false | false |
| 519957 | north | 263049 | N-TC-03 | out | 2024-06-26 15:01:37 | false | false | false |
| 520459 | north | 263571 | N-TC-04 | in | 2024-06-27 05:54:59 | false | false | false |
| 521166 | north | 263571 | N-TC-04 | out | 2024-06-27 16:33:59 | false | false | false |
| 523422 | north | 265039 | N-TC-04 | in | 2024-06-30 05:54:46 | false | false | false |
| 523952 | north | 265039 | N-TC-03 | out | 2024-06-30 16:24:58 | false | false | false |
| 524243 | north | 265482 | N-TC-03 | in | 2024-07-01 05:54:15 | false | false | false |
| 524751 | north | 265482 | N-TC-03 | out | 2024-07-01 14:20:18 | false | false | false |
| 525375 | north | 266023 | N-TC-01 | in | 2024-07-02 05:57:33 | false | false | false |
| 525842 | north | 266023 | N-TC-03 | out | 2024-07-02 14:23:50 | false | false | false |
| 526488 | north | 266568 | N-TC-01 | in | 2024-07-03 06:07:26 | false | false | true |
| 526942 | north | 266568 | N-TC-01 | out | 2024-07-03 14:31:04 | false | false | false |
| 529464 | north | 268047 | N-TC-03 | in | 2024-07-07 06:23:44 | false | false | true |
| 529795 | north | 268047 | N-TC-01 | out | 2024-07-07 14:29:30 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 3971 and work_date between date '2024-06-24' and date '2024-07-07' order by punch_local_at, punch_id
```
