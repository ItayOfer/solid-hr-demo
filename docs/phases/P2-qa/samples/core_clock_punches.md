# core_clock_punches

Every clock-in and clock-out on the time clocks, linked to the scheduled shift it belongs to, with the anomaly flags from staging. Nothing is deleted: anomalies stay, flagged.

Shown: 20 of 1,393,434 rows, picked by a seeded hash of the primary key (punch_id). Columns in spec order. Contact details are the generator's fictional ones.

| punch_id | employee_id | site_id | shift_id | device_id | punch_type | punch_local_at | work_date | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 91367 | 5196 | south | 46372 | S-TC-02 | out | 2023-04-09 15:44:17 | 2023-04-09 | false | false | false |
| 172623 | 5430 | south | 87607 | S-TC-04 | in | 2023-07-06 11:53:18 | 2023-07-06 | false | false | false |
| 267309 | 5326 | south | 135273 | S-TC-02 | out | 2023-10-13 14:51:46 | 2023-10-13 | false | false | false |
| 269496 | 5596 | south | 136722 | S-TC-04 | in | 2023-10-16 05:55:39 | 2023-10-16 | false | false | false |
| 288711 | 5365 | north | 146073 | N-TC-03 | out | 2023-11-04 15:06:51 | 2023-11-04 | false | false | false |
| 491776 | 5553 | north | 249033 | N-TC-03 | out | 2024-05-29 16:24:13 | 2024-05-29 | false | false | false |
| 611570 | 5568 | south | 309465 | S-TC-02 | out | 2024-09-29 17:16:20 | 2024-09-29 | false | false | false |
| 622383 | 5546 | support | 315198 | SUP-TC-02 | in | 2024-10-10 07:57:12 | 2024-10-10 | false | false | false |
| 696933 | 5414 | south | 352582 | S-TC-01 | out | 2024-12-20 17:20:57 | 2024-12-20 | false | false | false |
| 704574 | 5535 | south | 356587 | S-TC-04 | out | 2024-12-28 14:22:08 | 2024-12-28 | false | false | false |
| 707278 | 6069 | north | 358463 | N-TC-03 | in | 2024-12-31 05:53:58 | 2024-12-31 | false | false | false |
| 857523 | 4793 | support | 434022 | SUP-TC-02 | out | 2025-06-02 18:23:20 | 2025-06-02 | false | false | false |
| 858165 | 5527 | north | 434633 | N-TC-04 | in | 2025-06-03 11:56:49 | 2025-06-03 | false | false | false |
| 902057 | 6027 | south | 456903 | S-TC2-03 | in | 2025-07-19 11:53:16 | 2025-07-19 | false | false | false |
| 904324 | 6029 | south | 457871 | S-TC2-02 | out | 2025-07-21 17:22:39 | 2025-07-21 | false | false | false |
| 940349 | 6224 | south | 476129 | S-TC2-03 | out | 2025-08-26 17:11:02 | 2025-08-26 | false | false | false |
| 987617 | 5651 | north | 500179 | N-TC-01 | in | 2025-10-14 05:56:42 | 2025-10-14 | false | false | false |
| 1095485 | 6629 | south | 554750 | S-TC2-03 | out | 2026-01-29 17:24:37 | 2026-01-29 | false | false | false |
| 1207675 | 6161 | north | 611171 | N-TC-04 | out | 2026-05-23 21:52:57 | 2026-05-23 | false | false | false |
| 1333276 | 6661 | south | 675132 | S-TC2-02 | in | 2026-10-01 05:54:30 | 2026-10-01 | false | false | false |

```sql
select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from (select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches order by md5(concat('p2-qa-sample:core_clock_punches:', concat_ws('|', cast(punch_id as varchar)))), punch_id limit 20) as picked order by punch_id
```
