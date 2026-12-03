-- core_clock_punches: stg_time_clock_punches, one row per staging row, with the flags from
-- staging. work_date is the punch's local date; shift_id is the person's scheduled shift on that
-- date in stg_operations_shifts (at most one per person per day), null when they had none.
select
    cast(p.punch_id as integer) as punch_id,
    cast(p.employee_id as integer) as employee_id,
    cast(p.site_id as varchar) as site_id,
    cast(s.shift_id as integer) as shift_id,
    cast(p.device_id as varchar) as device_id,
    cast(p.punch_type as varchar) as punch_type,
    cast(p.punch_local_at as timestamp_ntz) as punch_local_at,
    cast(to_date(p.punch_local_at) as date) as work_date,
    cast(p.is_double_punch as boolean) as is_double_punch,
    cast(p.is_missing_clock_out as boolean) as is_missing_clock_out,
    cast(p.is_late_arrival as boolean) as is_late_arrival
from {{ ref('stg_time_clock_punches') }} as p
left join {{ ref('stg_operations_shifts') }} as s
    on s.employee_id = p.employee_id
    and s.shift_date = to_date(p.punch_local_at)
