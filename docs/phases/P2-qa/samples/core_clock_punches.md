# core_clock_punches

Every clock-in and clock-out on the time clocks, linked to the scheduled shift it belongs to, with the anomaly flags from staging. Nothing is deleted: anomalies stay, flagged.

Shown: 20 of 1,396,185 rows, picked by a seeded hash of the primary key (punch_id). Columns in spec order. Contact details are the generator's fictional ones.

| punch_id | employee_id | site_id | shift_id | device_id | punch_type | punch_local_at | work_date | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 74510 | 3809 | north | 37813 | N-TC-01 | in | 2023-03-23 07:56:20 | 2023-03-23 | false | false | false |
| 90696 | 5219 | south | 46297 | S-TC-02 | in | 2023-04-09 05:57:50 | 2023-04-09 | false | false | false |
| 113888 | 4909 | north | 57769 | N-TC-02 | out | 2023-05-03 15:22:32 | 2023-05-03 | false | false | false |
| 148327 | 5372 | support | 75377 | SUP-TC-01 | in | 2023-06-09 11:56:37 | 2023-06-09 | false | false | false |
| 151751 | 3160 | south | 76787 | S-TC-02 | in | 2023-06-13 07:58:40 | 2023-06-13 | false | false | false |
| 282270 | 5585 | south | 142792 | S-TC-03 | out | 2023-10-28 20:56:37 | 2023-10-28 | false | false | false |
| 464854 | 5661 | south | 235380 | S-TC-01 | out | 2024-04-30 20:47:07 | 2024-04-30 | false | false | false |
| 587073 | 3913 | support | 297151 | SUP-TC-02 | in | 2024-09-04 07:56:26 | 2024-09-04 | false | false | false |
| 773595 | 5920 | north | 391552 | N-TC-01 | out | 2025-03-07 16:27:17 | 2025-03-07 | false | false | false |
| 814785 | 6263 | south | 412895 | S-TC2-04 | out | 2025-04-18 15:32:55 | 2025-04-18 | false | false | false |
| 874917 | 5914 | south | 443208 | S-TC2-04 | in | 2025-06-18 11:57:16 | 2025-06-18 | false | false | false |
| 901893 | 3582 | support | 456593 | SUP-TC-01 | in | 2025-07-17 11:53:51 | 2025-07-17 | false | false | false |
| 924483 | 6372 | north | 468147 | N-TC-04 | out | 2025-08-08 20:24:27 | 2025-08-08 | false | false | false |
| 958478 | 3100 | north | 484914 | N-TC-01 | out | 2025-09-12 16:27:30 | 2025-09-12 | false | false | false |
| 1044573 | 6241 | north | 528938 | N-TC-03 | out | 2025-12-07 14:23:46 | 2025-12-07 | false | false | false |
| 1049933 | 5939 | north | 531764 | N-TC-03 | in | 2025-12-12 07:55:30 | 2025-12-12 | false | false | false |
| 1094706 | 6124 | north | 554100 | N-TC-04 | out | 2026-01-26 20:24:32 | 2026-01-26 | false | false | false |
| 1206817 | 4975 | support | 610875 | SUP-TC-02 | in | 2026-05-20 11:54:15 | 2026-05-20 | false | true | false |
| 1216559 | 5703 | south | 615950 | S-TC2-01 | in | 2026-05-31 05:58:49 | 2026-05-31 | false | false | false |
| 1221018 | 6678 | south | 618236 | S-TC2-04 | out | 2026-06-04 16:02:12 | 2026-06-04 | false | false | false |

```sql
select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from (select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches order by md5(concat('p2-qa-sample:', concat_ws('|', cast(punch_id as varchar)))), punch_id limit 20) as picked order by punch_id
```
