# core_lifecycle_events

Every hire, promotion, salary adjustment, department transfer and exit, with what changed: department and job before and after, and base pay before and after. Goes back to each person's hire date (before 2023 too). Before 1 January 2023 the data holds only the career history of people employed on that day; nobody who left earlier is included, so counts before 2023 are incomplete.

Shown: 20 of 10,060 rows, picked by a seeded hash of the primary key (lifecycle_event_id). Columns in spec order. Contact details are the generator's fictional ones.

| lifecycle_event_id | employee_id | event_date | event_type | event_reason | from_department_id | to_department_id | from_job_id | to_job_id | old_annualized_pay_usd | new_annualized_pay_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 263 | 1497 | 2016-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_1 | fulfilment_associate_1 | 26769.60 | 27289.60 |
| 568 | 2031 | 2018-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_1 | fulfilment_associate_1 | 32572.80 | 33384.00 |
| 792 | 1720 | 2019-04-01 | salary_adjustment | merit_increase | south_shipping | south_shipping | fulfilment_associate_1 | fulfilment_associate_1 | 33633.60 | 34028.80 |
| 803 | 2031 | 2019-04-01 | salary_adjustment | merit_increase | south_picking | south_picking | fulfilment_associate_2 | fulfilment_associate_2 | 36108.80 | 37169.60 |
| 924 | 3457 | 2019-04-01 | salary_adjustment | merit_increase | customer_support | customer_support | support_agent_1 | support_agent_1 | 33000.00 | 33500.00 |
| 1499 | 4418 | 2020-10-14 | hire | new_position | NULL | customer_support | NULL | support_team_lead_4 | NULL | 54200.00 |
| 1635 | 2385 | 2021-04-01 | salary_adjustment | market_adjustment | south_receiving | south_receiving | fulfilment_associate_2 | fulfilment_associate_2 | 39894.40 | 42057.60 |
| 1683 | 3072 | 2021-04-01 | salary_adjustment | merit_increase | operations | operations | operations_analyst_1 | operations_analyst_1 | 55000.00 | 57300.00 |
| 2176 | 4858 | 2021-11-27 | hire | new_position | NULL | north_picking | NULL | fulfilment_associate_1 | NULL | 33904.00 |
| 2953 | 2339 | 2022-05-26 | promotion | career_progression | technology | technology | software_engineer_1 | software_engineer_2 | 86800.00 | 100100.00 |
| 3054 | 3476 | 2022-08-27 | promotion | career_progression | south_picking | south_picking | fulfilment_associate_2 | fulfilment_associate_3 | 42764.80 | 47195.20 |
| 3276 | 5349 | 2023-01-19 | hire | replacement | NULL | north_picking | NULL | fulfilment_associate_1 | NULL | 38064.00 |
| 3758 | 4298 | 2023-04-01 | salary_adjustment | merit_increase | people | people | people_partner_2 | people_partner_2 | 60200.00 | 60200.00 |
| 3779 | 4356 | 2023-04-01 | salary_adjustment | market_adjustment | customer_support | customer_support | support_agent_1 | support_agent_1 | 36300.00 | 38900.00 |
| 4068 | 5109 | 2023-04-01 | salary_adjustment | merit_increase | north_picking | north_picking | fulfilment_associate_1 | fulfilment_associate_1 | 36816.00 | 37668.80 |
| 4669 | 5630 | 2023-10-09 | hire | replacement | NULL | sales | NULL | account_executive_2 | NULL | 77200.00 |
| 5062 | 5824 | 2024-02-22 | hire | replacement | NULL | north_picking | NULL | fulfilment_associate_1 | NULL | 42224.00 |
| 6843 | 6277 | 2025-02-25 | hire | replacement | NULL | south_picking | NULL | fulfilment_associate_1 | NULL | 42848.00 |
| 6886 | 6299 | 2025-03-10 | hire | new_position | NULL | ai_automation | NULL | ai_operations_specialist_1 | NULL | 53600.00 |
| 8367 | 6615 | 2025-12-19 | hire | replacement | NULL | technology | NULL | software_engineer_1 | NULL | 107300.00 |

```sql
select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from (select lifecycle_event_id, employee_id, event_date, event_type, event_reason, from_department_id, to_department_id, from_job_id, to_job_id, old_annualized_pay_usd, new_annualized_pay_usd from core_lifecycle_events order by md5(concat('p2-qa-sample:', concat_ws('|', cast(lifecycle_event_id as varchar)))), lifecycle_event_id limit 20) as picked order by lifecycle_event_id
```
