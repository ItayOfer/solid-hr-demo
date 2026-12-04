# core_compensation

Base pay over time, one row per period of unchanged pay rate, with the rate turned into a yearly figure so hourly and salaried pay compare. Goes back to the hire date (before 2023 too).

Shown: 20 of 7,855 rows, picked by a seeded hash of the primary key (compensation_id). Columns in spec order. Contact details are the generator's fictional ones.

| compensation_id | employee_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1003 | 4179 | 16.10 | NULL | 33488.00 | hire | 2020-02-04 | 2021-03-31 |
| 1139 | 3249 | 18.23 | NULL | 37918.40 | market_adjustment | 2020-04-01 | 2021-03-31 |
| 2458 | 4452 | NULL | 46200.00 | 46200.00 | market_adjustment | 2022-04-01 | 2023-03-31 |
| 2821 | 4522 | 20.07 | NULL | 41745.60 | promotion | 2022-09-29 | 2023-03-31 |
| 3055 | 2250 | NULL | 59000.00 | 59000.00 | market_adjustment | 2023-04-01 | 2024-03-03 |
| 3753 | 4744 | 19.89 | NULL | 41371.20 | promotion | 2023-04-10 | 2023-08-08 |
| 4028 | 5670 | NULL | 38500.00 | 38500.00 | hire | 2023-10-24 | 2024-02-08 |
| 4036 | 5678 | 17.90 | NULL | 37232.00 | hire | 2023-10-27 | 2024-03-31 |
| 4055 | 5696 | 18.65 | NULL | 38792.00 | hire | 2023-11-13 | 2024-03-31 |
| 4586 | 4676 | 20.96 | NULL | 43596.80 | merit_increase | 2024-04-01 | 2025-03-31 |
| 4847 | 5535 | 19.74 | NULL | 41059.20 | merit_increase | 2024-04-01 | 2025-07-24 |
| 5212 | 6043 | NULL | 40000.00 | 40000.00 | hire | 2024-08-13 | 2025-03-31 |
| 5853 | 5126 | 22.37 | NULL | 46529.60 | market_adjustment | 2025-04-01 | 2026-03-31 |
| 6052 | 5856 | NULL | 46800.00 | 46800.00 | merit_increase | 2025-04-01 | 2026-03-31 |
| 6073 | 5891 | 20.66 | NULL | 42972.80 | merit_increase | 2025-04-01 | 2026-01-22 |
| 6399 | 6422 | 21.10 | NULL | 43888.00 | hire | 2025-06-12 | 2026-03-31 |
| 6469 | 6483 | 20.55 | NULL | 42744.00 | hire | 2025-08-14 | 2026-03-31 |
| 6746 | 4239 | 22.16 | NULL | 46092.80 | promotion | 2026-03-19 | 2026-03-31 |
| 7306 | 6327 | 21.97 | NULL | 45697.60 | merit_increase | 2026-04-01 | NULL |
| 7372 | 6449 | NULL | 77700.00 | 77700.00 | merit_increase | 2026-04-01 | 2026-09-21 |

```sql
select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from (select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation order by md5(concat('p2-qa-sample:core_compensation:', concat_ws('|', cast(compensation_id as varchar)))), compensation_id limit 20) as picked order by compensation_id
```
