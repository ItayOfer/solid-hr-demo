# core_scheduled_shifts

The shift roster: who was scheduled to work, where, from when to when, and whether a manager or the AI shift planner made the roster.

Shown: 20 of 705,205 rows, picked by a seeded hash of the primary key (shift_id). Columns in spec order. Contact details are the generator's fictional ones.

| shift_id | employee_id | site_id | shift_date | shift_start_time | shift_end_time | break_minutes | scheduled_hours | planning_method |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 45250 | 4012 | south | 2023-04-07 | 07:00:00 | 15:30:00 | 30 | 8.00 | manual |
| 94290 | 5296 | north | 2023-07-20 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 101630 | 5197 | north | 2023-08-04 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 111022 | 5558 | support | 2023-08-23 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 148750 | 3308 | south | 2023-11-11 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 168353 | 4733 | north | 2023-12-17 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 228620 | 4047 | support | 2024-04-18 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 232411 | 5510 | south | 2024-04-25 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 318438 | 1846 | support | 2024-10-17 | 10:00:00 | 18:30:00 | 30 | 8.00 | manual |
| 327086 | 6122 | north | 2024-11-02 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 391921 | 5466 | support | 2025-03-10 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 417193 | 4435 | support | 2025-04-29 | 10:00:00 | 18:30:00 | 30 | 8.00 | manual |
| 479199 | 6330 | south | 2025-09-02 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 490377 | 6323 | north | 2025-09-24 | 06:00:00 | 14:30:00 | 30 | 8.00 | ai_planner |
| 493901 | 6329 | south | 2025-10-01 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 516411 | 6413 | south | 2025-11-16 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 542610 | 2772 | north | 2026-01-05 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 568400 | 5325 | north | 2026-02-27 | 06:00:00 | 14:30:00 | 30 | 8.00 | ai_planner |
| 630057 | 4034 | north | 2026-07-02 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 634501 | 2974 | south | 2026-07-12 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |

```sql
select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from (select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from core_scheduled_shifts order by md5(concat('p2-qa-sample:core_scheduled_shifts:', concat_ws('|', cast(shift_id as varchar)))), shift_id limit 20) as picked order by shift_id
```
