# core_leave_requests

Leave requests, whole days only, with their status. Approved requests of one person never overlap.

Shown: 20 of 17,664 rows, picked by a seeded hash of the primary key (leave_request_id). Columns in spec order. Contact details are the generator's fictional ones.

| leave_request_id | employee_id | leave_type_id | start_date | end_date | leave_days | request_status | requested_date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 477 | 4415 | vacation | 2023-03-06 | 2023-03-06 | 1 | approved | 2023-01-04 |
| 570 | 4127 | vacation | 2023-02-09 | 2023-02-14 | 4 | rejected | 2023-01-11 |
| 2225 | 4629 | vacation | 2023-05-30 | 2023-06-02 | 4 | approved | 2023-05-18 |
| 3782 | 5045 | vacation | 2023-11-06 | 2023-11-09 | 4 | approved | 2023-09-30 |
| 3959 | 4311 | vacation | 2023-11-27 | 2023-11-27 | 1 | approved | 2023-10-19 |
| 4906 | 4153 | vacation | 2024-02-02 | 2024-02-06 | 3 | rejected | 2024-01-09 |
| 7204 | 5884 | vacation | 2024-07-26 | 2024-07-29 | 2 | approved | 2024-07-03 |
| 7632 | 3561 | vacation | 2024-09-18 | 2024-09-20 | 3 | rejected | 2024-08-08 |
| 8886 | 5838 | sick | 2024-11-27 | 2024-11-29 | 2 | approved | 2024-11-28 |
| 9143 | 3981 | vacation | 2025-02-18 | 2025-02-18 | 1 | approved | 2024-12-23 |
| 9677 | 4393 | sick | 2025-01-30 | 2025-01-31 | 2 | approved | 2025-01-30 |
| 11018 | 5342 | sick | 2025-05-07 | 2025-05-07 | 1 | approved | 2025-05-07 |
| 11477 | 6420 | vacation | 2025-06-26 | 2025-06-26 | 1 | approved | 2025-06-10 |
| 12238 | 4793 | sick | 2025-08-06 | 2025-08-06 | 1 | approved | 2025-08-08 |
| 12969 | 6273 | sick | 2025-10-03 | 2025-10-03 | 1 | approved | 2025-10-04 |
| 13365 | 5130 | unpaid | 2025-11-25 | 2025-11-25 | 1 | approved | 2025-11-16 |
| 13441 | 4275 | vacation | 2025-12-08 | 2025-12-12 | 5 | approved | 2025-11-25 |
| 14066 | 3304 | sick | 2026-01-12 | 2026-01-15 | 4 | approved | 2026-01-12 |
| 14838 | 6656 | vacation | 2026-05-11 | 2026-05-15 | 5 | approved | 2026-03-11 |
| 15931 | 6713 | vacation | 2026-08-03 | 2026-08-07 | 5 | approved | 2026-06-06 |

```sql
select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from (select leave_request_id, employee_id, leave_type_id, start_date, end_date, leave_days, request_status, requested_date from core_leave_requests order by md5(concat('p2-qa-sample:core_leave_requests:', concat_ws('|', cast(leave_request_id as varchar)))), leave_request_id limit 20) as picked order by leave_request_id
```
