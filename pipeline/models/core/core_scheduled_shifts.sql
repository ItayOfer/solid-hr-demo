-- core_scheduled_shifts: stg_operations_shifts, one row per staging row. scheduled_hours is the
-- paid time: end minus start (same day) minus the unpaid break.
select
    cast(shift_id as integer) as shift_id,
    cast(employee_id as integer) as employee_id,
    cast(site_id as varchar) as site_id,
    cast(shift_date as date) as shift_date,
    cast(shift_start_time as time) as shift_start_time,
    cast(shift_end_time as time) as shift_end_time,
    cast(break_minutes as integer) as break_minutes,
    cast(
        (datediff(minute, shift_start_time, shift_end_time) - break_minutes) / 60
        as number(5, 2)
    ) as scheduled_hours,
    cast(planning_method as varchar) as planning_method
from {{ ref('stg_operations_shifts') }}
