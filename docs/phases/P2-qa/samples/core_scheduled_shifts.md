# core_scheduled_shifts

The shift roster: who was scheduled to work, where, from when to when, and whether a manager or the AI shift planner made the roster.

Shown: 20 of 705,205 rows, picked by a seeded hash of the primary key (shift_id). Columns in spec order. Contact details are the generator's fictional ones.

| shift_id | employee_id | site_id | shift_date | shift_start_time | shift_end_time | break_minutes | scheduled_hours | planning_method |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 22309 | 4933 | south | 2023-02-17 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 74510 | 5338 | north | 2023-06-07 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 89854 | 5088 | north | 2023-07-11 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 90696 | 4437 | south | 2023-07-13 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 113888 | 5440 | south | 2023-08-29 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 148327 | 4213 | north | 2023-11-09 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 151751 | 5537 | north | 2023-11-16 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 152884 | 5649 | south | 2023-11-18 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 179918 | 5756 | support | 2024-01-09 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 282270 | 6024 | north | 2024-08-05 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 295803 | 5988 | south | 2024-09-01 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 366985 | 4229 | south | 2025-01-18 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 396667 | 5785 | north | 2025-03-19 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 408820 | 5936 | north | 2025-04-12 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 464854 | 5879 | north | 2025-08-04 | 06:00:00 | 14:30:00 | 30 | 8.00 | ai_planner |
| 464859 | 5898 | support | 2025-08-04 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 488317 | 6273 | south | 2025-09-20 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 542512 | 6464 | south | 2026-01-04 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 587073 | 2924 | south | 2026-04-06 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 676389 | 5656 | north | 2026-10-04 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |

```sql
select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from (select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from core_scheduled_shifts order by md5(concat('p2-qa-sample:', concat_ws('|', cast(shift_id as varchar)))), shift_id limit 20) as picked order by shift_id
```
