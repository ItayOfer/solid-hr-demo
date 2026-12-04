# core_clock_punches

Every clock-in and clock-out on the time clocks, linked to the scheduled shift it belongs to, with the anomaly flags from staging. Nothing is deleted: anomalies stay, flagged.

Shown: 20 of 1,396,187 rows, picked by a seeded hash of the primary key (punch_id). Columns in spec order. Contact details are the generator's fictional ones.

| punch_id | employee_id | site_id | shift_id | device_id | punch_type | punch_local_at | work_date | is_double_punch | is_missing_clock_out | is_late_arrival |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 91367 | 5274 | south | 46479 | S-TC-04 | in | 2023-04-09 11:55:03 | 2023-04-09 | false | false | false |
| 172623 | 4052 | south | 87357 | S-TC-02 | in | 2023-07-06 07:55:48 | 2023-07-06 | false | false | false |
| 267309 | 5544 | north | 135501 | N-TC-02 | in | 2023-10-13 07:56:42 | 2023-10-13 | false | false | false |
| 269496 | 4051 | north | 136085 | N-TC-04 | out | 2023-10-15 15:41:13 | 2023-10-15 | false | false | false |
| 288711 | 4803 | south | 146190 | S-TC-01 | in | 2023-11-04 05:53:37 | 2023-11-04 | false | false | false |
| 491776 | 1887 | north | 248832 | N-TC-04 | in | 2024-05-28 11:54:27 | 2024-05-28 | false | false | false |
| 611570 | 6097 | south | 309841 | S-TC-03 | in | 2024-09-28 07:55:53 | 2024-09-28 | false | false | false |
| 622383 | 3923 | south | 315021 | S-TC-02 | in | 2024-10-09 05:57:58 | 2024-10-09 | false | false | false |
| 696933 | 4146 | south | 352431 | S-TC-01 | out | 2024-12-19 16:04:01 | 2024-12-19 | false | false | false |
| 704574 | 5959 | north | 356885 | N-TC-02 | in | 2024-12-27 07:55:45 | 2024-12-27 | false | false | false |
| 707278 | 5180 | south | 357711 | S-TC-04 | out | 2024-12-29 18:37:23 | 2024-12-29 | false | false | false |
| 857523 | 6340 | north | 434437 | N-TC-02 | out | 2025-05-31 14:22:49 | 2025-05-31 | false | false | false |
| 858165 | 4684 | north | 434580 | N-TC-02 | in | 2025-06-01 07:55:07 | 2025-06-01 | false | false | false |
| 902057 | 5867 | north | 456661 | N-TC-01 | out | 2025-07-16 16:24:27 | 2025-07-16 | false | false | false |
| 904324 | 6429 | south | 457956 | S-TC2-02 | out | 2025-07-18 20:20:06 | 2025-07-18 | false | false | false |
| 940349 | 6182 | south | 476041 | S-TC2-04 | out | 2025-08-23 16:24:33 | 2025-08-23 | false | false | false |
| 987617 | 6190 | south | 500181 | S-TC2-02 | in | 2025-10-11 05:55:00 | 2025-10-11 | false | false | false |
| 1095485 | 6366 | south | 554749 | S-TC2-04 | in | 2026-01-27 11:57:35 | 2026-01-27 | false | false | false |
| 1207675 | 6107 | north | 611337 | N-TC-04 | out | 2026-05-21 14:26:11 | 2026-05-21 | false | false | false |
| 1333276 | 6870 | north | 674883 | N-TC-04 | out | 2026-09-28 16:15:11 | 2026-09-28 | false | false | false |

```sql
select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from (select punch_id, employee_id, site_id, shift_id, device_id, punch_type, punch_local_at, work_date, is_double_punch, is_missing_clock_out, is_late_arrival from core_clock_punches order by md5(concat('p2-qa-sample:core_clock_punches:', concat_ws('|', cast(punch_id as varchar)))), punch_id limit 20) as picked order by punch_id
```
