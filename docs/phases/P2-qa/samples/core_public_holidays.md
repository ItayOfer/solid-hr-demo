# core_public_holidays

Public holidays observed at every site, for every year from 2010 to 2026, so the calendars are right in every year. Nobody is scheduled on them and they don't count as leave days.

Shown: 20 of 158 rows, picked by a seeded hash of the primary key (holiday_date). Columns in spec order. Contact details are the generator's fictional ones.

| holiday_date | holiday_name |
| --- | --- |
| 2010-12-24 | Christmas Day (observed) |
| 2013-01-01 | New Year's Day |
| 2014-11-27 | Thanksgiving Day |
| 2015-02-16 | Presidents' Day |
| 2016-01-01 | New Year's Day |
| 2016-11-11 | Veterans Day |
| 2017-11-10 | Veterans Day (observed) |
| 2019-01-21 | Martin Luther King Jr. Day |
| 2021-02-15 | Presidents' Day |
| 2021-12-24 | Christmas Day (observed) |
| 2022-09-05 | Labor Day |
| 2022-11-24 | Thanksgiving Day |
| 2023-01-16 | Martin Luther King Jr. Day |
| 2023-02-20 | Presidents' Day |
| 2023-05-29 | Memorial Day |
| 2024-01-15 | Martin Luther King Jr. Day |
| 2024-11-28 | Thanksgiving Day |
| 2025-11-11 | Veterans Day |
| 2026-02-16 | Presidents' Day |
| 2026-05-25 | Memorial Day |

```sql
select holiday_date, holiday_name from (select holiday_date, holiday_name from core_public_holidays order by md5(concat('p2-qa-sample:', concat_ws('|', cast(holiday_date as varchar)))), holiday_date limit 20) as picked order by holiday_date
```
