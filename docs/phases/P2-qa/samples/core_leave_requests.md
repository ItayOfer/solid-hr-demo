# core_leave_requests

Leave requests, whole days only, with their status. Approved requests of one person never overlap.

Shown: 20 of 17,664 rows, picked by a seeded hash of the primary key (leave_request_id). Columns in spec order. Contact details are the generator's fictional ones.

| leave_request_id | employee_id | leave_type_id | start_date | end_date | leave_days | request_status | requested_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 792 | 2899 | vacation | 2023-04-04 | 2023-04-06 | 3 | approved | 2023-01-27 |
| 803 | 5284 | vacation | 2023-03-20 | 2023-03-24 | 5 | approved | 2023-01-27 |
| 924 | 4196 | sick | 2023-02-03 | 2023-02-08 | 4 | approved | 2023-02-05 |
| 2176 | 4781 | vacation | 2023-07-17 | 2023-07-21 | 5 | approved | 2023-05-15 |
| 2953 | 5554 | vacation | 2023-07-28 | 2023-08-01 | 3 | approved | 2023-07-21 |
| 3276 | 3215 | vacation | 2023-09-05 | 2023-09-08 | 4 | approved | 2023-08-18 |
| 3779 | 4307 | vacation | 2023-10-31 | 2023-11-01 | 2 | approved | 2023-09-30 |
| 4068 | 5683 | vacation | 2023-11-01 | 2023-11-01 | 1 | approved | 2023-11-01 |
| 4669 | 5760 | vacation | 2024-02-12 | 2024-02-16 | 5 | approved | 2023-12-22 |
| 5062 | 5553 | sick | 2024-01-18 | 2024-01-19 | 2 | approved | 2024-01-19 |
| 6843 | 5362 | vacation | 2024-06-24 | 2024-06-28 | 5 | approved | 2024-06-03 |
| 6886 | 5957 | vacation | 2024-07-03 | 2024-07-03 | 1 | approved | 2024-06-06 |
| 10731 | 5958 | vacation | 2025-06-10 | 2025-06-10 | 1 | cancelled | 2025-04-15 |
| 11557 | 5948 | vacation | 2025-06-30 | 2025-07-03 | 4 | approved | 2025-06-16 |
| 11587 | 5948 | sick | 2025-06-18 | 2025-06-18 | 1 | approved | 2025-06-18 |
| 12424 | 3393 | vacation | 2025-10-13 | 2025-10-17 | 5 | approved | 2025-08-22 |
| 13634 | 6614 | vacation | 2026-01-12 | 2026-01-16 | 5 | approved | 2025-12-10 |
| 13639 | 3947 | sick | 2025-12-10 | 2025-12-11 | 2 | approved | 2025-12-11 |
| 14268 | 2634 | vacation | 2026-02-17 | 2026-02-20 | 4 | approved | 2026-01-26 |
| 16395 | 6337 | sick | 2026-07-20 | 2026-07-22 | 3 | approved | 2026-07-20 |

```sql
select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from (select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from core_leave_requests order by md5(concat('p2-qa-sample:', concat_ws('|', cast(leave_request_id as varchar)))), leave_request_id limit 20) as picked order by leave_request_id
```
