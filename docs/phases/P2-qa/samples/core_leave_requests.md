# core_leave_requests

Leave requests, whole days only, with their status. Approved requests of one person never overlap.

Shown: 20 of 17,781 rows, picked by a seeded hash of the primary key (leave_request_id). Columns in spec order. Contact details are the generator's fictional ones.

| leave_request_id | employee_id | leave_type_id | start_date | end_date | leave_days | request_status | requested_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 792 | 4241 | sick | 2023-02-02 | 2023-02-03 | 2 | approved | 2023-02-02 |
| 803 | 5084 | vacation | 2023-03-14 | 2023-03-14 | 1 | approved | 2023-02-03 |
| 924 | 4401 | unpaid | 2023-02-27 | 2023-02-27 | 1 | approved | 2023-02-14 |
| 2176 | 5084 | unpaid | 2023-06-09 | 2023-06-09 | 1 | approved | 2023-05-25 |
| 2953 | 5492 | vacation | 2023-09-25 | 2023-09-25 | 1 | approved | 2023-07-29 |
| 3276 | 5464 | vacation | 2023-09-18 | 2023-09-22 | 5 | approved | 2023-08-24 |
| 3779 | 5183 | vacation | 2023-11-06 | 2023-11-06 | 1 | approved | 2023-10-05 |
| 4068 | 1045 | vacation | 2023-11-27 | 2023-12-01 | 5 | approved | 2023-11-02 |
| 4669 | 3580 | vacation | 2024-01-16 | 2024-01-17 | 2 | approved | 2023-12-22 |
| 5062 | 5527 | vacation | 2024-02-22 | 2024-02-22 | 1 | approved | 2024-01-19 |
| 6843 | 5933 | vacation | 2024-07-22 | 2024-07-22 | 1 | approved | 2024-06-03 |
| 6886 | 5108 | vacation | 2024-07-01 | 2024-07-05 | 4 | approved | 2024-06-06 |
| 10731 | 5046 | vacation | 2025-05-12 | 2025-05-16 | 5 | approved | 2025-04-09 |
| 11557 | 6211 | vacation | 2025-07-14 | 2025-07-18 | 5 | approved | 2025-06-10 |
| 11587 | 2378 | vacation | 2025-08-05 | 2025-08-05 | 1 | approved | 2025-06-12 |
| 12424 | 5902 | vacation | 2025-10-22 | 2025-10-22 | 1 | approved | 2025-08-18 |
| 13634 | 6343 | vacation | 2026-01-26 | 2026-01-27 | 2 | approved | 2025-12-06 |
| 13639 | 3577 | vacation | 2026-01-02 | 2026-01-06 | 3 | cancelled | 2025-12-07 |
| 14268 | 6305 | vacation | 2026-02-17 | 2026-02-20 | 4 | approved | 2026-01-22 |
| 16395 | 6170 | vacation | 2026-09-14 | 2026-09-18 | 5 | approved | 2026-07-13 |

```sql
select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from (select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from core_leave_requests order by md5(concat('p2-qa-sample:', concat_ws('|', cast(leave_request_id as varchar)))), leave_request_id limit 20) as picked order by leave_request_id
```
