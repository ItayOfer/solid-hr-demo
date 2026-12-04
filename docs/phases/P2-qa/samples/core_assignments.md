# core_assignments

Where each person sat in the organization over time: department (and so site), job and direct manager, one row per unchanged period, from the hire date (before 2023 too).

Shown: 20 of 5,233 rows, picked by a seeded hash of the primary key (assignment_id). Columns in spec order. Contact details are the generator's fictional ones.

| assignment_id | employee_id | department_id | job_id | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 327 | 2364 | north_shipping | fulfilment_associate_1 | 3767 | 2018-12-23 | 2022-08-25 |
| 369 | 3910 | north_receiving | fulfilment_associate_1 | 2331 | 2019-05-17 | 2022-07-26 |
| 528 | 4311 | sales | account_executive_1 | 1214 | 2020-07-01 | 2020-07-01 |
| 576 | 2351 | technology | software_engineer_2 | 4391 | 2020-09-13 | 2025-03-17 |
| 654 | 3737 | south_picking | fulfilment_associate_2 | 4012 | 2020-11-13 | 2023-11-23 |
| 1079 | 3306 | south_receiving | fulfilment_associate_3 | 4457 | 2022-04-09 | 2023-10-09 |
| 1152 | 4461 | north_shipping | fulfilment_associate_1 | 5054 | 2022-05-16 | 2023-05-17 |
| 1703 | 5458 | customer_support | support_agent_1 | 5399 | 2023-04-26 | 2023-05-26 |
| 2021 | 2297 | north_picking | fulfilment_associate_1 | 5602 | 2023-08-30 | 2025-09-25 |
| 2202 | 5661 | finance | finance_analyst_1 | 1188 | 2023-10-20 | 2023-11-29 |
| 2497 | 3927 | south_receiving | fulfilment_associate_1 | 5828 | 2024-02-16 | NULL |
| 2629 | 4527 | customer_support | support_agent_1 | 5880 | 2024-03-28 | 2024-11-06 |
| 3227 | 5478 | south_shipping | fulfilment_associate_1 | 6169 | 2024-11-26 | 2025-01-09 |
| 3247 | 6176 | south_picking | fulfilment_associate_1 | 4012 | 2024-12-04 | NULL |
| 3493 | 3596 | south_shipping | fulfilment_associate_1 | 6272 | 2025-02-15 | 2025-07-01 |
| 3766 | 6079 | sales | account_executive_2 | 6428 | 2025-06-18 | 2025-10-16 |
| 3770 | 6382 | sales | account_executive_1 | 6428 | 2025-06-18 | 2025-10-16 |
| 4371 | 3664 | south_receiving | fulfilment_associate_1 | 6693 | 2026-02-26 | 2026-05-21 |
| 4568 | 6190 | north_picking | fulfilment_associate_1 | 6735 | 2026-04-05 | NULL |
| 5119 | 5646 | north_shipping | fulfilment_associate_1 | 6942 | 2026-09-22 | NULL |

```sql
select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from (select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from core_assignments order by md5(concat('p2-qa-sample:core_assignments:', concat_ws('|', cast(assignment_id as varchar)))), assignment_id limit 20) as picked order by assignment_id
```
