# core_scheduled_shifts

The shift roster: who was scheduled to work, where, from when to when, and whether a manager or the AI shift planner made the roster.

Shown: 20 of 706,545 rows, picked by a seeded hash of the primary key (shift_id). Columns in spec order. Contact details are the generator's fictional ones.

| shift_id | employee_id | site_id | shift_date | shift_start_time | shift_end_time | break_minutes | scheduled_hours | planning_method |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 45250 | 3073 | south | 2023-04-07 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 94290 | 4660 | south | 2023-07-20 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 101630 | 4631 | south | 2023-08-04 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 111022 | 5435 | north | 2023-08-23 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 148750 | 5178 | south | 2023-11-09 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 168353 | 5737 | south | 2023-12-16 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 228620 | 2877 | south | 2024-04-17 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 232411 | 5066 | south | 2024-04-24 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 318438 | 6071 | south | 2024-10-15 | 12:00:00 | 20:30:00 | 30 | 8.00 | manual |
| 327086 | 5863 | south | 2024-11-01 | 08:00:00 | 16:30:00 | 30 | 8.00 | manual |
| 391921 | 4549 | south | 2025-03-08 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 417193 | 3692 | south | 2025-04-27 | 06:00:00 | 14:30:00 | 30 | 8.00 | manual |
| 479199 | 6341 | south | 2025-08-29 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 490377 | 4681 | support | 2025-09-22 | 10:00:00 | 18:30:00 | 30 | 8.00 | manual |
| 493901 | 4595 | north | 2025-09-29 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 516411 | 4473 | support | 2025-11-14 | 10:00:00 | 18:30:00 | 30 | 8.00 | manual |
| 542610 | 5589 | north | 2026-01-02 | 08:00:00 | 16:30:00 | 30 | 8.00 | ai_planner |
| 568400 | 6557 | north | 2026-02-24 | 06:00:00 | 14:30:00 | 30 | 8.00 | ai_planner |
| 630057 | 6628 | north | 2026-06-29 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |
| 634501 | 6159 | north | 2026-07-09 | 12:00:00 | 20:30:00 | 30 | 8.00 | ai_planner |

```sql
select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from (select shift_id, employee_id, site_id, shift_date, shift_start_time, shift_end_time, break_minutes, scheduled_hours, planning_method from core_scheduled_shifts order by md5(concat('p2-qa-sample:core_scheduled_shifts:', concat_ws('|', cast(shift_id as varchar)))), shift_id limit 20) as picked order by shift_id
```
