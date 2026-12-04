# A South resignation in employee 4012's team

employee_id **2453**. Fictional person; contact details left out.

## In plain words

Felipe Park was hired on 16 December 2014 and, by the end, worked as a senior fulfilment associate in South picking and packing at South fulfilment centre, reporting to employee 4012. Pay started at $12.85 an hour ($26,728 a year) and ended at $45,240 a year, after 10 changes. The last promotion was on 6 March 2017. By the exit month, 93 months had passed since a promotion.

This is a chronic overtime case. Over January to October 2024 Felipe worked 6.3 overtime hours a week, against 4.1 for South's hourly staff as a whole. The longest unbroken run of overtime weeks was 73, and 73 weeks was still running in the exit month. Long runs like this are part of the data, not an error (the longest anywhere is 130 weeks).

Felipe resigned on 4 January 2025 (reason: better_pay), while managed by employee 4012.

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
| 2453 | Felipe | Park | male | 1992-10-21 | 2014-12-16 | 2025-01-04 | voluntary | better_pay |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 2453
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 83 | south_picking | south | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 1320 | 2014-12-16 | 2017-03-05 |
| 192 | south_picking | south | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 1320 | 2017-03-06 | 2019-08-18 |
| 408 | south_picking | south | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 4012 | 2019-08-19 | 2025-01-04 |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 2453 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 151 | 12.85 | NULL | 26728.00 | hire | 2014-12-16 | 2015-03-31 |
| 208 | 13.28 | NULL | 27622.40 | merit_increase | 2015-04-01 | 2016-03-31 |
| 286 | 13.75 | NULL | 28600.00 | merit_increase | 2016-04-01 | 2017-03-05 |
| 353 | 15.56 | NULL | 32364.80 | promotion | 2017-03-06 | 2017-03-31 |
| 407 | 16.15 | NULL | 33592.00 | merit_increase | 2017-04-01 | 2019-03-31 |
| 764 | 16.75 | NULL | 34840.00 | merit_increase | 2019-04-01 | 2020-03-31 |
| 1071 | 17.90 | NULL | 37232.00 | market_adjustment | 2020-04-01 | 2021-03-31 |
| 1524 | 19.17 | NULL | 39873.60 | market_adjustment | 2021-04-01 | 2022-03-31 |
| 2144 | 20.59 | NULL | 42827.20 | market_adjustment | 2022-04-01 | 2023-03-31 |
| 3069 | 21.21 | NULL | 44116.80 | merit_increase | 2023-04-01 | 2024-03-31 |
| 4306 | 21.75 | NULL | 45240.00 | merit_increase | 2024-04-01 | 2025-01-04 |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 2453 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 156 | 2014-12-16 | hire | new_position | NULL | south | south_picking | 1320 | NULL | south_picking | NULL | 1 | NULL | 26728.00 | NULL |
| 219 | 2015-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 1 | 1 | 26728.00 | 27622.40 | 0.0335 |
| 302 | 2016-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 1 | 1 | 27622.40 | 28600.00 | 0.0354 |
| 370 | 2017-03-06 | promotion | career_progression | NULL | south | south_picking | 1320 | south_picking | south_picking | 1 | 2 | 28600.00 | 32364.80 | 0.1316 |
| 427 | 2017-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 2 | 2 | 32364.80 | 33592.00 | 0.0379 |
| 586 | 2018-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 2 | 2 | 33592.00 | 33592.00 | 0.0000 |
| 803 | 2019-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1320 | south_picking | south_picking | 2 | 2 | 33592.00 | 34840.00 | 0.0372 |
| 1118 | 2020-04-01 | salary_adjustment | market_adjustment | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 2 | 34840.00 | 37232.00 | 0.0687 |
| 1588 | 2021-04-01 | salary_adjustment | market_adjustment | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 2 | 37232.00 | 39873.60 | 0.0709 |
| 2236 | 2022-04-01 | salary_adjustment | market_adjustment | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 2 | 39873.60 | 42827.20 | 0.0741 |
| 3304 | 2023-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 2 | 42827.20 | 44116.80 | 0.0301 |
| 5032 | 2024-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 2 | 44116.80 | 45240.00 | 0.0255 |
| 6488 | 2025-01-04 | exit | better_pay | true | south | south_picking | 4012 | south_picking | NULL | 2 | NULL | 45240.00 | NULL | NULL |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 2453 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 1455 | vacation | 2023-04-10 | 2023-04-11 | 2 | approved |
| 2809 | vacation | 2023-07-31 | 2023-08-04 | 5 | approved |
| 2847 | vacation | 2023-08-14 | 2023-08-15 | 2 | approved |
| 3608 | vacation | 2023-10-09 | 2023-10-13 | 5 | approved |
| 3435 | vacation | 2023-11-01 | 2023-11-01 | 1 | approved |
| 4657 | sick | 2023-12-21 | 2023-12-21 | 1 | approved |
| 6649 | vacation | 2024-05-28 | 2024-05-31 | 4 | approved |
| 6798 | vacation | 2024-07-08 | 2024-07-12 | 5 | approved |
| 7071 | vacation | 2024-08-28 | 2024-08-28 | 1 | approved |
| 7389 | vacation | 2024-09-03 | 2024-09-06 | 4 | rejected |
| 8372 | vacation | 2024-11-01 | 2024-11-04 | 2 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 2453 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 20 | 160.00 | 183.50 | 23.50 | 0 | 0 | 0 | 4 | 70 | 42827.20 |
| 2023-02-01 | south | south_picking | fulfilment_associate_2 | 4012 | 28 | 19 | 152.00 | 175.35 | 23.35 | 0 | 0 | 0 | 8 | 71 | 42827.20 |
| 2023-03-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 22 | 176.00 | 200.70 | 24.70 | 0 | 0 | 0 | 12 | 72 | 42827.20 |
| 2023-04-01 | south | south_picking | fulfilment_associate_2 | 4012 | 30 | 20 | 160.00 | 186.20 | 26.20 | 0 | 2 | 0 | 17 | 73 | 44116.80 |
| 2023-05-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 20 | 160.00 | 185.75 | 25.75 | 0 | 0 | 0 | 21 | 74 | 44116.80 |
| 2023-06-01 | south | south_picking | fulfilment_associate_2 | 4012 | 30 | 21 | 168.00 | 194.40 | 26.40 | 0 | 0 | 0 | 25 | 75 | 44116.80 |
| 2023-07-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 21 | 168.00 | 200.25 | 32.25 | 0 | 1 | 0 | 30 | 76 | 44116.80 |
| 2023-08-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 16 | 128.00 | 147.40 | 19.40 | 0 | 6 | 0 | 3 | 77 | 44116.80 |
| 2023-09-01 | south | south_picking | fulfilment_associate_2 | 4012 | 30 | 21 | 168.00 | 194.45 | 26.45 | 0 | 0 | 0 | 7 | 78 | 44116.80 |
| 2023-10-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 20 | 160.00 | 189.50 | 29.50 | 0 | 5 | 0 | 12 | 79 | 44116.80 |
| 2023-11-01 | south | south_picking | fulfilment_associate_2 | 4012 | 30 | 17 | 136.00 | 157.00 | 29.00 | 0 | 1 | 0 | 16 | 80 | 44116.80 |
| 2023-12-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 24 | 192.00 | 231.75 | 47.75 | 1 | 0 | 0 | 21 | 81 | 44116.80 |
| 2024-01-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 21 | 168.00 | 193.55 | 25.55 | 0 | 0 | 0 | 25 | 82 | 44116.80 |
| 2024-02-01 | south | south_picking | fulfilment_associate_2 | 4012 | 29 | 20 | 160.00 | 182.50 | 22.50 | 0 | 0 | 0 | 29 | 83 | 44116.80 |
| 2024-03-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 22 | 176.00 | 200.00 | 24.00 | 0 | 0 | 0 | 34 | 84 | 44116.80 |
| 2024-04-01 | south | south_picking | fulfilment_associate_2 | 4012 | 30 | 22 | 176.00 | 200.45 | 24.45 | 0 | 0 | 0 | 38 | 85 | 45240.00 |
| 2024-05-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 18 | 144.00 | 167.30 | 23.30 | 0 | 4 | 0 | 42 | 86 | 45240.00 |
| 2024-06-01 | south | south_picking | fulfilment_associate_2 | 4012 | 30 | 20 | 160.00 | 188.25 | 28.25 | 0 | 0 | 0 | 47 | 87 | 45240.00 |
| 2024-07-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 19 | 152.00 | 180.60 | 28.60 | 0 | 5 | 0 | 51 | 88 | 45240.00 |
| 2024-08-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 21 | 168.00 | 189.55 | 29.55 | 0 | 1 | 0 | 55 | 89 | 45240.00 |
| 2024-09-01 | south | south_picking | fulfilment_associate_2 | 4012 | 30 | 21 | 168.00 | 197.00 | 29.00 | 0 | 0 | 0 | 60 | 90 | 45240.00 |
| 2024-10-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 22 | 176.00 | 213.75 | 37.75 | 0 | 0 | 0 | 64 | 91 | 45240.00 |
| 2024-11-01 | south | south_picking | fulfilment_associate_2 | 4012 | 30 | 18 | 144.00 | 190.45 | 46.45 | 0 | 2 | 0 | 68 | 92 | 45240.00 |
| 2024-12-01 | south | south_picking | fulfilment_associate_2 | 4012 | 31 | 20 | 160.00 | 208.80 | 48.80 | 0 | 0 | 0 | 73 | 93 | 45240.00 |
| 2025-01-01 | south | south_picking | fulfilment_associate_2 | 4012 | 4 | 3 | 24.00 | 27.15 | 3.15 | 0 | 0 | 0 | 73 | 93 | 45240.00 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 2453 order by month_start_date
```

### Days 2024-12-22 to 2025-01-04

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-12-26 | south | south_picking | true | manual | 8.00 | 07:57:20 | 18:42:07 | 2 | 10.25 | 2.25 | 0 | false | false | NULL |
| 2024-12-27 | south | south_picking | true | manual | 8.00 | 07:56:56 | 18:57:12 | 2 | 10.50 | 2.50 | 0 | false | false | NULL |
| 2024-12-28 | south | south_picking | true | manual | 8.00 | 07:57:22 | 18:18:09 | 2 | 9.85 | 1.85 | 0 | false | false | NULL |
| 2024-12-29 | south | south_picking | true | manual | 8.00 | 07:58:40 | 18:25:31 | 2 | 9.95 | 1.95 | 0 | false | false | NULL |
| 2025-01-02 | south | south_picking | true | manual | 8.00 | 07:53:05 | 17:26:11 | 2 | 9.05 | 1.05 | 0 | false | false | NULL |
| 2025-01-03 | south | south_picking | true | manual | 8.00 | 07:56:12 | 17:44:04 | 2 | 9.30 | 1.30 | 0 | false | false | NULL |
| 2025-01-04 | south | south_picking | true | manual | 8.00 | 07:57:47 | 17:15:41 | 2 | 8.80 | 0.80 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 2453 and work_date between date '2024-12-22' and date '2025-01-04' order by work_date
```

