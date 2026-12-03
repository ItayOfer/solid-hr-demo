# A South resignation in employee 4012's team

employee_id **1781**. Fictional person; contact details left out.

## In plain words

Ana Scott was hired on 10 October 2012 and, by the end, worked as a lead fulfilment associate in South picking and packing at South fulfilment centre, reporting to employee 4012. Pay started at $12.05 an hour ($25,064 a year) and ended at $45,011 a year, after 12 changes. The last promotion was on 17 March 2022. By the exit month, 35 months had passed since a promotion.

This is a chronic overtime case. Over January to October 2024 Ana worked 5.7 overtime hours a week, against 3.9 for South's hourly staff as a whole. The longest unbroken run of overtime weeks was 47, and 24 weeks was still running in the exit month. Long runs like this are part of the data, not an error (the longest anywhere is 131 weeks).

Ana resigned on 26 February 2025 (reason: better_pay), while managed by employee 4012.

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
| 1781 | Ana | Scott | female | 1985-12-16 | 2012-10-10 | 2025-02-26 | voluntary | better_pay |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 1781
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 34 | south_picking | south | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 1162 | 2012-10-10 | 2014-01-06 |
| 49 | south_picking | south | fulfilment_associate_1 | Fulfilment associate | 1 | hourly | 2153 | 2014-01-07 | 2015-04-10 |
| 100 | south_picking | south | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 2153 | 2015-04-11 | 2019-08-18 |
| 406 | south_picking | south | fulfilment_associate_2 | Senior fulfilment associate | 2 | hourly | 4012 | 2019-08-19 | 2022-03-16 |
| 1098 | south_picking | south | fulfilment_associate_3 | Lead fulfilment associate | 3 | hourly | 4012 | 2022-03-17 | 2025-02-26 |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 1781 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 53 | 12.05 | NULL | 25064.00 | hire | 2012-10-10 | 2013-03-31 |
| 82 | 12.34 | NULL | 25667.20 | merit_increase | 2013-04-01 | 2015-03-31 |
| 187 | 12.66 | NULL | 26332.80 | merit_increase | 2015-04-01 | 2015-04-10 |
| 221 | 14.21 | NULL | 29556.80 | promotion | 2015-04-11 | 2016-03-31 |
| 259 | 14.54 | NULL | 30243.20 | merit_increase | 2016-04-01 | 2017-03-31 |
| 378 | 14.77 | NULL | 30721.60 | merit_increase | 2017-04-01 | 2018-03-31 |
| 531 | 15.32 | NULL | 31865.60 | merit_increase | 2018-04-01 | 2020-03-31 |
| 1056 | 16.04 | NULL | 33363.20 | merit_increase | 2020-04-01 | 2021-03-31 |
| 1522 | 16.59 | NULL | 34507.20 | merit_increase | 2021-04-01 | 2022-03-16 |
| 2154 | 18.88 | NULL | 39270.40 | promotion | 2022-03-17 | 2022-03-31 |
| 2197 | 19.81 | NULL | 41204.80 | merit_increase | 2022-04-01 | 2023-03-31 |
| 3198 | 21.00 | NULL | 43680.00 | market_adjustment | 2023-04-01 | 2024-03-31 |
| 4434 | 21.64 | NULL | 45011.20 | merit_increase | 2024-04-01 | 2025-02-26 |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 1781 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 55 | 2012-10-10 | hire | new_position | NULL | south | south_picking | 1162 | NULL | south_picking | NULL | 1 | NULL | 25064.00 | NULL |
| 85 | 2013-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 1162 | south_picking | south_picking | 1 | 1 | 25064.00 | 25667.20 | 0.0241 |
| 127 | 2014-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 1 | 1 | 25667.20 | 25667.20 | 0.0000 |
| 194 | 2015-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 1 | 1 | 25667.20 | 26332.80 | 0.0259 |
| 231 | 2015-04-11 | promotion | career_progression | NULL | south | south_picking | 2153 | south_picking | south_picking | 1 | 2 | 26332.80 | 29556.80 | 0.1224 |
| 272 | 2016-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 2 | 2 | 29556.80 | 30243.20 | 0.0232 |
| 397 | 2017-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 2 | 2 | 30243.20 | 30721.60 | 0.0158 |
| 560 | 2018-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 2 | 2 | 30721.60 | 31865.60 | 0.0372 |
| 795 | 2019-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 2153 | south_picking | south_picking | 2 | 2 | 31865.60 | 31865.60 | 0.0000 |
| 1117 | 2020-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 2 | 31865.60 | 33363.20 | 0.0470 |
| 1604 | 2021-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 2 | 33363.20 | 34507.20 | 0.0343 |
| 2265 | 2022-03-17 | promotion | career_progression | NULL | south | south_picking | 4012 | south_picking | south_picking | 2 | 3 | 34507.20 | 39270.40 | 0.1380 |
| 2308 | 2022-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 39270.40 | 41204.80 | 0.0493 |
| 3453 | 2023-04-01 | salary_adjustment | market_adjustment | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 41204.80 | 43680.00 | 0.0601 |
| 5183 | 2024-04-01 | salary_adjustment | merit_increase | NULL | south | south_picking | 4012 | south_picking | south_picking | 3 | 3 | 43680.00 | 45011.20 | 0.0305 |
| 6846 | 2025-02-26 | exit | better_pay | true | south | south_picking | 4012 | south_picking | NULL | 3 | NULL | 45011.20 | NULL | NULL |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 1781 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 1467 | sick | 2023-03-28 | 2023-03-28 | 1 | approved |
| 1878 | vacation | 2023-06-15 | 2023-06-15 | 1 | approved |
| 2848 | vacation | 2023-09-05 | 2023-09-06 | 2 | approved |
| 3184 | vacation | 2023-10-02 | 2023-10-13 | 10 | approved |
| 3669 | unpaid | 2023-10-16 | 2023-10-17 | 2 | approved |
| 3883 | vacation | 2023-11-06 | 2023-11-06 | 1 | rejected |
| 4366 | vacation | 2024-01-16 | 2024-01-19 | 4 | approved |
| 4880 | vacation | 2024-01-22 | 2024-01-22 | 1 | approved |
| 7318 | vacation | 2024-07-23 | 2024-07-26 | 4 | rejected |
| 7834 | vacation | 2024-09-03 | 2024-09-06 | 4 | approved |
| 8077 | vacation | 2024-10-14 | 2024-10-15 | 2 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 1781 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 180.20 | 20.20 | 0 | 0 | 0 | 4 | 10 | 41204.80 |
| 2023-02-01 | south | south_picking | fulfilment_associate_3 | 4012 | 28 | 18 | 144.00 | 163.90 | 19.90 | 0 | 0 | 0 | 8 | 11 | 41204.80 |
| 2023-03-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 23 | 184.00 | 199.95 | 23.95 | 1 | 0 | 0 | 12 | 12 | 41204.80 |
| 2023-04-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 22 | 176.00 | 203.00 | 27.00 | 0 | 0 | 0 | 17 | 13 | 43680.00 |
| 2023-05-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 195.70 | 27.70 | 0 | 0 | 0 | 21 | 14 | 43680.00 |
| 2023-06-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 20 | 160.00 | 185.55 | 25.55 | 0 | 1 | 0 | 25 | 15 | 43680.00 |
| 2023-07-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 199.85 | 31.85 | 0 | 0 | 0 | 30 | 16 | 43680.00 |
| 2023-08-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 202.55 | 26.55 | 0 | 0 | 0 | 34 | 17 | 43680.00 |
| 2023-09-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 20 | 160.00 | 177.05 | 25.05 | 0 | 2 | 0 | 38 | 18 | 43680.00 |
| 2023-10-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 13 | 104.00 | 124.00 | 20.00 | 0 | 10 | 2 | 3 | 19 | 43680.00 |
| 2023-11-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 21 | 168.00 | 207.95 | 39.95 | 0 | 0 | 0 | 7 | 20 | 43680.00 |
| 2023-12-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 23 | 184.00 | 231.25 | 47.25 | 0 | 0 | 0 | 12 | 21 | 43680.00 |
| 2024-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 18 | 144.00 | 162.00 | 18.00 | 0 | 5 | 0 | 16 | 22 | 43680.00 |
| 2024-02-01 | south | south_picking | fulfilment_associate_3 | 4012 | 29 | 20 | 160.00 | 178.95 | 18.95 | 0 | 0 | 0 | 20 | 23 | 43680.00 |
| 2024-03-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 189.10 | 21.10 | 0 | 0 | 0 | 25 | 24 | 43680.00 |
| 2024-04-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 22 | 176.00 | 198.10 | 22.10 | 0 | 0 | 0 | 29 | 25 | 45011.20 |
| 2024-05-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 201.80 | 25.80 | 0 | 0 | 0 | 33 | 26 | 45011.20 |
| 2024-06-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 19 | 152.00 | 168.20 | 24.20 | 0 | 0 | 0 | 38 | 27 | 45011.20 |
| 2024-07-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 196.50 | 28.50 | 0 | 0 | 0 | 42 | 28 | 45011.20 |
| 2024-08-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 22 | 176.00 | 207.30 | 31.30 | 0 | 0 | 0 | 46 | 29 | 45011.20 |
| 2024-09-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 16 | 128.00 | 150.05 | 22.05 | 0 | 4 | 0 | 3 | 30 | 45011.20 |
| 2024-10-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 21 | 168.00 | 204.35 | 36.35 | 0 | 2 | 0 | 7 | 31 | 45011.20 |
| 2024-11-01 | south | south_picking | fulfilment_associate_3 | 4012 | 30 | 23 | 184.00 | 239.70 | 55.70 | 0 | 0 | 0 | 11 | 32 | 45011.20 |
| 2024-12-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 23 | 184.00 | 240.35 | 56.35 | 0 | 0 | 0 | 16 | 33 | 45011.20 |
| 2025-01-01 | south | south_picking | fulfilment_associate_3 | 4012 | 31 | 20 | 160.00 | 180.20 | 20.20 | 0 | 0 | 0 | 20 | 34 | 45011.20 |
| 2025-02-01 | south | south_picking | fulfilment_associate_3 | 4012 | 26 | 19 | 152.00 | 172.95 | 20.95 | 0 | 0 | 0 | 24 | 35 | 45011.20 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 1781 order by month_start_date
```

### Days 2025-02-13 to 2025-02-26

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-02-14 | south | south_picking | true | manual | 8.00 | 11:53:46 | 21:11:46 | 2 | 8.80 | 0.80 | 0 | false | false | NULL |
| 2025-02-15 | south | south_picking | true | manual | 8.00 | 11:55:21 | 21:28:21 | 2 | 9.05 | 1.05 | 0 | false | false | NULL |
| 2025-02-16 | south | south_picking | true | manual | 8.00 | 11:54:52 | 21:24:52 | 2 | 9.00 | 1.00 | 0 | false | false | NULL |
| 2025-02-18 | south | south_picking | true | manual | 8.00 | 11:55:14 | 21:19:14 | 2 | 8.90 | 0.90 | 0 | false | false | NULL |
| 2025-02-19 | south | south_picking | true | manual | 8.00 | 11:56:53 | 21:44:53 | 2 | 9.30 | 1.30 | 0 | false | false | NULL |
| 2025-02-22 | south | south_picking | true | manual | 8.00 | 11:56:25 | 21:32:25 | 2 | 9.10 | 1.10 | 0 | false | false | NULL |
| 2025-02-23 | south | south_picking | true | manual | 8.00 | 11:58:13 | 21:19:13 | 2 | 8.85 | 0.85 | 0 | false | false | NULL |
| 2025-02-24 | south | south_picking | true | manual | 8.00 | 11:53:14 | 21:44:14 | 2 | 9.35 | 1.35 | 0 | false | false | NULL |
| 2025-02-25 | south | south_picking | true | manual | 8.00 | 11:57:18 | 20:51:18 | 2 | 8.40 | 0.40 | 0 | false | false | NULL |
| 2025-02-26 | south | south_picking | true | manual | 8.00 | 11:58:20 | 21:34:20 | 2 | 9.10 | 1.10 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 1781 and work_date between date '2025-02-13' and date '2025-02-26' order by work_date
```

