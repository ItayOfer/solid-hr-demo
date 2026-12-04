# core_lifecycle_events

Every hire, promotion, salary adjustment, department transfer and exit, with what changed: department and job before and after, and base pay before and after. Goes back to each person's hire date (before 2023 too). Before 1 January 2023 the data holds only the career history of people employed on that day; nobody who left earlier is included, so counts before 2023 are incomplete.

Shown: 20 of 9,890 rows, picked by a seeded hash of the primary key (lifecycle_event_id). Columns in spec order. Contact details are the generator's fictional ones.

| lifecycle_event_id | employee_id | event_date | event_type | event_reason | from_department_id | to_department_id | from_job_id | to_job_id | old_annualized_pay_usd | new_annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 467 | 2974 | 2017-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_1 | fulfilment_associate_1 | 30992.00 | 32198.40 |
| 2003 | 4673 | 2021-06-12 | hire | new_position | NULL | south_receiving | NULL | fulfilment_associate_1 | NULL | 36712.00 |
| 2091 | 4845 | 2021-11-11 | hire | new_position | NULL | finance | NULL | finance_analyst_1 | NULL | 62000.00 |
| 2916 | 5181 | 2022-09-02 | hire | new_position | NULL | north_receiving | NULL | fulfilment_associate_1 | NULL | 37232.00 |
| 2976 | 5252 | 2022-10-27 | hire | new_position | NULL | south_receiving | NULL | fulfilment_associate_1 | NULL | 39416.00 |
| 3126 | 5370 | 2023-02-01 | hire | replacement | NULL | technology | NULL | software_engineer_1 | NULL | 89400.00 |
| 3235 | 5418 | 2023-03-24 | hire | new_position | NULL | finance | NULL | finance_analyst_1 | NULL | 62300.00 |
| 3785 | 4925 | 2023-04-01 | salary_adjustment | market_adjustment | south_receiving | south_receiving | fulfilment_associate_2 | fulfilment_associate_2 | 42598.40 | 45094.40 |
| 4240 | 5530 | 2023-07-03 | hire | replacement | NULL | finance | NULL | finance_analyst_1 | NULL | 67200.00 |
| 4906 | 5848 | 2024-02-27 | hire | new_position | NULL | technology | NULL | software_engineer_1 | NULL | 102300.00 |
| 5023 | 2319 | 2024-04-01 | salary_adjustment | merit_increase | executive | executive | chief_operating_officer | chief_operating_officer | 202700.00 | 202700.00 |
| 5313 | 4697 | 2024-04-01 | salary_adjustment | merit_increase | customer_support | customer_support | support_agent_2 | support_agent_2 | 45600.00 | 47000.00 |
| 5873 | 5870 | 2024-05-08 | exit | career_growth | technology | NULL | software_engineer_1 | NULL | 100600.00 | NULL |
| 6076 | 4198 | 2024-07-25 | promotion | career_progression | north_picking | north_picking | fulfilment_associate_1 | fulfilment_associate_2 | 37960.00 | 41974.40 |
| 7454 | 6091 | 2025-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_1 | fulfilment_associate_1 | 38376.00 | 39499.20 |
| 7503 | 6164 | 2025-04-01 | salary_adjustment | merit_increase | north_receiving | north_receiving | fulfilment_associate_1 | fulfilment_associate_1 | 38272.00 | 39436.80 |
| 7541 | 6215 | 2025-04-01 | salary_adjustment | merit_increase | customer_support | customer_support | support_agent_1 | support_agent_1 | 42400.00 | 42400.00 |
| 7961 | 6021 | 2025-09-11 | promotion | career_progression | north_receiving | north_receiving | fulfilment_associate_1 | fulfilment_associate_2 | 40872.00 | 45281.60 |
| 7983 | 5498 | 2025-09-18 | exit | better_pay | technology | NULL | engineering_manager_4 | NULL | 163900.00 | NULL |
| 8113 | 6580 | 2025-11-13 | hire | replacement | NULL | north_picking | NULL | fulfilment_associate_1 | NULL | 42952.00 |

```sql
select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from (select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from core_lifecycle_events order by md5(concat('p2-qa-sample:core_lifecycle_events:', concat_ws('|', cast(lifecycle_event_id as varchar)))), lifecycle_event_id limit 20) as picked order by lifecycle_event_id
```
