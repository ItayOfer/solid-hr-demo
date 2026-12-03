# core_assignments

Where each person sat in the organization over time: department (and so site), job and direct manager, one row per unchanged period, from the hire date (before 2023 too).

Shown: 20 of 5,384 rows, picked by a seeded hash of the primary key (assignment_id). Columns in spec order. Contact details are the generator's fictional ones.

| assignment_id | employee_id | department_id | job_id | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 263 | 1140 | customer_support | support_team_lead_4 | 3582 | 2018-06-27 | NULL |
| 568 | 4223 | north_shipping | fulfilment_associate_1 | 4366 | 2020-08-22 | 2026-04-13 |
| 792 | 4721 | north_picking | fulfilment_associate_1 | 1293 | 2021-08-02 | 2021-10-19 |
| 803 | 4737 | north_receiving | fulfilment_associate_1 | 2314 | 2021-08-18 | 2021-12-07 |
| 924 | 4869 | technology | software_engineer_1 | 3733 | 2021-12-03 | 2022-10-17 |
| 1284 | 5149 | finance | finance_analyst_1 | 4941 | 2022-08-10 | 2024-09-16 |
| 1499 | 4303 | south_receiving | fulfilment_associate_2 | 5343 | 2023-01-14 | 2023-03-20 |
| 1635 | 5373 | technology | software_engineer_1 | 3764 | 2023-02-16 | 2023-08-15 |
| 1683 | 4303 | south_receiving | fulfilment_associate_2 | 5403 | 2023-03-21 | 2024-01-09 |
| 2176 | 5148 | north_shipping | fulfilment_associate_2 | 5559 | 2023-10-05 | 2024-06-27 |
| 2909 | 3922 | north_shipping | fulfilment_associate_1 | 5968 | 2024-06-28 | 2024-07-10 |
| 2953 | 5978 | customer_support | support_agent_1 | 4038 | 2024-07-02 | 2025-03-28 |
| 3054 | 6024 | north_receiving | fulfilment_associate_1 | 5770 | 2024-08-08 | 2024-10-01 |
| 3152 | 4812 | north_receiving | fulfilment_associate_1 | 5770 | 2024-10-07 | 2025-06-05 |
| 3276 | 5566 | south_shipping | fulfilment_associate_1 | 6144 | 2024-11-19 | 2025-07-17 |
| 3758 | 6347 | north_shipping | fulfilment_associate_1 | 4366 | 2025-04-16 | 2025-11-12 |
| 3779 | 4969 | ai_automation | ai_automation_engineer_2 | 4253 | 2025-04-28 | 2026-06-10 |
| 4068 | 3476 | south_receiving | fulfilment_associate_3 | 6474 | 2025-08-16 | 2026-05-07 |
| 4669 | 6167 | south_picking | fulfilment_associate_2 | 4654 | 2026-03-18 | NULL |
| 5062 | 5670 | south_picking | fulfilment_associate_1 | 6848 | 2026-07-21 | 2026-08-17 |

```sql
select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from (select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from core_assignments order by md5(concat('p2-qa-sample:', concat_ws('|', cast(assignment_id as varchar)))), assignment_id limit 20) as picked order by assignment_id
```
