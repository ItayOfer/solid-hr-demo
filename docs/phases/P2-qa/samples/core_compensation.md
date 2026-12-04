# core_compensation

Base pay over time, one row per period of unchanged pay rate, with the rate turned into a yearly figure so hourly and salaried pay compare. Goes back to the hire date (before 2023 too).

Shown: 20 of 8,030 rows, picked by a seeded hash of the primary key (compensation_id). Columns in spec order. Contact details are the generator's fictional ones.

| compensation_id | employee_id | hourly_rate_usd | annual_salary_usd | annualized_pay_usd | change_reason | valid_from_date | valid_to_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 263 | 1965 | NULL | 40200.00 | 40200.00 | merit_increase | 2016-04-01 | 2017-03-31 |
| 568 | 2432 | 17.02 | NULL | 35401.60 | merit_increase | 2018-04-01 | 2018-07-18 |
| 792 | 2421 | 16.12 | NULL | 33529.60 | merit_increase | 2019-04-01 | 2020-03-31 |
| 803 | 2592 | NULL | 157300.00 | 157300.00 | merit_increase | 2019-04-01 | 2020-03-31 |
| 924 | 3708 | 16.50 | NULL | 34320.00 | merit_increase | 2019-04-01 | 2020-03-31 |
| 1499 | 4055 | NULL | 62400.00 | 62400.00 | promotion | 2021-03-13 | 2021-03-31 |
| 1635 | 3253 | 16.14 | NULL | 33571.20 | merit_increase | 2021-04-01 | 2022-03-31 |
| 1683 | 3634 | NULL | 55300.00 | 55300.00 | merit_increase | 2021-04-01 | 2022-03-31 |
| 2176 | 4258 | 18.92 | NULL | 39353.60 | promotion | 2022-03-21 | 2022-03-31 |
| 2953 | 5207 | 18.80 | NULL | 39104.00 | hire | 2022-09-28 | 2023-03-31 |
| 3054 | 3896 | NULL | 48300.00 | 48300.00 | promotion | 2022-12-01 | 2023-01-03 |
| 3152 | 5375 | 19.50 | NULL | 40560.00 | hire | 2023-02-17 | 2023-08-15 |
| 3276 | 2971 | NULL | 140200.00 | 140200.00 | merit_increase | 2023-04-01 | 2024-03-31 |
| 3758 | 5035 | 18.35 | NULL | 38168.00 | merit_increase | 2023-04-01 | 2023-05-22 |
| 3779 | 5090 | 17.92 | NULL | 37273.60 | merit_increase | 2023-04-01 | 2024-03-31 |
| 4068 | 5551 | NULL | 94900.00 | 94900.00 | hire | 2023-07-25 | 2024-03-31 |
| 4669 | 4292 | 19.56 | NULL | 40684.80 | merit_increase | 2024-04-01 | 2025-03-31 |
| 5062 | 5655 | 17.83 | NULL | 37086.40 | merit_increase | 2024-04-01 | 2024-04-11 |
| 6843 | 6650 | NULL | 111000.00 | 111000.00 | hire | 2026-01-26 | 2026-06-09 |
| 6886 | 5479 | NULL | 49000.00 | 49000.00 | promotion | 2026-03-04 | 2026-03-31 |

```sql
select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from (select compensation_id, employee_id, hourly_rate_usd, annual_salary_usd, annualized_pay_usd, change_reason, valid_from_date, valid_to_date from core_compensation order by md5(concat('p2-qa-sample:', concat_ws('|', cast(compensation_id as varchar)))), compensation_id limit 20) as picked order by compensation_id
```
