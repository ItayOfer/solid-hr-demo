-- operations_shifts.csv as loaded into raw_operations_shifts: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(shift_id, '') as integer) as shift_id,
    cast(nullif(employee_id, '') as integer) as employee_id,
    cast(nullif(site_id, '') as varchar) as site_id,
    to_date(nullif(shift_date, ''), 'YYYY-MM-DD') as shift_date,
    to_time(nullif(shift_start_time, ''), 'HH24:MI:SS') as shift_start_time,
    to_time(nullif(shift_end_time, ''), 'HH24:MI:SS') as shift_end_time,
    cast(nullif(break_minutes, '') as integer) as break_minutes,
    cast(nullif(planning_method, '') as varchar) as planning_method
from {{ source('raw', 'raw_operations_shifts') }}
