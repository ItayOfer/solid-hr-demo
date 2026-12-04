# A South resignation in employee 4012's team

employee_id **2257**. Fictional person; contact details left out.

## In plain words

Anthony Barnes was hired on 2 May 2014 and, by the end, worked as a lead fulfilment associate in South picking and packing at South fulfilment centre, reporting to employee 4012. Pay started at $13.00 an hour ($27,040 a year) and ended at $49,691 a year, after 12 changes. The last promotion was on 26 September 2019. By the exit month, 65 months had passed since a promotion.

This is a chronic overtime case. Over January to October 2024 Anthony worked 6.2 overtime hours a week, against 4.1 for South's hourly staff as a whole. The longest unbroken run of overtime weeks was 94, and 94 weeks was still running in the exit month. Long runs like this are part of the data, not an error (the longest anywhere is 131 weeks).

Anthony resigned on 26 February 2025 (reason: better_pay), while managed by employee 4012.

## How it fits the story

This is the story's cost beat: South's resignations jump in January and February 2025, concentrated in one manager's teams and among people with long overtime streaks and no promotion in two years. The monthly table shows overtime in every month and the months since a promotion growing, then the exit. The days table shows the person's last two weeks of work.

## Why this person

The first employee, by id, who resigned from South in January or February 2025, had employee 4012 as their manager at exit (the exit event's manager), and in the exit month had a current overtime streak of 6 weeks or more and 24 months or more since a promotion.

```sql
select l.employee_id
from mart_fct_lifecycle_event as l
join mart_fct_employee_month as m
  on m.employee_id = l.employee_id and m.month_start_date = l.event_month_start_date
where l.event_type = 'exit' and l.is_voluntary_exit and l.site_id = 'south'
  and l.manager_employee_id = 4012
  and l.event_date between date '2025-01-01' and date '2025-02-28'
  and m.current_overtime_streak_weeks >= 6 and m.months_since_last_promotion >= 24
order by l.employee_id
limit 1
```

## The tables

### Profile (no contact details)

| employee_id | first_name | last_name | gender | birth_date | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2257 | Anthony | Barnes | male | 1991-04-11 | 2014-05-02 | 2025-02-26 | voluntary | better_pay |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 2257
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 49 | south_picking | south | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 1320 | 2014-05-02 | 2016-11-30 |
| 179 | south_picking | south | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 1320 | 2016-12-01 | 2019-08-18 |
| 407 | south_picking | south | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 4012 | 2019-08-19 | 2019-09-25 |
| 435 | south_picking | south | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 4012 | 2019-09-26 | 2025-02-26 |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 2257 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 134 | 13.00 | NULL | 27040.00 | hire | 2014-05-02 | 2015-03-31 |
| 195 | 13.59 | NULL | 28267.20 | market_adjustment | 2015-04-01 | 2016-03-31 |
| 274 | 13.97 | NULL | 29057.60 | merit_increase | 2016-04-01 | 2016-11-30 |
| 340 | 15.89 | NULL | 33051.20 | promotion | 2016-12-01 | 2017-03-31 |
| 394 | 16.51 | NULL | 34340.80 | merit_increase | 2017-04-01 | 2018-03-31 |
| 546 | 17.32 | NULL | 36025.60 | merit_increase | 2018-04-01 | 2019-03-31 |
| 751 | 17.97 | NULL | 37377.60 | merit_increase | 2019-04-01 | 2019-09-25 |
| 964 | 19.90 | NULL | 41392.00 | promotion | 2019-09-26 | 2020-03-31 |
| 1057 | 20.67 | NULL | 42993.60 | merit_increase | 2020-04-01 | 2021-03-31 |
| 1512 | 21.71 | NULL | 45156.80 | market_adjustment | 2021-04-01 | 2022-03-31 |
| 2130 | 23.07 | NULL | 47985.60 | merit_increase | 2022-04-01 | 2023-03-31 |
| 3057 | 23.40 | NULL | 48672.00 | merit_increase | 2023-04-01 | 2024-03-31 |
| 4297 | 23.89 | NULL | 49691.20 | merit_increase | 2024-04-01 | 2025-02-26 |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 2257 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 139 | 2014-05-02 | hire | new_position | NULL | south | south_picking | 1320 | NULL | south_picking | NULL | 1 | NULL | 27040.00 | NULL |
| 205 | 2015-04-01 | salary_adjustment | market_adjustment | NULL | south | south_picking | 1320 | south_picking | south_picking | 1 | 1 | 27040.00 | 28267.20 | 0.0454 |
| 288 | 2016-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 1 | 1 | 28267.20 | 29057.60 | 0.0280 |
| 357 | 2016-12-01 | promotion | career_progression | NULL | south | south_picking | 1320 | south_picking | south_picking | 1 | 2 | 29057.60 | 33051.20 | 0.1374 |
| 413 | 2017-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 2 | 2 | 33051.20 | 34340.80 | 0.0390 |
| 572 | 2018-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 2 | 2 | 34340.80 | 36025.60 | 0.0491 |
| 789 | 2019-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 2 | 2 | 36025.60 | 37377.60 | 0.0375 |
| 1008 | 2019-09-26 | promotion | career_progression | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 3 | 37377.60 | 41392.00 | 0.1074 |
| 1104 | 2020-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 41392.00 | 42993.60 | 0.0387 |
| 1574 | 2021-04-01 | salary_adjustment | market_adjustment | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 42993.60 | 45156.80 | 0.0503 |
| 2222 | 2022-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 45156.80 | 47985.60 | 0.0626 |
| 3290 | 2023-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 47985.60 | 48672.00 | 0.0143 |
| 5015 | 2024-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 48672.00 | 49691.20 | 0.0209 |
| 6663 | 2025-02-26 | exit | better_pay | true | south | south_picking | 4012 | south_picking | NULL | 3 | NULL | 49691.20 | NULL | NULL |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 2257 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 94 | vacation | 2023-01-17 | 2023-01-20 | 4 | approved |
| 1323 | vacation | 2023-05-01 | 2023-05-12 | 10 | approved |
| 2805 | vacation | 2023-08-01 | 2023-08-03 | 3 | cancelled |
| 3553 | unpaid | 2023-10-04 | 2023-10-04 | 1 | approved |
| 4443 | vacation | 2024-01-29 | 2024-02-02 | 5 | approved |
| 5703 | vacation | 2024-03-28 | 2024-03-28 | 1 | approved |
| 6052 | vacation | 2024-05-06 | 2024-05-10 | 5 | approved |
| 7590 | vacation | 2024-09-30 | 2024-10-01 | 2 | approved |
| 7519 | vacation | 2024-10-02 | 2024-10-02 | 1 | approved |
| 9235 | sick | 2024-12-30 | 2024-12-31 | 2 | approved |
| 9217 | unpaid | 2025-01-07 | 2025-01-07 | 1 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 2257 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 19 | 152.00 | 165.55 | 21.55 | 0 | 4 | 0 | 4 | 40 | 47985.60 |
| 2023-02-01 | south | south_picking | fulfilment_associate_3 | 4012 | 28 | 19 | 152.00 | 175.20 | 23.20 | 0 | 0 | 0 | 8 | 41 | 47985.60 |
| 2023-03-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 191.00 | 23.00 | 0 | 0 | 0 | 12 | 42 | 47985.60 |
| 2023-04-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 22 | 176.00 | 203.40 | 27.40 | 0 | 0 | 0 | 17 | 43 | 48672.00 |
| 2023-05-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 14 | 112.00 | 119.15 | 15.15 | 0 | 10 | 0 | 3 | 44 | 48672.00 |
| 2023-06-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 20 | 160.00 | 185.30 | 25.30 | 0 | 0 | 0 | 7 | 45 | 48672.00 |
| 2023-07-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 23 | 184.00 | 218.25 | 34.25 | 0 | 0 | 0 | 12 | 46 | 48672.00 |
| 2023-08-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 23 | 184.00 | 210.60 | 26.60 | 0 | 0 | 0 | 16 | 47 | 48672.00 |
| 2023-09-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 20 | 160.00 | 185.40 | 25.40 | 0 | 0 | 0 | 20 | 48 | 48672.00 |
| 2023-10-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 198.00 | 30.00 | 0 | 0 | 1 | 25 | 49 | 48672.00 |
| 2023-11-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 22 | 176.00 | 215.85 | 39.85 | 0 | 0 | 0 | 29 | 50 | 48672.00 |
| 2023-12-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 210.55 | 42.55 | 0 | 0 | 0 | 34 | 51 | 48672.00 |
| 2024-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 20 | 160.00 | 183.85 | 23.85 | 0 | 3 | 0 | 38 | 52 | 48672.00 |
| 2024-02-01 | south | south_picking | fulfilment_associate_3 | 4012 | 29 | 19 | 152.00 | 172.30 | 20.30 | 0 | 2 | 0 | 42 | 53 | 48672.00 |
| 2024-03-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 190.55 | 22.55 | 0 | 1 | 0 | 47 | 54 | 48672.00 |
| 2024-04-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 21 | 168.00 | 182.40 | 22.40 | 0 | 0 | 0 | 51 | 55 | 49691.20 |
| 2024-05-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 18 | 144.00 | 166.85 | 22.85 | 0 | 5 | 0 | 55 | 56 | 49691.20 |
| 2024-06-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 21 | 168.00 | 197.30 | 29.30 | 0 | 0 | 0 | 60 | 57 | 49691.20 |
| 2024-07-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 20 | 160.00 | 189.80 | 29.80 | 0 | 0 | 0 | 64 | 58 | 49691.20 |
| 2024-08-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 23 | 184.00 | 219.55 | 35.55 | 0 | 0 | 0 | 68 | 59 | 49691.20 |
| 2024-09-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 20 | 160.00 | 188.60 | 28.60 | 0 | 1 | 0 | 73 | 60 | 49691.20 |
| 2024-10-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 19 | 152.00 | 186.25 | 34.25 | 0 | 2 | 0 | 77 | 61 | 49691.20 |
| 2024-11-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 21 | 168.00 | 210.95 | 50.95 | 0 | 0 | 0 | 81 | 62 | 49691.20 |
| 2024-12-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 23 | 184.00 | 210.55 | 50.55 | 2 | 0 | 0 | 86 | 63 | 49691.20 |
| 2025-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 20 | 160.00 | 186.25 | 26.25 | 0 | 0 | 1 | 90 | 64 | 49691.20 |
| 2025-02-01 | south | south_picking | fulfilment_associate_3 | 4012 | 26 | 16 | 128.00 | 151.00 | 23.00 | 0 | 0 | 0 | 94 | 65 | 49691.20 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 2257 order by month_start_date
```

### Days 2025-02-13 to 2025-02-26

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-02-13 | south | south_picking | true | manual | 8.00 | 05:56:54 | 15:59:54 | 2 | 9.55 | 1.55 | 0 | false | false | NULL |
| 2025-02-14 | south | south_picking | true | manual | 8.00 | 05:54:30 | 16:21:30 | 2 | 9.95 | 1.95 | 0 | false | false | NULL |
| 2025-02-15 | south | south_picking | true | manual | 8.00 | 05:56:48 | 14:59:48 | 2 | 8.55 | 0.55 | 0 | false | false | NULL |
| 2025-02-16 | south | south_picking | true | manual | 8.00 | 05:57:54 | 15:30:54 | 2 | 9.05 | 1.05 | 0 | false | false | NULL |
| 2025-02-20 | south | south_picking | true | manual | 8.00 | 05:53:31 | 15:53:31 | 2 | 9.50 | 1.50 | 0 | false | false | NULL |
| 2025-02-21 | south | south_picking | true | manual | 8.00 | 05:56:20 | 15:20:20 | 2 | 8.90 | 0.90 | 0 | false | false | NULL |
| 2025-02-22 | south | south_picking | true | manual | 8.00 | 05:53:24 | 15:44:24 | 2 | 9.35 | 1.35 | 0 | false | false | NULL |
| 2025-02-23 | south | south_picking | true | manual | 8.00 | 05:55:21 | 15:49:21 | 2 | 9.40 | 1.40 | 0 | false | false | NULL |
| 2025-02-24 | south | south_picking | true | manual | 8.00 | 05:56:18 | 15:56:18 | 2 | 9.50 | 1.50 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 2257 and work_date between date '2025-02-13' and date '2025-02-26' order by work_date
```

### Punches 2025-02-13 to 2025-02-26

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 749993 | south | 379579 | S-TC-03 | in | 2025-02-13 05:56:54 | false | false | false |
| 750549 | south | 379579 | S-TC-04 | out | 2025-02-13 15:59:54 | false | false | false |
| 751020 | south | 380121 | S-TC-04 | in | 2025-02-14 05:54:30 | false | false | false |
| 751671 | south | 380121 | S-TC-02 | out | 2025-02-14 16:21:30 | false | false | false |
| 752162 | south | 380662 | S-TC-03 | in | 2025-02-15 05:56:48 | false | false | false |
| 752578 | south | 380662 | S-TC-04 | out | 2025-02-15 14:59:48 | false | false | false |
| 753084 | south | 381112 | S-TC-02 | in | 2025-02-16 05:57:54 | false | false | false |
| 753487 | south | 381112 | S-TC-03 | out | 2025-02-16 15:30:54 | false | false | false |
| 755916 | south | 382603 | S-TC-04 | in | 2025-02-20 05:53:31 | false | false | false |
| 756546 | south | 382603 | S-TC-02 | out | 2025-02-20 15:53:31 | false | false | false |
| 757033 | south | 383149 | S-TC-04 | in | 2025-02-21 05:56:20 | false | false | false |
| 757575 | south | 383149 | S-TC-02 | out | 2025-02-21 15:20:20 | false | false | false |
| 758050 | south | 383686 | S-TC-01 | in | 2025-02-22 05:53:24 | false | false | false |
| 758579 | south | 383686 | S-TC-04 | out | 2025-02-22 15:44:24 | false | false | false |
| 758947 | south | 384117 | S-TC-03 | in | 2025-02-23 05:55:21 | false | false | false |
| 759474 | south | 384117 | S-TC-02 | out | 2025-02-23 15:49:21 | false | false | false |
| 759871 | south | 384572 | S-TC-02 | in | 2025-02-24 05:56:18 | false | false | false |
| 760449 | south | 384572 | S-TC-04 | out | 2025-02-24 15:56:18 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 2257 and work_date between date '2025-02-13' and date '2025-02-26' order by punch_local_at, punch_id
```
