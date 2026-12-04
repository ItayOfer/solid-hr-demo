# A South resignation in employee 4012's team

employee_id **2787**. Fictional person; contact details left out.

## In plain words

Diego Kim was hired on 28 January 2016 and, by the end, worked as a lead fulfilment associate in South picking and packing at South fulfilment centre, reporting to employee 4012. Pay started at $14.45 an hour ($30,056 a year) and ended at $48,277 a year, after 11 changes. The last promotion was on 8 November 2021. By the exit month, 38 months had passed since a promotion.

This is a chronic overtime case. Over January to October 2024 Diego worked 6.1 overtime hours a week, against 4.0 for South's hourly staff as a whole. The longest unbroken run of overtime weeks was 94, and 12 weeks was still running in the exit month. Long runs like this are part of the data, not an error (the longest anywhere is 131 weeks).

Diego resigned on 21 January 2025 (reason: better_pay), while managed by employee 4012.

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
| 2787 | Diego | Kim | male | 1980-12-26 | 2016-01-28 | 2025-01-21 | voluntary | better_pay |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 2787
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 117 | south_picking | south | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 2153 | 2016-01-28 | 2019-08-18 |
| 407 | south_picking | south | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 4012 | 2019-08-19 | 2020-06-29 |
| 540 | south_picking | south | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 4012 | 2020-06-30 | 2021-11-07 |
| 905 | south_picking | south | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 4012 | 2021-11-08 | 2025-01-21 |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 2787 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 232 | 14.45 | NULL | 30056.00 | hire | 2016-01-28 | 2016-03-31 |
| 308 | 14.88 | NULL | 30950.40 | merit_increase | 2016-04-01 | 2017-03-31 |
| 427 | 15.06 | NULL | 31324.80 | merit_increase | 2017-04-01 | 2018-03-31 |
| 585 | 16.05 | NULL | 33384.00 | market_adjustment | 2018-04-01 | 2019-03-31 |
| 810 | 16.53 | NULL | 34382.40 | merit_increase | 2019-04-01 | 2020-03-31 |
| 1120 | 17.11 | NULL | 35588.80 | merit_increase | 2020-04-01 | 2020-06-29 |
| 1387 | 18.24 | NULL | 37939.20 | promotion | 2020-06-30 | 2021-03-31 |
| 1585 | 18.78 | NULL | 39062.40 | merit_increase | 2021-04-01 | 2021-11-07 |
| 2080 | 20.66 | NULL | 42972.80 | promotion | 2021-11-08 | 2022-03-31 |
| 2263 | 21.65 | NULL | 45032.00 | market_adjustment | 2022-04-01 | 2023-03-31 |
| 3267 | 22.20 | NULL | 46176.00 | merit_increase | 2023-04-01 | 2024-03-31 |
| 4478 | 23.21 | NULL | 48276.80 | merit_increase | 2024-04-01 | 2025-01-21 |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 2787 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 242 | 2016-01-28 | hire | new_position | NULL | south | south_picking | 2153 | NULL | south_picking | NULL | 1 | NULL | 30056.00 | NULL |
| 322 | 2016-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 1 | 1 | 30056.00 | 30950.40 | 0.0298 |
| 447 | 2017-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 1 | 1 | 30950.40 | 31324.80 | 0.0121 |
| 610 | 2018-04-01 | salary_adjustment | market_adjustment | NULL | south | south_picking | 2153 | south_picking | south_picking | 1 | 1 | 31324.80 | 33384.00 | 0.0657 |
| 844 | 2019-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 1 | 1 | 33384.00 | 34382.40 | 0.0299 |
| 1170 | 2020-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 1 | 1 | 34382.40 | 35588.80 | 0.0351 |
| 1452 | 2020-06-30 | promotion | career_progression | NULL | south | south_picking | 4012 | south_picking | south_picking | 1 | 2 | 35588.80 | 37939.20 | 0.0660 |
| 1653 | 2021-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 2 | 37939.20 | 39062.40 | 0.0296 |
| 2168 | 2021-11-08 | promotion | career_progression | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 3 | 39062.40 | 42972.80 | 0.1001 |
| 2355 | 2022-04-01 | salary_adjustment | market_adjustment | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 42972.80 | 45032.00 | 0.0479 |
| 3502 | 2023-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 45032.00 | 46176.00 | 0.0254 |
| 5207 | 2024-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 46176.00 | 48276.80 | 0.0455 |
| 6703 | 2025-01-21 | exit | better_pay | true | south | south_picking | 4012 | south_picking | NULL | 3 | NULL | 48276.80 | NULL | NULL |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 2787 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 23 | vacation | 2023-01-06 | 2023-01-06 | 1 | approved |
| 1389 | vacation | 2023-04-20 | 2023-04-21 | 2 | approved |
| 1638 | vacation | 2023-05-30 | 2023-06-02 | 4 | approved |
| 2081 | vacation | 2023-06-05 | 2023-06-09 | 5 | approved |
| 4126 | unpaid | 2023-11-27 | 2023-11-28 | 2 | approved |
| 5455 | vacation | 2024-04-22 | 2024-04-26 | 5 | approved |
| 5601 | vacation | 2024-04-29 | 2024-04-30 | 2 | approved |
| 6636 | vacation | 2024-07-09 | 2024-07-10 | 2 | approved |
| 8300 | vacation | 2024-10-21 | 2024-10-25 | 5 | approved |
| 8859 | sick | 2024-11-25 | 2024-11-27 | 3 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 2787 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 192.50 | 24.50 | 0 | 1 | 0 | 4 | 14 | 45032.00 |
| 2023-02-01 | south | south_picking | fulfilment_associate_3 | 4012 | 28 | 19 | 152.00 | 176.25 | 24.25 | 0 | 0 | 0 | 8 | 15 | 45032.00 |
| 2023-03-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 201.65 | 25.65 | 0 | 0 | 0 | 12 | 16 | 45032.00 |
| 2023-04-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 19 | 152.00 | 176.75 | 24.75 | 0 | 2 | 0 | 17 | 17 | 46176.00 |
| 2023-05-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 20 | 160.00 | 186.80 | 26.80 | 0 | 2 | 0 | 21 | 18 | 46176.00 |
| 2023-06-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 15 | 120.00 | 141.10 | 21.10 | 0 | 7 | 0 | 25 | 19 | 46176.00 |
| 2023-07-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 200.55 | 32.55 | 0 | 0 | 0 | 30 | 20 | 46176.00 |
| 2023-08-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 202.35 | 26.35 | 0 | 0 | 0 | 34 | 21 | 46176.00 |
| 2023-09-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 21 | 168.00 | 194.00 | 26.00 | 0 | 0 | 0 | 38 | 22 | 46176.00 |
| 2023-10-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 198.10 | 30.10 | 0 | 0 | 0 | 43 | 23 | 46176.00 |
| 2023-11-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 20 | 160.00 | 195.30 | 35.30 | 0 | 0 | 2 | 47 | 24 | 46176.00 |
| 2023-12-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 24 | 192.00 | 240.60 | 48.60 | 0 | 0 | 0 | 52 | 25 | 46176.00 |
| 2024-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 20 | 160.00 | 184.30 | 24.30 | 0 | 0 | 0 | 56 | 26 | 46176.00 |
| 2024-02-01 | south | south_picking | fulfilment_associate_3 | 4012 | 29 | 20 | 160.00 | 182.00 | 22.00 | 0 | 0 | 0 | 60 | 27 | 46176.00 |
| 2024-03-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 23 | 184.00 | 209.05 | 25.05 | 0 | 0 | 0 | 65 | 28 | 46176.00 |
| 2024-04-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 16 | 128.00 | 145.20 | 17.20 | 0 | 7 | 0 | 69 | 29 | 48276.80 |
| 2024-05-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 203.20 | 27.20 | 0 | 0 | 0 | 73 | 30 | 48276.80 |
| 2024-06-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 21 | 168.00 | 188.00 | 28.00 | 0 | 0 | 0 | 78 | 31 | 48276.80 |
| 2024-07-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 19 | 152.00 | 171.00 | 27.00 | 0 | 2 | 0 | 82 | 32 | 48276.80 |
| 2024-08-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 200.95 | 32.95 | 0 | 0 | 0 | 86 | 33 | 48276.80 |
| 2024-09-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 21 | 168.00 | 198.05 | 30.05 | 0 | 0 | 0 | 91 | 34 | 48276.80 |
| 2024-10-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 17 | 136.00 | 166.25 | 30.25 | 0 | 5 | 0 | 0 | 35 | 48276.80 |
| 2024-11-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 21 | 168.00 | 198.00 | 46.00 | 3 | 0 | 0 | 4 | 36 | 48276.80 |
| 2024-12-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 24 | 192.00 | 251.90 | 59.90 | 0 | 0 | 0 | 9 | 37 | 48276.80 |
| 2025-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 21 | 13 | 104.00 | 120.30 | 16.30 | 0 | 0 | 0 | 12 | 38 | 48276.80 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 2787 order by month_start_date
```

### Days 2025-01-08 to 2025-01-21

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-01-08 | south | south_picking | true | manual | 8.00 | 07:53:56 | 17:47:56 | 2 | 9.40 | 1.40 | 0 | false | false | NULL |
| 2025-01-09 | south | south_picking | true | manual | 8.00 | 07:55:52 | 16:55:52 | 2 | 8.50 | 0.50 | 0 | false | false | NULL |
| 2025-01-12 | south | south_picking | true | manual | 8.00 | 07:55:54 | 17:28:54 | 2 | 9.05 | 1.05 | 0 | false | false | NULL |
| 2025-01-13 | south | south_picking | true | manual | 8.00 | 07:56:18 | 17:47:18 | 2 | 9.35 | 1.35 | 0 | false | false | NULL |
| 2025-01-14 | south | south_picking | true | manual | 8.00 | 07:55:22 | 18:16:22 | 2 | 9.85 | 1.85 | 0 | false | false | NULL |
| 2025-01-15 | south | south_picking | true | manual | 8.00 | 07:58:49 | 17:10:49 | 2 | 8.70 | 0.70 | 0 | false | false | NULL |
| 2025-01-16 | south | south_picking | true | manual | 8.00 | 07:57:01 | 17:39:01 | 2 | 9.20 | 1.20 | 0 | false | false | NULL |
| 2025-01-19 | south | south_picking | true | manual | 8.00 | 07:57:57 | 18:18:57 | 2 | 9.85 | 1.85 | 0 | false | false | NULL |
| 2025-01-21 | south | south_picking | true | manual | 8.00 | 07:55:54 | 17:55:54 | 2 | 9.50 | 1.50 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 2787 and work_date between date '2025-01-08' and date '2025-01-21' order by work_date
```

