# core_scheduled_shifts

The shift roster: who was scheduled to work, where, from when to when, and whether a manager or the AI shift planner made the roster.

Shown: 20 of 706,938 rows, picked by a seeded hash of the primary key (shift_id). Columns in spec order. Contact details are the generator's fictional ones.

| shift_id | employee_id | site_id | shift_date | shift_start_time | shift_end_time | break_minutes | scheduled_hours | planning_method |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 22309 | 5260 | north | 2023-02-17 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 74510 | 2317 | south | 2023-06-08 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 89854 | 5454 | north | 2023-07-11 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 90696 | 4950 | south | 2023-07-13 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 113888 | 3797 | support | 2023-08-30 | 10:00:00 | 18:30:00 | 30 | 8.00 | manual |
| 148327 | 5022 | support | 2023-11-09 | 10:00:00 | 18:30:00 | 30 | 8.00 | manual |
| 151751 | 3457 | support | 2023-11-17 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 152884 | 4250 | north | 2023-11-19 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 179918 | 3236 | south | 2024-01-10 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 282270 | 5165 | north | 2024-08-05 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 295803 | 4492 | north | 2024-09-01 | 06:00:00 | 14:30:00 | 30 | 8.00 | ai_planner |
| 366985 | 6052 | support | 2025-01-17 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 396667 | 4366 | north | 2025-03-19 | 09:00:00 | 17:30:00 | 30 | 8.00 | ai_planner |
| 408820 | 6132 | support | 2025-04-11 | 10:00:00 | 18:30:00 | 30 | 8.00 | manual |
| 464854 | 6308 | south | 2025-08-03 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 464859 | 6316 | south | 2025-08-03 | 06:00:00 | 14:30:00 | 30 | 8.00 | ai_planner |
| 488317 | 6358 | north | 2025-09-19 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 542512 | 5805 | north | 2026-01-03 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 587073 | 5970 | north | 2026-04-03 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 676389 | 4312 | support | 2026-10-01 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |

```sql
select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from (select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from core_scheduled_shifts order by md5(concat('p2-qa-sample:', concat_ws('|', cast(shift_id as varchar)))), shift_id limit 20) as picked order by shift_id
```
