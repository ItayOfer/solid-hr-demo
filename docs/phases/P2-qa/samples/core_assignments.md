# core_assignments

Where each person sat in the organization over time: department (and so site), job and direct manager, one row per unchanged period, from the hire date (before 2023 too).

Shown: 20 of 5,297 rows, picked by a seeded hash of the primary key (assignment_id). Columns in spec order. Contact details are the generator's fictional ones.

| assignment_id | employee_id | department_id | job_id | manager_employee_id | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- |
| 327 | 2364 | north_shipping | fulfilment_associate_1 | 3767 | 2018-12-23 | 2022-08-25 |
| 369 | 3910 | north_receiving | fulfilment_associate_1 | 2331 | 2019-05-17 | 2022-07-26 |
| 528 | 4311 | sales | account_executive_1 | 1214 | 2020-07-01 | 2020-07-01 |
| 576 | 2351 | technology | software_engineer_2 | 4391 | 2020-09-13 | 2024-04-15 |
| 654 | 3737 | south_picking | fulfilment_associate_2 | 4012 | 2020-11-13 | NULL |
| 1079 | 3306 | south_receiving | fulfilment_associate_3 | 4457 | 2022-04-09 | 2023-03-25 |
| 1152 | 4461 | north_shipping | fulfilment_associate_1 | 5054 | 2022-05-16 | 2023-08-24 |
| 1703 | 5432 | technology | software_engineer_1 | 3769 | 2023-04-06 | 2025-09-18 |
| 2021 | 3800 | north_shipping | fulfilment_associate_2 | 5600 | 2023-08-25 | 2024-01-10 |
| 2202 | 5132 | north_picking | fulfilment_associate_1 | 5678 | 2023-10-21 | 2024-06-12 |
| 2497 | 5855 | north_receiving | fulfilment_associate_1 | 4701 | 2024-03-04 | 2025-07-10 |
| 2629 | 5926 | operations | operations_analyst_1 | 2634 | 2024-05-09 | 2024-09-25 |
| 3227 | 5627 | people | people_partner_2 | 2521 | 2024-12-27 | NULL |
| 3247 | 4038 | ai_automation | ai_operations_specialist_1 | 4209 | 2025-01-13 | 2026-10-29 |
| 3493 | 6284 | sales | account_executive_2 | 6249 | 2025-02-18 | 2025-08-08 |
| 3766 | 4889 | south_picking | fulfilment_associate_1 | 6425 | 2025-06-13 | 2026-04-07 |
| 3770 | 5397 | south_picking | fulfilment_associate_1 | 6425 | 2025-06-13 | 2026-01-07 |
| 4371 | 5941 | sales | account_executive_2 | 6670 | 2026-01-31 | 2026-03-25 |
| 4568 | 6733 | north_receiving | fulfilment_associate_1 | 2331 | 2026-03-27 | 2026-07-13 |
| 5119 | 6910 | north_picking | fulfilment_associate_2 | 6431 | 2026-08-19 | NULL |

```sql
select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from (select assignment_id, employee_id, department_id, job_id, manager_employee_id, valid_from_date, valid_to_date from core_assignments order by md5(concat('p2-qa-sample:core_assignments:', concat_ws('|', cast(assignment_id as varchar)))), assignment_id limit 20) as picked order by assignment_id
```
