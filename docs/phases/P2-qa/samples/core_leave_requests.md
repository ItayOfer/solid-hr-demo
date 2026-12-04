# core_leave_requests

Leave requests, whole days only, with their status. Approved requests of one person never overlap.

Shown: 20 of 17,764 rows, picked by a seeded hash of the primary key (leave_request_id). Columns in spec order. Contact details are the generator's fictional ones.

| leave_request_id | employee_id | leave_type_id | start_date | end_date | leave_days | request_status | requested_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 477 | 4039 | sick | 2023-01-06 | 2023-01-10 | 3 | approved | 2023-01-06 |
| 570 | 4146 | sick | 2023-01-13 | 2023-01-13 | 1 | approved | 2023-01-13 |
| 2225 | 4899 | sick | 2023-05-24 | 2023-05-26 | 3 | approved | 2023-05-25 |
| 3782 | 3527 | vacation | 2023-10-24 | 2023-10-24 | 1 | approved | 2023-10-03 |
| 3959 | 2847 | vacation | 2023-11-14 | 2023-11-14 | 1 | approved | 2023-10-18 |
| 4906 | 4393 | vacation | 2024-01-29 | 2024-01-29 | 1 | approved | 2024-01-12 |
| 7204 | 3126 | vacation | 2024-08-05 | 2024-08-09 | 5 | approved | 2024-07-01 |
| 7632 | 4736 | vacation | 2024-09-05 | 2024-09-06 | 2 | rejected | 2024-08-07 |
| 8886 | 4749 | vacation | 2025-01-13 | 2025-01-13 | 1 | approved | 2024-11-29 |
| 9143 | 4093 | vacation | 2025-01-06 | 2025-01-10 | 5 | approved | 2024-12-23 |
| 9677 | 6137 | vacation | 2025-02-13 | 2025-02-13 | 1 | approved | 2025-01-29 |
| 11018 | 3236 | unpaid | 2025-05-05 | 2025-05-05 | 1 | approved | 2025-05-01 |
| 11477 | 6408 | unpaid | 2025-06-10 | 2025-06-10 | 1 | approved | 2025-06-07 |
| 12238 | 5765 | vacation | 2025-10-09 | 2025-10-10 | 2 | approved | 2025-08-05 |
| 12969 | 6125 | vacation | 2025-10-20 | 2025-10-21 | 2 | approved | 2025-09-29 |
| 13365 | 6327 | sick | 2025-11-10 | 2025-11-10 | 1 | approved | 2025-11-11 |
| 13441 | 6271 | sick | 2025-11-18 | 2025-11-21 | 4 | approved | 2025-11-18 |
| 14066 | 5461 | sick | 2026-01-05 | 2026-01-09 | 5 | approved | 2026-01-06 |
| 14838 | 3191 | vacation | 2026-05-11 | 2026-05-22 | 10 | approved | 2026-03-03 |
| 15931 | 5752 | vacation | 2026-07-20 | 2026-07-24 | 5 | approved | 2026-06-01 |

```sql
select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from (select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from core_leave_requests order by md5(concat('p2-qa-sample:core_leave_requests:', concat_ws('|', cast(leave_request_id as varchar)))), leave_request_id limit 20) as picked order by leave_request_id
```
