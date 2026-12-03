# core_compensation

Base pay over time, one row per period of unchanged pay rate, with the rate turned into a yearly figure so hourly and salaried pay compare. Goes back to the hire date (before 2023 too).

Shown: 20 of 8,027 rows, picked by a seeded hash of the primary key (compensation_id). Columns in spec order. Contact details are the generator's fictional ones.

| compensation_id | employee_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 263 | 1923 | 14.37 | NULL | 29889.60 | merit_increase | 2016-04-01 | 2017-03-31 |
| 568 | 2506 | 15.05 | NULL | 31304.00 | merit_increase | 2018-04-01 | 2020-03-31 |
| 792 | 2742 | 15.90 | NULL | 33072.00 | merit_increase | 2019-04-01 | 2020-03-31 |
| 803 | 2978 | 16.58 | NULL | 34486.40 | merit_increase | 2019-04-01 | 2020-03-31 |
| 924 | 3752 | 16.11 | NULL | 33508.80 | merit_increase | 2019-04-01 | 2020-03-31 |
| 1499 | 1089 | 16.90 | NULL | 35152.00 | market_adjustment | 2021-04-01 | 2022-03-31 |
| 1635 | 3376 | NULL | 67200.00 | 67200.00 | merit_increase | 2021-04-01 | 2022-03-31 |
| 1683 | 3704 | 16.04 | NULL | 33363.20 | merit_increase | 2021-04-01 | 2022-03-31 |
| 2176 | 1123 | NULL | 71100.00 | 71100.00 | merit_increase | 2022-04-01 | 2023-03-31 |
| 2953 | 3745 | 22.88 | NULL | 47590.40 | promotion | 2022-09-29 | 2023-03-31 |
| 3054 | 4055 | NULL | 59800.00 | 59800.00 | promotion | 2022-12-13 | 2023-03-31 |
| 3152 | 5390 | 18.00 | NULL | 37440.00 | hire | 2023-03-10 | 2024-03-31 |
| 3276 | 3118 | 20.46 | NULL | 42556.80 | merit_increase | 2023-04-01 | 2024-03-31 |
| 3758 | 5087 | 19.81 | NULL | 41204.80 | merit_increase | 2023-04-01 | 2024-03-31 |
| 3779 | 5122 | NULL | 39600.00 | 39600.00 | market_adjustment | 2023-04-01 | 2023-08-24 |
| 4068 | 5114 | 20.71 | NULL | 43076.80 | promotion | 2023-08-10 | 2024-03-31 |
| 4669 | 4406 | NULL | 50100.00 | 50100.00 | merit_increase | 2024-04-01 | 2024-06-09 |
| 5062 | 5661 | NULL | 42800.00 | 42800.00 | merit_increase | 2024-04-01 | 2025-02-20 |
| 6843 | 6321 | NULL | 123100.00 | 123100.00 | promotion | 2026-02-04 | 2026-03-31 |
| 6886 | 6696 | NULL | 61800.00 | 61800.00 | hire | 2026-03-10 | 2026-08-19 |

```sql
select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from (select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation order by md5(concat('p2-qa-sample:', concat_ws('|', cast(compensation_id as varchar)))), compensation_id limit 20) as picked order by compensation_id
```
