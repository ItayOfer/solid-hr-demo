# core_clock_punches

Every clock-in and clock-out on the time clocks, linked to the scheduled shift it belongs to, with the anomaly flags from staging. Nothing is deleted: anomalies stay, flagged.

Shown: 20 of 1,396,724 rows, picked by a seeded hash of the primary key (punch_id). Columns in spec order. Contact details are the generator's fictional ones.

| punch_id | employee_id | site_id | shift_id | device_id | punch_type | punch_local_at | work_date | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 74510 | 3690 | south | 37802 | S-TC-01 | in | 2023-03-23 07:54:24 | 2023-03-23 | false | false | false |
| 90696 | 4132 | south | 46100 | S-TC-04 | in | 2023-04-09 05:53:05 | 2023-04-09 | false | false | false |
| 113888 | 5050 | north | 57957 | N-TC-04 | in | 2023-05-03 07:54:36 | 2023-05-03 | false | false | false |
| 148327 | 2489 | support | 75044 | SUP-TC-01 | in | 2023-06-09 07:53:14 | 2023-06-09 | false | false | false |
| 151751 | 4439 | north | 76516 | N-TC-03 | out | 2023-06-12 21:44:56 | 2023-06-12 | false | false | false |
| 282270 | 4864 | north | 142777 | N-TC-02 | out | 2023-10-29 14:24:40 | 2023-10-29 | false | false | false |
| 464854 | 5565 | south | 235707 | S-TC-03 | in | 2024-05-01 07:55:21 | 2024-05-01 | false | false | false |
| 587073 | 3951 | south | 296749 | S-TC-03 | out | 2024-09-04 21:29:05 | 2024-09-04 | true | false | false |
| 773595 | 6107 | south | 391786 | S-TC-02 | in | 2025-03-09 07:56:24 | 2025-03-09 | false | false | false |
| 814785 | 5467 | south | 412703 | S-TC2-02 | in | 2025-04-19 11:55:10 | 2025-04-19 | false | false | false |
| 874917 | 6292 | north | 443317 | N-TC-01 | in | 2025-06-20 11:54:46 | 2025-06-20 | false | false | false |
| 901893 | 6359 | north | 456911 | N-TC-03 | in | 2025-07-18 11:57:42 | 2025-07-18 | false | false | false |
| 924483 | 4326 | north | 468141 | N-TC-03 | in | 2025-08-10 05:54:23 | 2025-08-10 | false | false | false |
| 958478 | 5912 | north | 485093 | N-TC-02 | out | 2025-09-13 20:23:22 | 2025-09-13 | false | false | false |
| 1044573 | 6551 | north | 529062 | N-TC-02 | out | 2025-12-08 15:58:01 | 2025-12-08 | false | false | false |
| 1049933 | 3208 | north | 531495 | N-TC-01 | in | 2025-12-13 07:53:22 | 2025-12-13 | false | false | false |
| 1094706 | 4492 | north | 554082 | N-TC-04 | out | 2026-01-27 14:21:11 | 2026-01-27 | false | false | false |
| 1206817 | 6138 | support | 610869 | SUP-TC-01 | out | 2026-05-20 18:23:01 | 2026-05-20 | false | false | false |
| 1216559 | 6349 | north | 615920 | N-TC-03 | out | 2026-05-31 14:25:34 | 2026-05-31 | false | false | false |
| 1221018 | 2267 | south | 617672 | S-TC2-03 | out | 2026-06-04 20:25:14 | 2026-06-04 | false | false | false |

```sql
select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from (select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches order by md5(concat('p2-qa-sample:', concat_ws('|', cast(punch_id as varchar)))), punch_id limit 20) as picked order by punch_id
```
