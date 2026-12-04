# core_lifecycle_events

Every hire, promotion, salary adjustment, department transfer and exit, with what changed: department and job before and after, and base pay before and after. Goes back to each person's hire date (before 2023 too). Before 1 January 2023 the data holds only the career history of people employed on that day; nobody who left earlier is included, so counts before 2023 are incomplete.

Shown: 20 of 9,870 rows, picked by a seeded hash of the primary key (lifecycle_event_id). Columns in spec order. Contact details are the generator's fictional ones.

| lifecycle_event_id | employee_id | event_date | event_type | event_reason | from_department_id | to_department_id | from_job_id | to_job_id | old_annualized_pay_usd | new_annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 467 | 2974 | 2017-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_1 | fulfilment_associate_1 | 30992.00 | 32198.40 |
| 2003 | 4673 | 2021-06-12 | hire | new_position | NULL | south_receiving | NULL | fulfilment_associate_1 | NULL | 36712.00 |
| 2091 | 4845 | 2021-11-11 | hire | new_position | NULL | finance | NULL | finance_analyst_1 | NULL | 62000.00 |
| 2916 | 5181 | 2022-09-02 | hire | new_position | NULL | north_receiving | NULL | fulfilment_associate_1 | NULL | 37232.00 |
| 2976 | 5252 | 2022-10-27 | hire | new_position | NULL | south_receiving | NULL | fulfilment_associate_1 | NULL | 39416.00 |
| 3126 | 5369 | 2023-02-01 | hire | new_position | NULL | south_picking | NULL | fulfilment_associate_1 | NULL | 39000.00 |
| 3235 | 5132 | 2023-03-24 | exit | workload | north_picking | NULL | fulfilment_associate_1 | NULL | 37336.00 | NULL |
| 3785 | 4915 | 2023-04-01 | salary_adjustment | merit_increase | north_picking | north_picking | fulfilment_associate_1 | fulfilment_associate_1 | 37294.40 | 38313.60 |
| 4240 | 4826 | 2023-06-28 | exit | performance | north_shipping | NULL | fulfilment_associate_1 | NULL | 36899.20 | NULL |
| 4906 | 5845 | 2024-02-28 | hire | replacement | NULL | north_receiving | NULL | fulfilment_associate_1 | NULL | 38064.00 |
| 5023 | 2368 | 2024-04-01 | salary_adjustment | merit_increase | north_picking | north_picking | fulfilment_associate_2 | fulfilment_associate_2 | 44220.80 | 45864.00 |
| 5313 | 4645 | 2024-04-01 | salary_adjustment | merit_increase | north_picking | north_picking | fulfilment_associate_2 | fulfilment_associate_2 | 41579.20 | 43555.20 |
| 5873 | 5927 | 2024-05-14 | hire | replacement | NULL | north_picking | NULL | fulfilment_associate_1 | NULL | 38064.00 |
| 6076 | 4785 | 2024-07-23 | exit | redundancy | ai_automation | NULL | ai_automation_engineer_2 | NULL | 77500.00 | NULL |
| 7454 | 6104 | 2025-04-01 | salary_adjustment | merit_increase | south_receiving | south_receiving | fulfilment_associate_1 | fulfilment_associate_1 | 37544.00 | 37544.00 |
| 7503 | 6179 | 2025-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_1 | fulfilment_associate_1 | 40456.00 | 41350.40 |
| 7541 | 6227 | 2025-04-01 | salary_adjustment | merit_increase | north_picking | north_picking | fulfilment_associate_1 | fulfilment_associate_1 | 40560.00 | 41641.60 |
| 7961 | 6520 | 2025-09-16 | hire | replacement | NULL | north_picking | NULL | fulfilment_associate_1 | NULL | 39104.00 |
| 7983 | 3586 | 2025-09-24 | exit | relocation | north_picking | NULL | fulfilment_associate_2 | NULL | 43472.00 | NULL |
| 8113 | 6592 | 2025-11-17 | hire | replacement | NULL | north_shipping | NULL | fulfilment_associate_1 | NULL | 43784.00 |

```sql
select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from (select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from core_lifecycle_events order by md5(concat('p2-qa-sample:core_lifecycle_events:', concat_ws('|', cast(lifecycle_event_id as varchar)))), lifecycle_event_id limit 20) as picked order by lifecycle_event_id
```
