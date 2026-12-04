# core_lifecycle_events

Every hire, promotion, salary adjustment, department transfer and exit, with what changed: department and job before and after, and base pay before and after. Goes back to each person's hire date (before 2023 too). Before 1 January 2023 the data holds only the career history of people employed on that day; nobody who left earlier is included, so counts before 2023 are incomplete.

Shown: 20 of 9,870 rows, picked by a seeded hash of the primary key (lifecycle_event_id). Columns in spec order. Contact details are the generator's fictional ones.

| lifecycle_event_id | employee_id | event_date | event_type | event_reason | from_department_id | to_department_id | from_job_id | to_job_id | old_annualized_pay_usd | new_annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 263 | 1459 | 2016-04-01 | salary_adjustment | merit_increase | north_shipping | north_shipping | fulfilment_associate_3 | fulfilment_associate_3 | 36129.60 | 36129.60 |
| 568 | 2161 | 2018-04-01 | salary_adjustment | merit_increase | technology | technology | software_engineer_1 | software_engineer_1 | 89500.00 | 93700.00 |
| 792 | 2301 | 2019-04-01 | salary_adjustment | merit_increase | north_shipping | north_shipping | fulfilment_associate_1 | fulfilment_associate_1 | 29473.60 | 30451.20 |
| 803 | 2453 | 2019-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_2 | fulfilment_associate_2 | 33592.00 | 34840.00 |
| 924 | 3664 | 2019-04-01 | salary_adjustment | market_adjustment | south_picking | south_picking | fulfilment_associate_1 | fulfilment_associate_1 | 33384.00 | 35443.20 |
| 1499 | 4527 | 2021-01-25 | hire | new_position | NULL | customer_support | NULL | support_agent_1 | NULL | 39300.00 |
| 1635 | 3057 | 2021-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_3 | fulfilment_associate_3 | 43160.00 | 44907.20 |
| 1683 | 3479 | 2021-04-01 | salary_adjustment | market_adjustment | sales | sales | account_executive_1 | account_executive_1 | 57100.00 | 60800.00 |
| 2176 | 4989 | 2022-03-25 | hire | new_position | NULL | south_picking | NULL | fulfilment_associate_1 | NULL | 37336.00 |
| 2953 | 2941 | 2022-10-09 | promotion | career_progression | south_picking | south_picking | fulfilment_associate_2 | fulfilment_associate_3 | 41038.40 | 46342.40 |
| 3054 | 5305 | 2023-01-10 | exit | end_of_contract | north_picking | NULL | fulfilment_associate_1 | NULL | 36816.00 | NULL |
| 3276 | 1846 | 2023-04-01 | salary_adjustment | merit_increase | customer_support | customer_support | head_of_support_5 | head_of_support_5 | 98600.00 | 98600.00 |
| 3758 | 4841 | 2023-04-01 | salary_adjustment | merit_increase | south_shipping | south_shipping | fulfilment_associate_1 | fulfilment_associate_1 | 37731.20 | 39270.40 |
| 3779 | 4908 | 2023-04-01 | salary_adjustment | merit_increase | north_receiving | north_receiving | fulfilment_associate_1 | fulfilment_associate_1 | 39000.00 | 39998.40 |
| 4068 | 5355 | 2023-04-18 | exit | better_pay | south_picking | NULL | fulfilment_associate_1 | NULL | 37835.20 | NULL |
| 4669 | 5737 | 2023-12-08 | hire | replacement | NULL | south_receiving | NULL | fulfilment_associate_1 | NULL | 38168.00 |
| 5062 | 3086 | 2024-04-01 | salary_adjustment | market_adjustment | north_picking | north_picking | fulfilment_associate_1 | fulfilment_associate_1 | 36816.00 | 38771.20 |
| 6843 | 3370 | 2025-04-01 | salary_adjustment | merit_increase | north_picking | north_picking | fulfilment_associate_2 | fulfilment_associate_2 | 41184.00 | 41766.40 |
| 6886 | 3899 | 2025-04-01 | salary_adjustment | merit_increase | north_picking | north_picking | fulfilment_associate_2 | fulfilment_associate_2 | 42577.60 | 44595.20 |
| 8367 | 6199 | 2026-03-05 | promotion | career_progression | operations | operations | operations_analyst_1 | operations_analyst_2 | 67500.00 | 78800.00 |

```sql
select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from (select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from core_lifecycle_events order by md5(concat('p2-qa-sample:', concat_ws('|', cast(lifecycle_event_id as varchar)))), lifecycle_event_id limit 20) as picked order by lifecycle_event_id
```