### Punches 2024-12-22 to 2025-01-04

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 703438 | south | 355823 | S-TC-02 | in | 2024-12-26 07:57:20 | false | false | false |
| 704119 | south | 355823 | S-TC-02 | out | 2024-12-26 18:42:07 | false | false | false |
| 704624 | south | 356440 | S-TC-03 | in | 2024-12-27 07:56:56 | false | false | false |
| 705319 | south | 356440 | S-TC-02 | out | 2024-12-27 18:57:12 | false | false | false |
| 705816 | south | 357049 | S-TC-03 | in | 2024-12-28 07:57:22 | false | false | false |
| 706306 | south | 357049 | S-TC-01 | out | 2024-12-28 18:18:09 | false | false | false |
| 706801 | south | 357526 | S-TC-03 | in | 2024-12-29 07:58:40 | false | false | false |
| 707276 | south | 357526 | S-TC-04 | out | 2024-12-29 18:25:31 | false | false | false |
| 710092 | south | 359278 | S-TC-01 | in | 2025-01-02 07:53:05 | false | false | false |
| 710776 | south | 359278 | S-TC-02 | out | 2025-01-02 17:26:11 | false | false | false |
| 711320 | south | 359850 | S-TC-01 | in | 2025-01-03 07:56:12 | false | false | false |
| 711961 | south | 359850 | S-TC-02 | out | 2025-01-03 17:44:04 | false | false | false |
| 712445 | south | 360416 | S-TC-04 | in | 2025-01-04 07:57:47 | false | false | false |
| 712840 | south | 360416 | S-TC-04 | out | 2025-01-04 17:15:41 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 2453 and work_date between date '2024-12-22' and date '2025-01-04' order by punch_local_at, punch_id
```