### Punches 2025-01-08 to 2025-01-21

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 716120 | south | 362350 | S-TC-04 | in | 2025-01-08 07:53:56 | false | false | false |
| 716806 | south | 362350 | S-TC-01 | out | 2025-01-08 17:47:56 | false | false | false |
| 717280 | south | 362909 | S-TC-02 | in | 2025-01-09 07:55:52 | false | false | false |
| 717871 | south | 362909 | S-TC-03 | out | 2025-01-09 16:55:52 | false | false | false |
| 720354 | south | 364477 | S-TC-01 | in | 2025-01-12 07:55:54 | false | false | false |
| 720834 | south | 364477 | S-TC-04 | out | 2025-01-12 17:28:54 | false | false | false |
| 721266 | south | 364919 | S-TC-02 | in | 2025-01-13 07:56:18 | false | false | false |
| 721862 | south | 364919 | S-TC-02 | out | 2025-01-13 17:47:18 | false | false | false |
| 722305 | south | 365472 | S-TC-03 | in | 2025-01-14 07:55:22 | false | false | false |
| 722971 | south | 365472 | S-TC-03 | out | 2025-01-14 18:16:22 | false | false | false |
| 723499 | south | 366020 | S-TC-04 | in | 2025-01-15 07:58:49 | false | false | false |
| 723983 | south | 366020 | S-TC-04 | out | 2025-01-15 17:10:49 | false | false | false |
| 724536 | south | 366578 | S-TC-02 | in | 2025-01-16 07:57:01 | false | false | false |
| 725164 | south | 366578 | S-TC-01 | out | 2025-01-16 17:39:01 | false | false | false |
| 727641 | south | 368139 | S-TC-01 | in | 2025-01-19 07:57:57 | false | false | false |
| 728091 | south | 368139 | S-TC-02 | out | 2025-01-19 18:18:57 | false | false | false |
| 728466 | south | 368574 | S-TC-01 | in | 2025-01-21 07:55:54 | false | false | false |
| 729062 | south | 368574 | S-TC-02 | out | 2025-01-21 17:55:54 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 2787 and work_date between date '2025-01-08' and date '2025-01-21' order by punch_local_at, punch_id
```
