# A support agent who moved into the AI team, with a raise

employee_id **2489**. Fictional person; contact details left out.

## In plain words

Naomi Silva was hired on 5 February 2015. Until 12 January 2025 Naomi worked as a senior customer support agent in Customer support at Customer support centre, on rostered shifts. On 13 January 2025 Naomi moved to AI and Automation as an AI operations specialist (reason: ai_team_staffing). Pay went from $46,500 to $52,100 a year, a raise of 12.0%. A promotion followed on 25 April 2025 (+18.4%).

The person had 482 scheduled shifts before the move and 0 after it: head-office staff have no rosters. Naomi is still employed. In the lifecycle table the transfer row shows the new department and site but the old manager; the new manager appears from the next event.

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
| 2489 | Naomi | Silva | female | 1990-04-09 | 2015-02-05 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, gender, birth_date, hire_date, exit_date, exit_type, exit_reason from core_employees where employee_id = 2489
```

### Assignments

| assignment_id | department_id | site_id | job_id | job_title | job_level | pay_basis | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 94 | customer_support | support | support_agent_1 | Customer support agent | 1 | salaried | 1140 | 2015-02-05 | 2021-03-18 |
| 682 | customer_support | support | support_agent_2 | Senior customer support agent | 2 | salaried | 1140 | 2021-03-19 | 2025-01-12 |
| 3415 | ai_automation | head_office | ai_operations_specialist_1 | AI operations specialist | 1 | salaried | 4253 | 2025-01-13 | 2025-04-24 |
| 3777 | ai_automation | head_office | ai_automation_engineer_2 | AI automation engineer | 2 | salaried | 4253 | 2025-04-25 | NULL |

```sql
select a.assignment_id, a.department_id, d.site_id, a.job_id, j.job_title, j.job_level, j.pay_basis, a.manager_employee_id, a.valid_from_date, a.valid_to_date from core_assignments as a join core_departments as d on d.department_id = a.department_id join core_jobs as j on j.job_id = a.job_id where a.employee_id = 2489 order by a.valid_from_date, a.assignment_id
```

### Pay periods

| compensation_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 157 | NULL | 29600.00 | 29600.00 | hire | 2015-02-05 | 2016-03-31 |
| 294 | NULL | 30300.00 | 30300.00 | merit_increase | 2016-04-01 | 2017-03-31 |
| 412 | NULL | 31700.00 | 31700.00 | merit_increase | 2017-04-01 | 2018-03-31 |
| 565 | NULL | 32400.00 | 32400.00 | merit_increase | 2018-04-01 | 2019-03-31 |
| 782 | NULL | 33700.00 | 33700.00 | merit_increase | 2019-04-01 | 2020-03-31 |
| 1090 | NULL | 34800.00 | 34800.00 | merit_increase | 2020-04-01 | 2021-03-18 |
| 1490 | NULL | 40100.00 | 40100.00 | promotion | 2021-03-19 | 2021-03-31 |
| 1557 | NULL | 41100.00 | 41100.00 | merit_increase | 2021-04-01 | 2022-03-31 |
| 2232 | NULL | 42100.00 | 42100.00 | merit_increase | 2022-04-01 | 2023-03-31 |
| 3232 | NULL | 44800.00 | 44800.00 | market_adjustment | 2023-04-01 | 2024-03-31 |
| 4457 | NULL | 46500.00 | 46500.00 | merit_increase | 2024-04-01 | 2025-01-12 |
| 5577 | NULL | 52100.00 | 52100.00 | transfer | 2025-01-13 | 2025-03-31 |
| 5744 | NULL | 53200.00 | 53200.00 | merit_increase | 2025-04-01 | 2025-04-24 |
| 6496 | NULL | 63000.00 | 63000.00 | promotion | 2025-04-25 | NULL |

```sql
select compensation_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation where employee_id = 2489 order by valid_from_date, compensation_id
```

### Lifecycle events

| lifecycle_event_id | event_date | event_type | event_reason | is_voluntary_exit | site_id | department_id | manager_employee_id | from_department_id | to_department_id | old_job_level | new_job_level | old_annualized_pay_usd | new_annualized_pay_usd | pay_change_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 162 | 2015-02-05 | hire | new_position | NULL | support | customer_support | 1140 | NULL | customer_support | NULL | 1 | NULL | 29600.00 | NULL |
| 309 | 2016-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 1140 | customer_support | customer_support | 1 | 1 | 29600.00 | 30300.00 | 0.0236 |
| 434 | 2017-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 1140 | customer_support | customer_support | 1 | 1 | 30300.00 | 31700.00 | 0.0462 |
| 597 | 2018-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 1140 | customer_support | customer_support | 1 | 1 | 31700.00 | 32400.00 | 0.0221 |
| 832 | 2019-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 1140 | customer_support | customer_support | 1 | 1 | 32400.00 | 33700.00 | 0.0401 |
| 1154 | 2020-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 1140 | customer_support | customer_support | 1 | 1 | 33700.00 | 34800.00 | 0.0326 |
| 1572 | 2021-03-19 | promotion | career_progression | NULL | support | customer_support | 1140 | customer_support | customer_support | 1 | 2 | 34800.00 | 40100.00 | 0.1523 |
| 1641 | 2021-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 1140 | customer_support | customer_support | 2 | 2 | 40100.00 | 41100.00 | 0.0249 |
| 2345 | 2022-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 1140 | customer_support | customer_support | 2 | 2 | 41100.00 | 42100.00 | 0.0243 |
| 3490 | 2023-04-01 | salary_adjustment | market_adjustment | NULL | support | customer_support | 1140 | customer_support | customer_support | 2 | 2 | 42100.00 | 44800.00 | 0.0641 |
| 5209 | 2024-04-01 | salary_adjustment | merit_increase | NULL | support | customer_support | 1140 | customer_support | customer_support | 2 | 2 | 44800.00 | 46500.00 | 0.0379 |
| 6698 | 2025-01-13 | transfer | ai_team_staffing | NULL | head_office | ai_automation | 1140 | customer_support | ai_automation | 2 | 1 | 46500.00 | 52100.00 | 0.1204 |
| 6989 | 2025-04-01 | salary_adjustment | merit_increase | NULL | head_office | ai_automation | 4253 | ai_automation | ai_automation | 1 | 1 | 52100.00 | 53200.00 | 0.0211 |
| 7816 | 2025-04-25 | promotion | career_progression | NULL | head_office | ai_automation | 4253 | ai_automation | ai_automation | 1 | 2 | 53200.00 | 63000.00 | 0.1842 |
| 8653 | 2026-04-01 | salary_adjustment | merit_increase | NULL | head_office | ai_automation | 4253 | ai_automation | ai_automation | 2 | 2 | 63000.00 | 63000.00 | 0.0000 |

```sql
select lifecycle_event_id, event_date, event_type, event_reason, is_voluntary_exit, site_id, department_id, manager_employee_id, from_department_id, to_department_id, old_job_level, new_job_level, old_annualized_pay_usd, new_annualized_pay_usd, pay_change_pct from mart_fct_lifecycle_event where employee_id = 2489 order by event_date, lifecycle_event_id
```

### Leave requests

| leave_request_id | leave_type_id | start_date | end_date | leave_days | request_status |
| --- | --- | --- | --- | --- | --- |
| 124 | vacation | 2023-01-30 | 2023-02-03 | 5 | approved |
| 292 | vacation | 2023-02-10 | 2023-02-10 | 1 | approved |
| 1114 | sick | 2023-02-27 | 2023-03-06 | 6 | approved |
| 1999 | vacation | 2023-07-11 | 2023-07-11 | 1 | approved |
| 3320 | vacation | 2023-09-11 | 2023-09-15 | 5 | approved |
| 3816 | vacation | 2023-10-31 | 2023-11-01 | 2 | approved |
| 5644 | vacation | 2024-03-25 | 2024-03-25 | 1 | approved |
| 6992 | sick | 2024-06-17 | 2024-06-18 | 2 | approved |
| 6765 | vacation | 2024-06-20 | 2024-06-21 | 2 | approved |
| 6622 | vacation | 2024-06-24 | 2024-06-28 | 5 | approved |
| 6845 | vacation | 2024-07-29 | 2024-08-02 | 5 | approved |
| 8447 | vacation | 2024-10-21 | 2024-10-21 | 1 | rejected |
| 8930 | vacation | 2025-01-27 | 2025-01-31 | 5 | approved |
| 11262 | vacation | 2025-07-09 | 2025-07-10 | 2 | approved |
| 12965 | sick | 2025-09-30 | 2025-10-02 | 3 | approved |
| 12576 | vacation | 2025-10-20 | 2025-10-21 | 2 | approved |
| 12749 | vacation | 2025-11-03 | 2025-11-07 | 5 | approved |
| 13155 | vacation | 2025-12-22 | 2025-12-22 | 1 | approved |
| 13956 | vacation | 2026-02-02 | 2026-02-06 | 5 | approved |
| 14573 | vacation | 2026-03-09 | 2026-03-11 | 3 | approved |
| 15029 | vacation | 2026-05-11 | 2026-05-15 | 5 | approved |

```sql
select leave_request_id, leave_type_id, start_date, end_date, leave_days, request_status from core_leave_requests where employee_id = 2489 order by start_date, leave_request_id
```

### Hours, overtime and leave by month

| month_start_date | site_id | department_id | job_id | manager_employee_id | employed_days | scheduled_shift_days | scheduled_hours | worked_hours | overtime_hours | sick_leave_days | vacation_leave_days | unpaid_leave_days | current_overtime_streak_weeks | months_since_last_promotion | annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-01-01 | support | customer_support | support_agent_2 | 1140 | 31 | 18 | 144.00 | 135.50 | 0.00 | 0 | 2 | 0 | 0 | 22 | 42100.00 |
| 2023-02-01 | support | customer_support | support_agent_2 | 1140 | 28 | 15 | 120.00 | 103.47 | 0.00 | 2 | 4 | 0 | 0 | 23 | 42100.00 |
| 2023-03-01 | support | customer_support | support_agent_2 | 1140 | 31 | 23 | 184.00 | 151.36 | 0.00 | 4 | 0 | 0 | 0 | 24 | 42100.00 |
| 2023-04-01 | support | customer_support | support_agent_2 | 1140 | 30 | 20 | 160.00 | 159.25 | 0.00 | 0 | 0 | 0 | 0 | 25 | 44800.00 |
| 2023-05-01 | support | customer_support | support_agent_2 | 1140 | 31 | 22 | 176.00 | 175.46 | 0.00 | 0 | 0 | 0 | 0 | 26 | 44800.00 |
| 2023-06-01 | support | customer_support | support_agent_2 | 1140 | 30 | 21 | 168.00 | 166.67 | 0.00 | 0 | 0 | 0 | 0 | 27 | 44800.00 |
| 2023-07-01 | support | customer_support | support_agent_2 | 1140 | 31 | 19 | 152.00 | 143.13 | 0.00 | 0 | 1 | 0 | 0 | 28 | 44800.00 |
| 2023-08-01 | support | customer_support | support_agent_2 | 1140 | 31 | 23 | 184.00 | 174.93 | 0.00 | 0 | 0 | 0 | 0 | 29 | 44800.00 |
| 2023-09-01 | support | customer_support | support_agent_2 | 1140 | 30 | 15 | 120.00 | 111.37 | 0.00 | 0 | 5 | 0 | 0 | 30 | 44800.00 |
| 2023-10-01 | support | customer_support | support_agent_2 | 1140 | 31 | 21 | 168.00 | 166.81 | 0.00 | 0 | 1 | 0 | 0 | 31 | 44800.00 |
| 2023-11-01 | support | customer_support | support_agent_2 | 1140 | 30 | 19 | 152.00 | 151.35 | 0.00 | 0 | 1 | 0 | 0 | 32 | 44800.00 |
| 2023-12-01 | support | customer_support | support_agent_2 | 1140 | 31 | 20 | 160.00 | 159.39 | 0.00 | 0 | 0 | 0 | 0 | 33 | 44800.00 |
| 2024-01-01 | support | customer_support | support_agent_2 | 1140 | 31 | 21 | 168.00 | 166.69 | 0.00 | 0 | 0 | 0 | 0 | 34 | 44800.00 |
| 2024-02-01 | support | customer_support | support_agent_2 | 1140 | 29 | 20 | 160.00 | 159.27 | 0.00 | 0 | 0 | 0 | 0 | 35 | 44800.00 |
| 2024-03-01 | support | customer_support | support_agent_2 | 1140 | 31 | 20 | 160.00 | 151.39 | 0.00 | 0 | 1 | 0 | 0 | 36 | 44800.00 |
| 2024-04-01 | support | customer_support | support_agent_2 | 1140 | 30 | 22 | 176.00 | 175.34 | 0.00 | 0 | 0 | 0 | 0 | 37 | 46500.00 |
| 2024-05-01 | support | customer_support | support_agent_2 | 1140 | 31 | 22 | 176.00 | 175.34 | 0.00 | 0 | 0 | 0 | 0 | 38 | 46500.00 |
| 2024-06-01 | support | customer_support | support_agent_2 | 1140 | 30 | 12 | 96.00 | 79.34 | 0.00 | 2 | 7 | 0 | 0 | 39 | 46500.00 |
| 2024-07-01 | support | customer_support | support_agent_2 | 1140 | 31 | 19 | 152.00 | 150.89 | 0.00 | 0 | 3 | 0 | 0 | 40 | 46500.00 |
| 2024-08-01 | support | customer_support | support_agent_2 | 1140 | 31 | 20 | 160.00 | 158.09 | 0.00 | 0 | 2 | 0 | 0 | 41 | 46500.00 |
| 2024-09-01 | support | customer_support | support_agent_2 | 1140 | 30 | 20 | 160.00 | 151.18 | 0.00 | 0 | 0 | 0 | 0 | 42 | 46500.00 |
| 2024-10-01 | support | customer_support | support_agent_2 | 1140 | 31 | 23 | 184.00 | 182.37 | 0.00 | 0 | 0 | 0 | 0 | 43 | 46500.00 |
| 2024-11-01 | support | customer_support | support_agent_2 | 1140 | 30 | 19 | 152.00 | 151.37 | 0.00 | 0 | 0 | 0 | 0 | 44 | 46500.00 |
| 2024-12-01 | support | customer_support | support_agent_2 | 1140 | 31 | 21 | 168.00 | 167.20 | 0.00 | 0 | 0 | 0 | 0 | 45 | 46500.00 |
| 2025-01-01 | head_office | ai_automation | ai_operations_specialist_1 | 4253 | 31 | 7 | 56.00 | 54.98 | 0.00 | 0 | 5 | 0 | 0 | 46 | 52100.00 |
| 2025-02-01 | head_office | ai_automation | ai_operations_specialist_1 | 4253 | 28 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 47 | 52100.00 |
| 2025-03-01 | head_office | ai_automation | ai_operations_specialist_1 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 48 | 52100.00 |
| 2025-04-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 0 | 63000.00 |
| 2025-05-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 1 | 63000.00 |
| 2025-06-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 2 | 63000.00 |
| 2025-07-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 2 | 0 | 0 | 3 | 63000.00 |
| 2025-08-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 4 | 63000.00 |
| 2025-09-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 30 | 0 | 0.00 | 0.00 | 0.00 | 1 | 0 | 0 | 0 | 5 | 63000.00 |
| 2025-10-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 2 | 2 | 0 | 0 | 6 | 63000.00 |
| 2025-11-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 5 | 0 | 0 | 7 | 63000.00 |
| 2025-12-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 1 | 0 | 0 | 8 | 63000.00 |
| 2026-01-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 9 | 63000.00 |
| 2026-02-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 28 | 0 | 0.00 | 0.00 | 0.00 | 0 | 5 | 0 | 0 | 10 | 63000.00 |
| 2026-03-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 3 | 0 | 0 | 11 | 63000.00 |
| 2026-04-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 12 | 63000.00 |
| 2026-05-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 5 | 0 | 0 | 13 | 63000.00 |
| 2026-06-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 14 | 63000.00 |
| 2026-07-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 15 | 63000.00 |
| 2026-08-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 16 | 63000.00 |
| 2026-09-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 17 | 63000.00 |
| 2026-10-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 31 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 18 | 63000.00 |
| 2026-11-01 | head_office | ai_automation | ai_automation_engineer_2 | 4253 | 30 | 0 | 0.00 | 0.00 | 0.00 | 0 | 0 | 0 | 0 | 19 | 63000.00 |

```sql
select month_start_date, site_id, department_id, job_id, manager_employee_id, employed_days, scheduled_shift_days, scheduled_hours, worked_hours, overtime_hours, sick_leave_days, vacation_leave_days, unpaid_leave_days, current_overtime_streak_weeks, months_since_last_promotion, annualized_pay_usd from mart_fct_employee_month where employee_id = 2489 order by month_start_date
```

### Days 2025-01-06 to 2025-01-19

| work_date | site_id | department_id | is_scheduled | shift_planning_method | scheduled_hours | first_clock_in_time | last_clock_out_time | punch_count | worked_hours | overtime_hours | late_minutes | is_missing_clock_out | is_on_leave | leave_type_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-01-06 | support | customer_support | true | manual | 8.00 | 08:26:05 | 16:28:50 | 2 | 7.55 | 0.00 | 26 | false | false | NULL |
| 2025-01-07 | support | customer_support | true | manual | 8.00 | 08:24:20 | 16:29:23 | 2 | 7.58 | 0.00 | 24 | false | false | NULL |
| 2025-01-08 | support | customer_support | true | manual | 8.00 | 07:57:39 | 16:27:09 | 2 | 7.99 | 0.00 | 0 | false | false | NULL |
| 2025-01-09 | support | customer_support | true | manual | 8.00 | 07:56:26 | 16:25:21 | 2 | 7.98 | 0.00 | 0 | false | false | NULL |
| 2025-01-10 | support | customer_support | true | manual | 8.00 | 07:56:39 | 16:23:07 | 2 | 7.94 | 0.00 | 0 | false | false | NULL |

```sql
select work_date, site_id, department_id, is_scheduled, shift_planning_method, scheduled_hours, first_clock_in_time, last_clock_out_time, punch_count, worked_hours, overtime_hours, late_minutes, is_missing_clock_out, is_on_leave, leave_type_id from mart_fct_employee_day where employee_id = 2489 and work_date between date '2025-01-06' and date '2025-01-19' order by work_date
```

### Punches 2025-01-06 to 2025-01-19

| punch_id | site_id | shift_id | device_id | punch_type | punch_local_at | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 712965 | support | 360659 | SUP-TC-01 | in | 2025-01-06 08:26:05 | false | false | true |
| 713429 | support | 360659 | SUP-TC-01 | out | 2025-01-06 16:28:50 | false | false | false |
| 714066 | support | 361208 | SUP-TC-02 | in | 2025-01-07 08:24:20 | false | false | true |
| 714540 | support | 361208 | SUP-TC-01 | out | 2025-01-07 16:29:23 | false | false | false |
| 715141 | support | 361777 | SUP-TC-02 | in | 2025-01-08 07:57:39 | false | false | false |
| 715654 | support | 361777 | SUP-TC-02 | out | 2025-01-08 16:27:09 | false | false | false |
| 716225 | support | 362351 | SUP-TC-01 | in | 2025-01-09 07:56:26 | false | false | false |
| 716767 | support | 362351 | SUP-TC-02 | out | 2025-01-09 16:25:21 | false | false | false |
| 717342 | support | 362933 | SUP-TC-01 | in | 2025-01-10 07:56:39 | false | false | false |
| 717825 | support | 362933 | SUP-TC-01 | out | 2025-01-10 16:23:07 | false | false | false |

```sql
select punch_id, site_id, shift_id, device_id, punch_type, punch_local_at, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches where employee_id = 2489 and work_date between date '2025-01-06' and date '2025-01-19' order by punch_local_at, punch_id
```
