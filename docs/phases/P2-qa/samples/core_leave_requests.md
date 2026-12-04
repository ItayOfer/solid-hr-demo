# core_leave_requests

Leave requests, whole days only, with their status. Approved requests of one person never overlap.

Shown: 20 of 17,815 rows, picked by a seeded hash of the primary key (leave_request_id). Columns in spec order. Contact details are the generator's fictional ones.

| leave_request_id | employee_id | leave_type_id | start_date | end_date | leave_days | request_status | requested_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 792 | 4339 | vacation | 2023-03-27 | 2023-03-31 | 5 | approved | 2023-01-31 |
| 803 | 1001 | vacation | 2023-04-03 | 2023-04-07 | 5 | approved | 2023-02-01 |
| 924 | 5352 | vacation | 2023-04-11 | 2023-04-11 | 1 | approved | 2023-02-10 |
| 2176 | 3805 | vacation | 2023-06-26 | 2023-06-30 | 5 | approved | 2023-05-22 |
| 2953 | 5555 | unpaid | 2023-07-25 | 2023-07-25 | 1 | approved | 2023-07-25 |
| 3276 | 4019 | vacation | 2023-10-16 | 2023-10-20 | 5 | approved | 2023-08-24 |
| 3779 | 4033 | vacation | 2023-10-30 | 2023-10-31 | 2 | approved | 2023-10-04 |
| 4068 | 4855 | vacation | 2023-12-18 | 2023-12-22 | 5 | approved | 2023-11-05 |
| 4669 | 5572 | vacation | 2024-03-04 | 2024-03-04 | 1 | approved | 2023-12-26 |
| 5062 | 3353 | unpaid | 2024-02-06 | 2024-02-07 | 2 | approved | 2024-01-23 |
| 6843 | 3491 | vacation | 2024-07-08 | 2024-07-08 | 1 | approved | 2024-06-07 |
| 6886 | 5747 | vacation | 2024-07-17 | 2024-07-17 | 1 | approved | 2024-06-10 |
| 10731 | 6238 | vacation | 2025-06-02 | 2025-06-03 | 2 | approved | 2025-04-09 |
| 11557 | 4008 | unpaid | 2025-06-30 | 2025-07-01 | 2 | approved | 2025-06-13 |
| 11587 | 3849 | vacation | 2025-07-09 | 2025-07-10 | 2 | approved | 2025-06-15 |
| 12424 | 6273 | vacation | 2025-09-29 | 2025-10-01 | 3 | cancelled | 2025-08-18 |
| 13634 | 6341 | vacation | 2026-01-20 | 2026-01-20 | 1 | approved | 2025-12-03 |
| 13639 | 6171 | vacation | 2026-02-02 | 2026-02-06 | 5 | approved | 2025-12-04 |
| 14268 | 6058 | vacation | 2026-03-02 | 2026-03-06 | 5 | approved | 2026-01-18 |
| 16395 | 5893 | vacation | 2026-07-27 | 2026-07-31 | 5 | approved | 2026-07-08 |

```sql
select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from (select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from core_leave_requests order by md5(concat('p2-qa-sample:', concat_ws('|', cast(leave_request_id as varchar)))), leave_request_id limit 20) as picked order by leave_request_id
```