### Punches 2025-02-13 to 2025-02-26

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 751664 | south | 380232 | S-TC-03 | in | 2025-02-14 11:53:46 | false | false | false |
| 752298 | south | 380232 | S-TC-01 | out | 2025-02-14 21:11:46 | false | false | false |
| 752712 | south | 380788 | S-TC-03 | in | 2025-02-15 11:55:21 | false | false | false |
| 753228 | south | 380788 | S-TC-04 | out | 2025-02-15 21:28:21 | false | false | false |
| 753597 | south | 381246 | S-TC-02 | in | 2025-02-16 11:54:52 | false | false | false |
| 754079 | south | 381246 | S-TC-04 | out | 2025-02-16 21:24:52 | false | false | false |
| 754535 | south | 381684 | S-TC-02 | in | 2025-02-18 11:55:14 | false | false | false |
| 755090 | south | 381684 | S-TC-03 | out | 2025-02-18 21:19:14 | false | false | false |
| 755617 | south | 382200 | S-TC-03 | in | 2025-02-19 11:56:53 | false | false | false |
| 756140 | south | 382200 | S-TC-03 | out | 2025-02-19 21:44:53 | false | false | false |
| 758709 | south | 383806 | S-TC-01 | in | 2025-02-22 11:56:25 | false | false | false |
| 759166 | south | 383806 | S-TC-03 | out | 2025-02-22 21:32:25 | false | false | false |
| 759664 | south | 384255 | S-TC-01 | in | 2025-02-23 11:58:13 | false | false | false |
| 760080 | south | 384255 | S-TC-02 | out | 2025-02-23 21:19:13 | false | false | false |
| 760528 | south | 384725 | S-TC-02 | in | 2025-02-24 11:53:14 | false | false | false |
| 761215 | south | 384725 | S-TC-04 | out | 2025-02-24 21:44:14 | false | false | false |
| 761708 | south | 385273 | S-TC-03 | in | 2025-02-25 11:57:18 | false | false | false |
| 762185 | south | 385273 | S-TC-01 | out | 2025-02-25 20:51:18 | false | false | false |
| 762762 | south | 385800 | S-TC-01 | in | 2025-02-26 11:58:20 | false | false | false |
| 763280 | south | 385800 | S-TC-04 | out | 2025-02-26 21:34:20 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 1781 and work_date between date '2025-02-13' and date '2025-02-26' order by punch_local_at, punch_id
```
