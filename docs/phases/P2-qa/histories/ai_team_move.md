# A support agent who moved into the AI team, with a raise

employee_id **5892**. Fictional person; contact details left out.

## In plain words

Priya Dubois was hired on 5 April 2024. Until 8 June 2025 Priya worked as a customer support agent in Customer support at Customer support centre, on rostered shifts. On 9 June 2025 Priya moved to AI and Automation as an AI operations specialist (reason: ai_team_staffing). Pay went from $41,000 to $45,900 a year, a raise of 11.9%.

The daily data starts on 1 January 2023. From 5 April 2024 to the move the person had 286 scheduled shifts, and 0 after it: head-office staff have no rosters. Priya is still employed. In the lifecycle table the transfer row shows the new department and site but the old manager; the new manager appears from the next event.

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
| 5892 | Priya | Dubois | female | 1998-03-25 | 2024-04-05 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 5892
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2541 | customer_support | support | support_agent_1 | Customer support agent | 1 | salaried | 4903 | 2024-04-05 | 2025-06-08 |
| 3751 | ai_automation | head_office | ai_operations_specialist_1 | AI operations specialist | 1 | salaried | 4209 | 2025-06-09 | NULL |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 5892 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 5015 | NULL | 40000.00 | 40000.00 | hire | 2024-04-05 | 2025-03-31 |
| 6081 | NULL | 41000.00 | 41000.00 | merit_increase | 2025-04-01 | 2025-06-08 |
| 6398 | NULL | 45900.00 | 45900.00 | transfer | 2025-06-09 | 2026-03-31 |
| 7143 | NULL | 46800.00 | 46800.00 | merit_increase | 2026-04-01 | NULL |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 5892 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5788 | 2024-04-05 | hire | replacement | NULL | support | customer_support | 4903 | NULL | customer_support | NULL | 1 | NULL | 40000.00 | NULL |
| 7341 | 2025-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 4903 | customer_support | customer_support | 1 | 1 | 40000.00 | 41000.00 | 0.0250 |
| 7744 | 2025-06-09 | transfer | ai_team_staffing | NULL | head_office | ai_automation | 4903 | customer_support | ai_automation | 1 | 1 | 41000.00 | 45900.00 | 0.1195 |
| 8861 | 2026-04-01 | salary_adjustment | merit_increase | NULL | head_office | ai_automation | 4209 | ai_automation | ai_automation | 1 | 1 | 45900.00 | 46800.00 | 0.0196 |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 5892 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 6091 | sick | 2024-04-05 | 2024-04-09 | 3 | approved |
| 6272 | vacation | 2024-05-28 | 2024-05-29 | 2 | approved |
| 8189 | vacation | 2024-10-14 | 2024-10-18 | 5 | approved |
| 10546 | vacation | 2025-04-22 | 2025-04-23 | 2 | approved |
| 11548 | vacation | 2025-08-04 | 2025-08-08 | 5 | approved |
| 12704 | vacation | 2025-11-05 | 2025-11-06 | 2 | approved |
| 13247 | vacation | 2025-11-17 | 2025-11-20 | 4 | cancelled |
| 14218 | vacation | 2026-01-26 | 2026-01-30 | 5 | approved |
| 14295 | vacation | 2026-02-23 | 2026-02-27 | 5 | approved |
| 16819 | vacation | 2026-09-08 | 2026-09-08 | 1 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 5892 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-04-01 | support | customer_support | support_agent_1 | 4903 | 26 | 18 | 144.00 | 119.46 | 0.00 | 3 | 0 | 0 | 0 | 0 | 40000.00 |
| 2024-05-01 | support | customer_support | support_agent_1 | 4903 | 31 | 20 | 160.00 | 159.36 | 0.00 | 0 | 2 | 0 | 0 | 1 | 40000.00 |
| 2024-06-01 | support | customer_support | support_agent_1 | 4903 | 30 | 19 | 152.00 | 151.35 | 0.00 | 0 | 0 | 0 | 0 | 2 | 40000.00 |
| 2024-07-01 | support | customer_support | support_agent_1 | 4903 | 31 | 22 | 176.00 | 167.29 | 0.00 | 0 | 0 | 0 | 0 | 3 | 40000.00 |
| 2024-08-01 | support | customer_support | support_agent_1 | 4903 | 31 | 22 | 176.00 | 175.20 | 0.00 | 0 | 0 | 0 | 0 | 4 | 40000.00 |
| 2024-09-01 | support | customer_support | support_agent_1 | 4903 | 30 | 20 | 160.00 | 159.37 | 0.00 | 0 | 0 | 0 | 0 | 5 | 40000.00 |
| 2024-10-01 | support | customer_support | support_agent_1 | 4903 | 31 | 18 | 144.00 | 135.43 | 0.00 | 0 | 5 | 0 | 0 | 6 | 40000.00 |
| 2024-11-01 | support | customer_support | support_agent_1 | 4903 | 30 | 19 | 152.00 | 150.99 | 0.00 | 0 | 0 | 0 | 0 | 7 | 40000.00 |
| 2024-12-01 | support | customer_support | support_agent_1 | 4903 | 31 | 21 | 168.00 | 159.47 | 0.00 | 0 | 0 | 0 | 0 | 8 | 40000.00 |
| 2025-01-01 | support | customer_support | support_agent_1 | 4903 | 31 | 21 | 168.00 | 167.45 | 0.00 | 0 | 0 | 0 | 0 | 9 | 40000.00 |
| 2025-02-01 | support | customer_support | support_agent_1 | 4903 | 28 | 19 | 152.00 | 151.10 | 0.00 | 0 | 0 | 0 | 0 | 10 | 40000.00 |
| 2025-03-01 | support | customer_support | support_agent_1 | 4903 | 31 | 21 | 168.00 | 166.84 | 0.00 | 0 | 0 | 0 | 0 | 11 | 40000.00 |
| 2025-04-01 | support | customer_support | support_agent_1 | 4903 | 30 | 20 | 160.00 | 159.42 | 0.00 | 0 | 2 | 0 | 0 | 12 | 41000.00 |
| 2025-05-01 | support | customer_support | support_agent_1 | 4903 | 31 | 21 | 168.00 | 167.35 | 0.00 | 0 | 0 | 0 | 0 | 13 | 41000.00 |
| 2025-06-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 30 | 5 | 40.00 | 39.78 | 0.00 | 0 | 0 | 0 | 0 | 14 | 45900.00 |
| 2025-07-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 15 | 45900.00 |
| 2025-08-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 5 | 0 | 0 | 16 | 45900.00 |
| 2025-09-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 17 | 45900.00 |
| 2025-10-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 18 | 45900.00 |
| 2025-11-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 2 | 0 | 0 | 19 | 45900.00 |
| 2025-12-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 20 | 45900.00 |
| 2026-01-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 5 | 0 | 0 | 21 | 45900.00 |
| 2026-02-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 28 | 0 | 0.00 | 0.00 | 0.00 | 0 | 5 | 0 | 0 | 22 | 45900.00 |
| 2026-03-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 23 | 45900.00 |
| 2026-04-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 24 | 46800.00 |
| 2026-05-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 25 | 46800.00 |
| 2026-06-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 26 | 46800.00 |
| 2026-07-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 27 | 46800.00 |
| 2026-08-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 28 | 46800.00 |
| 2026-09-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 1 | 0 | 0 | 29 | 46800.00 |
| 2026-10-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 30 | 46800.00 |
| 2026-11-01 | head_office | ai_automation | ai_operations_specialist_1 | 4209 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 31 | 46800.00 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 5892 order by month_start_date
```

### Days 2025-06-02 to 2025-06-15

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-06-02 | support | customer_support | true | manual | 8.00 | 07:55:38 | 16:22:49 | 2 | 7.95 | 0.00 | 0 | false | false | NULL |
| 2025-06-03 | support | customer_support | true | manual | 8.00 | 07:54:55 | 16:21:25 | 2 | 7.94 | 0.00 | 0 | false | false | NULL |
| 2025-06-04 | support | customer_support | true | manual | 8.00 | 07:57:05 | 16:24:06 | 2 | 7.95 | 0.00 | 0 | false | false | NULL |
| 2025-06-05 | support | customer_support | true | manual | 8.00 | 07:56:39 | 16:23:50 | 2 | 7.95 | 0.00 | 0 | false | false | NULL |
| 2025-06-06 | support | customer_support | true | manual | 8.00 | 07:56:29 | 16:25:42 | 2 | 7.99 | 0.00 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 5892 and work_date between date '2025-06-02' and date '2025-06-15' order by work_date
```

