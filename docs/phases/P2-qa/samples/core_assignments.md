# core_assignments

Where each person sat in the organization over time: department (and so site), job and direct manager, one row per unchanged period, from the hire date (before 2023 too).

Shown: 20 of 5,513 rows, picked by a seeded hash of the primary key (assignment_id). Columns in spec order. Contact details are the generator's fictional ones.

| assignment_id | employee_id | department_id | job_id | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 263 | 3101 | customer_support | support_agent_1 | 3582 | 2018-06-27 | 2018-11-02 |
| 568 | 2421 | north_shipping | fulfilment_associate_1 | 4366 | 2020-08-22 | 2021-11-04 |
| 792 | 3925 | north_picking | fulfilment_associate_2 | 3030 | 2021-08-03 | 2023-07-09 |
| 803 | 4737 | north_receiving | fulfilment_associate_1 | 2314 | 2021-08-18 | 2021-12-07 |
| 924 | 4869 | technology | software_engineer_1 | 3733 | 2021-12-03 | 2022-12-09 |
| 1284 | 5174 | south_receiving | fulfilment_associate_1 | 4968 | 2022-09-01 | 2023-11-20 |
| 1499 | 5321 | north_receiving | fulfilment_associate_1 | 3376 | 2023-01-05 | 2023-07-24 |
| 1635 | 4607 | customer_support | support_agent_2 | 4716 | 2023-02-21 | 2023-03-27 |
| 1683 | 5024 | south_receiving | fulfilment_associate_1 | 5392 | 2023-03-14 | 2023-10-02 |
| 2176 | 5606 | south_receiving | fulfilment_associate_1 | 4968 | 2023-09-20 | 2024-08-16 |
| 2909 | 3979 | north_picking | fulfilment_associate_1 | 5939 | 2024-06-04 | 2026-02-23 |
| 2953 | 5947 | north_receiving | fulfilment_associate_1 | 5550 | 2024-06-13 | 2026-05-19 |
| 3054 | 2884 | ai_automation | ai_automation_engineer_2 | 1828 | 2024-07-15 | 2024-08-06 |
| 3152 | 6035 | sales | account_executive_2 | 5683 | 2024-08-21 | 2025-09-22 |
| 3276 | 4580 | south_picking | fulfilment_associate_2 | 6122 | 2024-10-29 | 2024-11-18 |
| 3758 | 6307 | south_receiving | fulfilment_associate_2 | 5632 | 2025-03-21 | 2025-04-24 |
| 3779 | 6326 | south_shipping | fulfilment_associate_1 | 6267 | 2025-04-03 | 2025-07-14 |
| 4068 | 6348 | north_receiving | fulfilment_associate_1 | 6421 | 2025-06-26 | 2026-04-30 |
| 4669 | 4513 | south_picking | fulfilment_associate_2 | 6689 | 2026-03-05 | NULL |
| 5062 | 6581 | south_shipping | fulfilment_associate_1 | 6824 | 2026-06-25 | 2026-11-27 |

```sql
select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from (select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from core_assignments order by md5(concat('p2-qa-sample:', concat_ws('|', cast(assignment_id as varchar)))), assignment_id limit 20) as picked order by assignment_id
```
