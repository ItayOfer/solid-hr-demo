# core_lifecycle_events

Every hire, promotion, salary adjustment, department transfer and exit, with what changed: department and job before and after, and base pay before and after. Goes back to each person's hire date (before 2023 too). Before 1 January 2023 the data holds only the career history of people employed on that day; nobody who left earlier is included, so counts before 2023 are incomplete.

Shown: 20 of 10,059 rows, picked by a seeded hash of the primary key (lifecycle_event_id). Columns in spec order. Contact details are the generator's fictional ones.

| lifecycle_event_id | employee_id | event_date | event_type | event_reason | from_department_id | to_department_id | from_job_id | to_job_id | old_annualized_pay_usd | new_annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 263 | 1588 | 2016-04-01 | salary_adjustment | merit_increase | technology | technology | software_engineer_1 | software_engineer_1 | 68500.00 | 70400.00 |
| 568 | 2083 | 2018-04-01 | salary_adjustment | merit_increase | south_receiving | south_receiving | fulfilment_manager_5 | fulfilment_manager_5 | 75700.00 | 77300.00 |
| 792 | 1781 | 2019-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_3 | fulfilment_associate_3 | 41974.40 | 42307.20 |
| 803 | 2152 | 2019-04-01 | salary_adjustment | merit_increase | technology | technology | software_engineer_1 | software_engineer_1 | 87100.00 | 90900.00 |
| 924 | 3474 | 2019-04-01 | salary_adjustment | merit_increase | north_picking | north_picking | fulfilment_associate_1 | fulfilment_associate_1 | 34008.00 | 35838.40 |
| 1499 | 4405 | 2020-10-03 | hire | new_position | NULL | north_receiving | NULL | fulfilment_associate_1 | NULL | 34736.00 |
| 1635 | 2421 | 2021-04-01 | salary_adjustment | merit_increase | north_shipping | north_shipping | fulfilment_associate_1 | fulfilment_associate_1 | 35089.60 | 36483.20 |
| 1683 | 3081 | 2021-04-01 | salary_adjustment | market_adjustment | south_shipping | south_shipping | fulfilment_associate_1 | fulfilment_associate_1 | 35110.40 | 37086.40 |
| 2176 | 4853 | 2021-11-24 | hire | new_position | NULL | north_picking | NULL | fulfilment_associate_1 | NULL | 35568.00 |
| 2953 | 3993 | 2022-06-11 | promotion | career_progression | north_picking | north_picking | fulfilment_associate_2 | fulfilment_associate_3 | 38521.60 | 45552.00 |
| 3054 | 4614 | 2022-09-12 | promotion | career_progression | technology | technology | software_engineer_1 | software_engineer_2 | 86500.00 | 98200.00 |
| 3276 | 3874 | 2023-01-20 | exit | redundancy | technology | NULL | software_engineer_1 | NULL | 88800.00 | NULL |
| 3758 | 4287 | 2023-04-01 | salary_adjustment | merit_increase | north_shipping | north_shipping | fulfilment_associate_1 | fulfilment_associate_1 | 36712.00 | 37814.40 |
| 3779 | 4340 | 2023-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_1 | fulfilment_associate_1 | 36628.80 | 37128.00 |
| 4068 | 5117 | 2023-04-01 | salary_adjustment | market_adjustment | customer_support | customer_support | support_agent_1 | support_agent_1 | 39500.00 | 41700.00 |
| 4669 | 3897 | 2023-10-04 | promotion | career_progression | customer_support | customer_support | support_agent_1 | support_agent_2 | 44600.00 | 47900.00 |
| 5062 | 5827 | 2024-02-26 | hire | new_position | NULL | customer_support | NULL | support_agent_1 | NULL | 41000.00 |
| 6843 | 5998 | 2025-02-28 | exit | personal_reasons | sales | NULL | account_executive_1 | NULL | 64700.00 | NULL |
| 6886 | 6096 | 2025-03-17 | exit | attendance | north_picking | NULL | fulfilment_associate_1 | NULL | 38376.00 | NULL |
| 8367 | 6154 | 2025-12-24 | exit | performance | north_picking | NULL | fulfilment_associate_1 | NULL | 39915.20 | NULL |

```sql
select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from (select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from core_lifecycle_events order by md5(concat('p2-qa-sample:', concat_ws('|', cast(lifecycle_event_id as varchar)))), lifecycle_event_id limit 20) as picked order by lifecycle_event_id
```
