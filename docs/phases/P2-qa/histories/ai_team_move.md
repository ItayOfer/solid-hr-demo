# A support agent who moved into the AI team, with a raise

employee_id **5886**. Fictional person; contact details left out.

## In plain words

Isabel Castillo was hired on 22 April 2024. Until 8 June 2025 Isabel worked as a customer support agent in Customer support at Customer support centre, on rostered shifts. On 9 June 2025 Isabel moved to AI and Automation as an AI operations specialist (reason: ai_team_staffing). Pay went from $43,300 to $48,500 a year, a raise of 12.0%.

The person had 270 scheduled shifts before the move and 0 after it: head-office staff have no rosters. Isabel is still employed. In the lifecycle table the transfer row shows the new department and site but the old manager; the new manager appears from the next event.

## How it fits the story

This is the rollout beat: the AI and Automation team fills partly by transfers from support, each with a raise of about 12%. Before the move the person is rostered at the support centre; after it, in a head-office department, there are no shifts or punches.

## Why this person

Among transfers from customer_support to ai_automation with a raise, the one whose raise is closest to the story's 12%; ties go to the lower employee_id.

```sql
select employee_id
from mart_fct_lifecycle_event
where event_type = 'transfer' and from_department_id = 'customer_support'
  and to_department_id = 'ai_automation' and pay_change_pct > 0
order by abs(pay_change_pct - 0.12), employee_id
limit 1
```

## The tables

### Profile (no contact details)

