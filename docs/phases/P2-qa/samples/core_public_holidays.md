# core_public_holidays

Public holidays observed at every site, for every year from 2010 to 2026, so the calendars are right in every year. Nobody is scheduled on them and they don't count as leave days.

Shown: 20 of 158 rows, picked by a seeded hash of the primary key (holiday_date). Columns in spec order. Contact details are the generator's fictional ones.

| holiday_date | holiday_name |
| --- | --- |
| 2010-07-05 | Independence Day (observed) |
| 2010-12-31 | New Year's Day (observed) |
| 2012-11-12 | Veterans Day (observed) |
| 2013-02-18 | Presidents' Day |
| 2013-11-28 | Thanksgiving Day |
| 2015-01-19 | Martin Luther King Jr. Day |
| 2015-05-25 | Memorial Day |
| 2016-01-01 | New Year's Day |
| 2018-02-19 | Presidents' Day |
| 2018-09-03 | Labor Day |
| 2021-09-06 | Labor Day |
| 2021-11-11 | Veterans Day |
| 2021-12-24 | Christmas Day (observed) |
| 2022-02-21 | Presidents' Day |
| 2022-06-20 | Juneteenth (observed) |
| 2023-01-02 | New Year's Day (observed) |
| 2024-01-01 | New Year's Day |
| 2024-09-02 | Labor Day |
| 2024-12-25 | Christmas Day |
| 2026-09-07 | Labor Day |

```sql
select holiday_date, holiday_name from (select holiday_date, holiday_name from core_public_holidays order by md5(concat('p2-qa-sample:core_public_holidays:', concat_ws('|', cast(holiday_date as varchar)))), holiday_date limit 20) as picked order by holiday_date
```
