-- core_leave_requests: stg_leave_requests, one row per staging row, every column cast to its spec type.
select
    cast(leave_request_id as integer) as leave_request_id,
    cast(employee_id as integer) as employee_id,
    cast(leave_type_id as varchar) as leave_type_id,
    cast(start_date as date) as start_date,
    cast(end_date as date) as end_date,
    cast(leave_days as integer) as leave_days,
    cast(request_status as varchar) as request_status,
    cast(requested_date as date) as requested_date
from {{ ref('stg_leave_requests') }}
