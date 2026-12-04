# core_clock_punches

Every clock-in and clock-out on the time clocks, linked to the scheduled shift it belongs to, with the anomaly flags from staging. Nothing is deleted: anomalies stay, flagged.

Shown: 20 of 1,393,434 rows, picked by a seeded hash of the primary key (punch_id). Columns in spec order. Contact details are the generator's fictional ones.

| punch_id | employee_id | site_id | shift_id | device_id | punch_type | punch_local_at | work_date | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 74510 | 4903 | support | 37657 | SUP-TC-01 | out | 2023-03-22 20:27:22 | 2023-03-22 | false | false | false |
| 90696 | 4567 | south | 45839 | S-TC-02 | out | 2023-04-08 18:22:02 | 2023-04-08 | false | false | false |
| 113888 | 5387 | south | 58083 | S-TC-04 | in | 2023-05-03 07:54:44 | 2023-05-03 | false | false | false |
| 148327 | 3732 | south | 74687 | S-TC-03 | out | 2023-06-08 20:25:25 | 2023-06-08 | false | false | false |
| 151751 | 3049 | south | 76474 | S-TC-01 | out | 2023-06-12 16:51:36 | 2023-06-12 | false | false | false |
| 282270 | 3718 | north | 142763 | N-TC-02 | in | 2023-10-29 05:55:29 | 2023-10-29 | false | false | false |
| 464854 | 3191 | support | 235038 | SUP-TC-01 | out | 2024-05-01 18:25:25 | 2024-05-01 | false | false | false |
| 587073 | 2489 | south | 296926 | S-TC-02 | in | 2024-09-05 11:56:36 | 2024-09-05 | false | false | false |
| 773595 | 6057 | north | 391562 | N-TC-02 | out | 2025-03-09 16:29:40 | 2025-03-09 | false | false | false |
| 814785 | 5897 | south | 412786 | S-TC2-01 | in | 2025-04-20 11:56:39 | 2025-04-20 | false | false | false |
| 874917 | 6290 | south | 443434 | S-TC2-03 | in | 2025-06-21 05:54:18 | 2025-06-21 | false | false | false |
| 901893 | 6371 | south | 457032 | S-TC2-04 | in | 2025-07-19 05:58:31 | 2025-07-19 | false | false | false |
| 924483 | 5545 | north | 468327 | N-TC-01 | in | 2025-08-11 05:53:45 | 2025-08-11 | false | false | false |
| 958478 | 6474 | south | 485308 | S-TC2-01 | out | 2025-09-14 20:22:17 | 2025-09-14 | false | false | false |
| 1044573 | 5982 | north | 528878 | N-TC-03 | out | 2025-12-09 15:24:34 | 2025-12-09 | false | false | false |
| 1049933 | 4239 | north | 531511 | N-TC-04 | in | 2025-12-14 07:55:34 | 2025-12-14 | false | false | false |
| 1094706 | 6575 | north | 554194 | N-TC-01 | out | 2026-01-28 22:59:55 | 2026-01-28 | false | false | false |
| 1206817 | 6377 | south | 611227 | S-TC2-04 | in | 2026-05-23 05:53:41 | 2026-05-23 | false | false | false |
| 1216559 | 6418 | south | 615786 | S-TC2-01 | out | 2026-06-02 20:21:44 | 2026-06-02 | false | false | false |
| 1221018 | 4779 | north | 618077 | N-TC-02 | in | 2026-06-07 07:57:21 | 2026-06-07 | false | false | false |

```sql
select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from (select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches order by md5(concat('p2-qa-sample:', concat_ws('|', cast(punch_id as varchar)))), punch_id limit 20) as picked order by punch_id
```
