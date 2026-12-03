-- leave_requests.csv as loaded into raw_leave_requests: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(leave_request_id, '') as integer) as leave_request_id,
    cast(nullif(employee_id, '') as integer) as employee_id,
    cast(nullif(leave_type_id, '') as varchar) as leave_type_id,
    to_date(nullif(start_date, ''), 'YYYY-MM-DD') as start_date,
    to_date(nullif(end_date, ''), 'YYYY-MM-DD') as end_date,
    cast(nullif(leave_days, '') as integer) as leave_days,
    cast(nullif(request_status, '') as varchar) as request_status,
    to_date(nullif(requested_date, ''), 'YYYY-MM-DD') as requested_date
from {{ source('raw', 'raw_leave_requests') }}
