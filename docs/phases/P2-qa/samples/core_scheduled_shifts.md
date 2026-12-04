# core_scheduled_shifts

The shift roster: who was scheduled to work, where, from when to when, and whether a manager or the AI shift planner made the roster.

Shown: 20 of 706,631 rows, picked by a seeded hash of the primary key (shift_id). Columns in spec order. Contact details are the generator's fictional ones.

| shift_id | employee_id | site_id | shift_date | shift_start_time | shift_end_time | break_minutes | scheduled_hours | planning_method |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 22309 | 5183 | south | 2023-02-17 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 74510 | 3805 | support | 2023-06-08 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 89854 | 4255 | south | 2023-07-12 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 90696 | 5481 | north | 2023-07-13 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 113888 | 3529 | north | 2023-08-30 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 148327 | 2213 | support | 2023-11-09 | 10:00:00 | 18:30:00 | 30 | 8.00 | manual |
| 151751 | 5216 | south | 2023-11-16 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 152884 | 5312 | south | 2023-11-18 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 179918 | 5007 | south | 2024-01-09 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 282270 | 5684 | north | 2024-08-04 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 295803 | 4579 | north | 2024-08-31 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 366985 | 5947 | north | 2025-01-16 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 396667 | 3475 | south | 2025-03-18 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 408820 | 6239 | north | 2025-04-10 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 464854 | 5583 | south | 2025-08-02 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 464859 | 5621 | north | 2025-08-02 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 488317 | 6002 | support | 2025-09-18 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 542512 | 5947 | north | 2026-01-02 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 587073 | 2314 | north | 2026-04-03 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 676389 | 5812 | north | 2026-10-01 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |

```sql
select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from (select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from core_scheduled_shifts order by md5(concat('p2-qa-sample:', concat_ws('|', cast(shift_id as varchar)))), shift_id limit 20) as picked order by shift_id
```