### Punches 2025-06-02 to 2025-06-15

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 859067 | support | 435240 | SUP-TC-02 | in | 2025-06-02 07:55:38 | false | false | false |
| 859531 | support | 435240 | SUP-TC-02 | out | 2025-06-02 16:22:49 | false | false | false |
| 860087 | support | 435783 | SUP-TC-02 | in | 2025-06-03 07:54:55 | false | false | false |
| 860564 | support | 435783 | SUP-TC-02 | out | 2025-06-03 16:21:25 | false | false | false |
| 861202 | support | 436311 | SUP-TC-01 | in | 2025-06-04 07:57:05 | false | false | false |
| 861649 | support | 436311 | SUP-TC-02 | out | 2025-06-04 16:24:06 | false | false | false |
| 862240 | support | 436840 | SUP-TC-02 | in | 2025-06-05 07:56:39 | false | false | false |
| 862694 | support | 436840 | SUP-TC-02 | out | 2025-06-05 16:23:50 | false | false | false |
| 863301 | support | 437377 | SUP-TC-02 | in | 2025-06-06 07:56:29 | false | false | false |
| 863799 | support | 437377 | SUP-TC-02 | out | 2025-06-06 16:25:42 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 5892 and work_date between date '2025-06-02' and date '2025-06-15' order by punch_local_at, punch_id
```