| employee_id | first_name | last_name | gender | birth_date | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5886 | Isabel | Castillo | female | 1975-10-10 | 2024-04-22 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 5886
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2739 | customer_support | support | support_agent_1 | Customer support agent | 1 | salaried | 5596 | 2024-04-22 | 2025-06-08 |
| 3971 | ai_automation | head_office | ai_operations_specialist_1 | AI operations specialist | 1 | salaried | 1828 | 2025-06-09 | NULL |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 5886 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 5202 | NULL | 41400.00 | 41400.00 | hire | 2024-04-22 | 2025-03-31 |
| 6245 | NULL | 43300.00 | 43300.00 | merit_increase | 2025-04-01 | 2025-06-08 |
| 6562 | NULL | 48500.00 | 48500.00 | transfer | 2025-06-09 | 2026-03-31 |
| 7329 | NULL | 51500.00 | 51500.00 | market_adjustment | 2026-04-01 | NULL |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 5886 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5991 | 2024-04-22 | hire | replacement | NULL | support | customer_support | 5596 | NULL | customer_support | NULL | 1 | NULL | 41400.00 | NULL |
| 7506 | 2025-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 5596 | customer_support | customer_support | 1 | 1 | 41400.00 | 43300.00 | 0.0459 |
| 7913 | 2025-06-09 | transfer | ai_team_staffing | NULL | head_office | ai_automation | 5596 | customer_support | ai_automation | 1 | 1 | 43300.00 | 48500.00 | 0.1201 |
| 9041 | 2026-04-01 | salary_adjustment | market_adjustment | NULL | head_office | ai_automation | 1828 | ai_automation | ai_automation | 1 | 1 | 48500.00 | 51500.00 | 0.0619 |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 5886 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 7053 | vacation | 2024-07-03 | 2024-07-03 | 1 | approved |
| 8335 | vacation | 2024-11-25 | 2024-11-29 | 4 | approved |
| 8389 | vacation | 2024-12-09 | 2024-12-09 | 1 | approved |
| 9109 | vacation | 2025-02-07 | 2025-02-11 | 3 | approved |
| 10244 | vacation | 2025-05-05 | 2025-05-09 | 5 | approved |
| 11946 | vacation | 2025-08-29 | 2025-08-29 | 1 | approved |
| 14600 | sick | 2026-02-11 | 2026-02-20 | 7 | approved |
| 14996 | vacation | 2026-03-27 | 2026-03-27 | 1 | approved |
| 16729 | vacation | 2026-09-28 | 2026-10-02 | 5 | approved |
| 17291 | vacation | 2026-11-23 | 2026-11-27 | 4 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 5886 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-04-01 | support | customer_support | support_agent_1 | 5596 | 9 | 7 | 56.00 | 55.76 | 0.00 | 0 | 0 | 0 | 0 | 0 | 41400.00 |
| 2024-05-01 | support | customer_support | support_agent_1 | 5596 | 31 | 22 | 176.00 | 174.79 | 0.00 | 0 | 0 | 0 | 0 | 1 | 41400.00 |
| 2024-06-01 | support | customer_support | support_agent_1 | 5596 | 30 | 19 | 152.00 | 151.51 | 0.00 | 0 | 0 | 0 | 0 | 2 | 41400.00 |
| 2024-07-01 | support | customer_support | support_agent_1 | 5596 | 31 | 21 | 168.00 | 167.13 | 0.00 | 0 | 1 | 0 | 0 | 3 | 41400.00 |
| 2024-08-01 | support | customer_support | support_agent_1 | 5596 | 31 | 22 | 176.00 | 175.00 | 0.00 | 0 | 0 | 0 | 0 | 4 | 41400.00 |
| 2024-09-01 | support | customer_support | support_agent_1 | 5596 | 30 | 20 | 160.00 | 159.33 | 0.00 | 0 | 0 | 0 | 0 | 5 | 41400.00 |
| 2024-10-01 | support | customer_support | support_agent_1 | 5596 | 31 | 23 | 184.00 | 183.25 | 0.00 | 0 | 0 | 0 | 0 | 6 | 41400.00 |
| 2024-11-01 | support | customer_support | support_agent_1 | 5596 | 30 | 15 | 120.00 | 119.60 | 0.00 | 0 | 4 | 0 | 0 | 7 | 41400.00 |
| 2024-12-01 | support | customer_support | support_agent_1 | 5596 | 31 | 20 | 160.00 | 158.88 | 0.00 | 0 | 1 | 0 | 0 | 8 | 41400.00 |
| 2025-01-01 | support | customer_support | support_agent_1 | 5596 | 31 | 21 | 168.00 | 167.16 | 0.00 | 0 | 0 | 0 | 0 | 9 | 41400.00 |
| 2025-02-01 | support | customer_support | support_agent_1 | 5596 | 28 | 16 | 128.00 | 127.19 | 0.00 | 0 | 3 | 0 | 0 | 10 | 41400.00 |
| 2025-03-01 | support | customer_support | support_agent_1 | 5596 | 31 | 21 | 168.00 | 167.10 | 0.00 | 0 | 0 | 0 | 0 | 11 | 41400.00 |
| 2025-04-01 | support | customer_support | support_agent_1 | 5596 | 30 | 22 | 176.00 | 175.20 | 0.00 | 0 | 0 | 0 | 0 | 12 | 43300.00 |
| 2025-05-01 | support | customer_support | support_agent_1 | 5596 | 31 | 16 | 128.00 | 127.50 | 0.00 | 0 | 5 | 0 | 0 | 13 | 43300.00 |
| 2025-06-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 30 | 5 | 40.00 | 39.87 | 0.00 | 0 | 0 | 0 | 0 | 14 | 48500.00 |
| 2025-07-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 15 | 48500.00 |
| 2025-08-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 1 | 0 | 0 | 16 | 48500.00 |
| 2025-09-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 17 | 48500.00 |
| 2025-10-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 18 | 48500.00 |
| 2025-11-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 19 | 48500.00 |
| 2025-12-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 20 | 48500.00 |
| 2026-01-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 21 | 48500.00 |
| 2026-02-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 28 | 0 | 0.00 | 0.00 | 0.00 | 7 | 0 | 0 | 0 | 22 | 48500.00 |
| 2026-03-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 1 | 0 | 0 | 23 | 48500.00 |
| 2026-04-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 24 | 51500.00 |
| 2026-05-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 25 | 51500.00 |
| 2026-06-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 26 | 51500.00 |
| 2026-07-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 27 | 51500.00 |
| 2026-08-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 28 | 51500.00 |
| 2026-09-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 3 | 0 | 0 | 29 | 51500.00 |
| 2026-10-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 2 | 0 | 0 | 30 | 51500.00 |
| 2026-11-01 | head_office | ai_automation | ai_operations_specialist_1 | 1828 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 4 | 0 | 0 | 31 | 51500.00 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 5886 order by month_start_date
```

### Days 2025-06-02 to 2025-06-15

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-06-02 | support | customer_support | true | manual | 8.00 | 07:56:56 | 16:24:15 | 2 | 7.96 | 0.00 | 0 | false | false | NULL |
| 2025-06-03 | support | customer_support | true | manual | 8.00 | 07:53:14 | 16:20:11 | 2 | 7.95 | 0.00 | 0 | false | false | NULL |
| 2025-06-04 | support | customer_support | true | manual | 8.00 | 07:56:59 | 16:26:43 | 2 | 8.00 | 0.00 | 0 | false | false | NULL |
| 2025-06-05 | support | customer_support | true | manual | 8.00 | 07:57:51 | 16:26:49 | 2 | 7.98 | 0.00 | 0 | false | false | NULL |
| 2025-06-06 | support | customer_support | true | manual | 8.00 | 07:53:07 | 16:22:06 | 2 | 7.98 | 0.00 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 5886 and work_date between date '2025-06-02' and date '2025-06-15' order by work_date
```

### Punches 2025-06-02 to 2025-06-15

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 858386 | support | 434950 | SUP-TC-01 | in | 2025-06-02 07:56:56 | false | false | false |
| 858842 | support | 434950 | SUP-TC-02 | out | 2025-06-02 16:24:15 | false | false | false |
| 859325 | support | 435475 | SUP-TC-01 | in | 2025-06-03 07:53:14 | false | false | false |
| 859811 | support | 435475 | SUP-TC-02 | out | 2025-06-03 16:20:11 | false | false | false |
| 860467 | support | 436011 | SUP-TC-02 | in | 2025-06-04 07:56:59 | false | false | false |
| 860954 | support | 436011 | SUP-TC-01 | out | 2025-06-04 16:26:43 | false | false | false |
| 861534 | support | 436543 | SUP-TC-02 | in | 2025-06-05 07:57:51 | false | false | false |
| 862001 | support | 436543 | SUP-TC-02 | out | 2025-06-05 16:26:49 | false | false | false |
| 862461 | support | 437071 | SUP-TC-02 | in | 2025-06-06 07:53:07 | false | false | false |
| 862988 | support | 437071 | SUP-TC-02 | out | 2025-06-06 16:22:06 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 5886 and work_date between date '2025-06-02' and date '2025-06-15' order by punch_local_at, punch_id
```
