# core_compensation

Base pay over time, one row per period of unchanged pay rate, with the rate turned into a yearly figure so hourly and salaried pay compare. Goes back to the hire date (before 2023 too).

Shown: 20 of 7,856 rows, picked by a seeded hash of the primary key (compensation_id). Columns in spec order. Contact details are the generator's fictional ones.

| compensation_id | employee_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1003 | 4179 | 16.10 | NULL | 33488.00 | hire | 2020-02-04 | 2021-03-31 |
| 1139 | 3249 | 18.23 | NULL | 37918.40 | market_adjustment | 2020-04-01 | 2021-03-31 |
| 2458 | 4452 | NULL | 46200.00 | 46200.00 | market_adjustment | 2022-04-01 | 2023-03-31 |
| 2821 | 4522 | 20.07 | NULL | 41745.60 | promotion | 2022-09-29 | 2023-03-31 |
| 3055 | 2161 | NULL | 110200.00 | 110200.00 | merit_increase | 2023-04-01 | 2024-03-31 |
| 3753 | 5439 | NULL | 42500.00 | 42500.00 | hire | 2023-04-11 | 2024-03-31 |
| 4028 | 5678 | NULL | 67100.00 | 67100.00 | hire | 2023-10-21 | 2024-03-31 |
| 4036 | 5686 | 19.40 | NULL | 40352.00 | hire | 2023-10-25 | 2025-03-31 |
| 4055 | 5702 | 18.30 | NULL | 38064.00 | hire | 2023-11-08 | 2024-01-31 |
| 4586 | 4760 | 22.43 | NULL | 46654.40 | merit_increase | 2024-04-01 | 2024-05-15 |
| 4847 | 5577 | 17.60 | NULL | 36608.00 | merit_increase | 2024-04-01 | 2026-03-31 |
| 5212 | 6048 | 19.85 | NULL | 41288.00 | hire | 2024-08-21 | 2024-11-05 |
| 5853 | 5134 | 22.01 | NULL | 45780.80 | market_adjustment | 2025-04-01 | 2026-03-31 |
| 6052 | 5833 | 18.93 | NULL | 39374.40 | merit_increase | 2025-04-01 | 2026-03-31 |
| 6073 | 5874 | NULL | 41100.00 | 41100.00 | merit_increase | 2025-04-01 | 2026-03-31 |
| 6399 | 6421 | NULL | 102900.00 | 102900.00 | hire | 2025-06-09 | 2026-02-17 |
| 6469 | 6486 | 20.60 | NULL | 42848.00 | hire | 2025-08-11 | 2026-02-17 |
| 6746 | 6724 | 20.05 | NULL | 41704.00 | hire | 2026-03-23 | 2026-05-06 |
| 7306 | 6325 | 21.32 | NULL | 44345.60 | merit_increase | 2026-04-01 | NULL |
| 7372 | 6457 | NULL | 82400.00 | 82400.00 | merit_increase | 2026-04-01 | 2026-04-17 |

```sql
select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from (select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation order by md5(concat('p2-qa-sample:core_compensation:', concat_ws('|', cast(compensation_id as varchar)))), compensation_id limit 20) as picked order by compensation_id
```
