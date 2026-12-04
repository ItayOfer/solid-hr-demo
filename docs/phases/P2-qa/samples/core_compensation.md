# core_compensation

Base pay over time, one row per period of unchanged pay rate, with the rate turned into a yearly figure so hourly and salaried pay compare. Goes back to the hire date (before 2023 too).

Shown: 20 of 7,855 rows, picked by a seeded hash of the primary key (compensation_id). Columns in spec order. Contact details are the generator's fictional ones.

| compensation_id | employee_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 263 | 1887 | 15.25 | NULL | 31720.00 | merit_increase | 2016-04-01 | 2017-03-31 |
| 568 | 2603 | NULL | 165800.00 | 165800.00 | merit_increase | 2018-04-01 | 2019-03-31 |
| 792 | 2877 | 16.70 | NULL | 34736.00 | merit_increase | 2019-04-01 | 2020-03-31 |
| 803 | 2974 | 18.52 | NULL | 38521.60 | market_adjustment | 2019-04-01 | 2020-03-31 |
| 924 | 3921 | 16.85 | NULL | 35048.00 | hire | 2019-05-26 | 2020-03-31 |
| 1499 | 1846 | NULL | 95800.00 | 95800.00 | merit_increase | 2021-04-01 | 2022-03-31 |
| 1635 | 3658 | 18.42 | NULL | 38313.60 | market_adjustment | 2021-04-01 | 2022-03-31 |
| 1683 | 3912 | 15.76 | NULL | 32780.80 | merit_increase | 2021-04-01 | 2022-03-31 |
| 2176 | 2941 | 19.73 | NULL | 41038.40 | merit_increase | 2022-04-01 | 2022-10-08 |
| 2953 | 4410 | 20.35 | NULL | 42328.00 | promotion | 2023-02-01 | 2023-03-31 |
| 3054 | 2226 | 24.13 | NULL | 50190.40 | merit_increase | 2023-04-01 | 2023-11-03 |
| 3152 | 3527 | 17.48 | NULL | 36358.40 | merit_increase | 2023-04-01 | 2024-03-31 |
| 3276 | 4192 | 19.89 | NULL | 41371.20 | merit_increase | 2023-04-01 | 2023-12-05 |
| 3758 | 5435 | NULL | 89800.00 | 89800.00 | hire | 2023-04-11 | 2024-03-31 |
| 3779 | 5453 | 18.45 | NULL | 38376.00 | hire | 2023-04-24 | 2024-03-31 |
| 4068 | 5709 | 18.05 | NULL | 37544.00 | hire | 2023-11-16 | 2024-03-31 |
| 4669 | 5035 | 19.87 | NULL | 41329.60 | merit_increase | 2024-04-01 | 2025-03-31 |
| 5062 | 5920 | NULL | 59800.00 | 59800.00 | hire | 2024-05-07 | 2025-03-31 |
| 6843 | 3741 | NULL | 176300.00 | 176300.00 | merit_increase | 2026-04-01 | NULL |
| 6886 | 4176 | 23.06 | NULL | 47964.80 | merit_increase | 2026-04-01 | 2026-05-05 |

```sql
select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from (select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation order by md5(concat('p2-qa-sample:', concat_ws('|', cast(compensation_id as varchar)))), compensation_id limit 20) as picked order by compensation_id
```
