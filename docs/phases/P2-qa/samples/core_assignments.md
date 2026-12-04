# core_assignments

Where each person sat in the organization over time: department (and so site), job and direct manager, one row per unchanged period, from the hire date (before 2023 too).

Shown: 20 of 5,233 rows, picked by a seeded hash of the primary key (assignment_id). Columns in spec order. Contact details are the generator's fictional ones.

| assignment_id | employee_id | department_id | job_id | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 263 | 1401 | south_shipping | fulfilment_associate_2 | 3509 | 2018-03-27 | 2020-10-27 |
| 568 | 4378 | north_picking | fulfilment_associate_1 | 1672 | 2020-09-03 | 2022-04-23 |
| 792 | 4673 | south_receiving | fulfilment_associate_1 | 4457 | 2021-06-12 | 2022-09-17 |
| 803 | 4690 | technology | software_engineer_1 | 3741 | 2021-06-28 | 2023-04-18 |
| 924 | 4835 | south_picking | fulfilment_associate_1 | 4394 | 2021-11-02 | 2023-01-17 |
| 1284 | 5196 | south_picking | fulfilment_associate_1 | 4012 | 2022-09-09 | 2023-12-19 |
| 1499 | 5365 | north_picking | fulfilment_associate_1 | 5357 | 2023-01-19 | 2023-07-25 |
| 1635 | 5020 | south_receiving | fulfilment_associate_1 | 5414 | 2023-03-23 | 2024-01-23 |
| 1683 | 5444 | north_shipping | fulfilment_associate_1 | 5054 | 2023-04-14 | 2023-07-10 |
| 2176 | 5487 | south_receiving | fulfilment_associate_1 | 5643 | 2023-10-10 | 2023-10-30 |
| 2909 | 4369 | technology | software_engineer_1 | 6009 | 2024-07-16 | 2025-05-06 |
| 2953 | 3892 | north_picking | fulfilment_associate_2 | 6028 | 2024-07-31 | 2026-02-12 |
| 3054 | 6086 | north_shipping | fulfilment_associate_1 | 3767 | 2024-09-13 | 2024-11-25 |
| 3152 | 6138 | south_picking | shift_manager_4 | 1320 | 2024-11-06 | 2025-10-09 |
| 3276 | 4847 | north_receiving | fulfilment_associate_2 | 4701 | 2024-12-26 | NULL |
| 3758 | 6426 | finance | finance_analyst_1 | 1188 | 2025-06-16 | 2025-08-06 |
| 3779 | 2101 | north_receiving | fulfilment_associate_3 | 6435 | 2025-06-26 | 2026-06-26 |
| 4068 | 6148 | north_picking | fulfilment_associate_1 | 6525 | 2025-09-17 | 2026-01-09 |
| 4669 | 6801 | north_shipping | fulfilment_associate_1 | 5966 | 2026-05-20 | 2026-05-29 |
| 5062 | 6916 | customer_support | support_agent_1 | 6860 | 2026-08-26 | NULL |

```sql
select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from (select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from core_assignments order by md5(concat('p2-qa-sample:', concat_ws('|', cast(assignment_id as varchar)))), assignment_id limit 20) as picked order by assignment_id
```
