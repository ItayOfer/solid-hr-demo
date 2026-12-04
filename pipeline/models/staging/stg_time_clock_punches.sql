-- time_clock_punches.csv as loaded into raw_time_clock_punches: every declared column cast from
-- text to its spec type, an empty value as null, then the three anomaly flags, each by its rule
-- in spec/schema.yml. One row per raw row; anomalies are flagged, never deleted.
with typed as (
    select
        cast(nullif(punch_id, '') as integer) as punch_id,
        cast(nullif(employee_id, '') as integer) as employee_id,
        cast(nullif(site_id, '') as varchar) as site_id,
        cast(nullif(device_id, '') as varchar) as device_id,
        cast(nullif(punch_type, '') as varchar) as punch_type,
        to_timestamp_ntz(nullif(punch_local_at, ''), 'YYYY-MM-DD HH24:MI:SS') as punch_local_at
    from {{ source('raw', 'raw_time_clock_punches') }}
),

-- is_double_punch: the same employee_id and punch_type as that employee's previous punch, no
-- more than 2 minutes after it.
with_previous as (
    select
        typed.*,
        lag(punch_type) over (
            partition by employee_id order by punch_local_at, punch_id
        ) as previous_punch_type,
        lag(punch_local_at) over (
            partition by employee_id order by punch_local_at, punch_id
        ) as previous_punch_local_at
    from typed
),

doubles as (
    select
        with_previous.*,
        coalesce(
            punch_type = previous_punch_type
            and datediff(second, previous_punch_local_at, punch_local_at) <= 120,
            false
        ) as is_double_punch
    from with_previous
),

-- is_missing_clock_out: an in punch that is not a double punch, with no out punch by the same
-- employee after it and before the earlier of their next in punch that is not a double punch,
-- or 16 hours later.
next_punches as (
    select
        doubles.*,
        lead(iff(punch_type = 'out', punch_local_at, null)) ignore nulls over (
            partition by employee_id order by punch_local_at, punch_id
        ) as next_out_at,
        lead(iff(punch_type = 'in' and not is_double_punch, punch_local_at, null)) ignore nulls over (
            partition by employee_id order by punch_local_at, punch_id
        ) as next_in_at
    from doubles
),

-- is_late_arrival: the employee's first in punch of the local day is more than 5 minutes after
-- shift_start_time of their shift on that date.
first_in as (
    select
        punch_id,
        row_number() over (
            partition by employee_id, to_date(punch_local_at) order by punch_local_at, punch_id
        ) as in_number
    from typed
    where punch_type = 'in'
)

select
    p.punch_id,
    p.employee_id,
    p.site_id,
    p.device_id,
    p.punch_type,
    p.punch_local_at,
    p.is_double_punch,
    coalesce(
        p.punch_type = 'in'
        and not p.is_double_punch
        and (
            p.next_out_at is null
            or p.next_out_at >= least(
                coalesce(p.next_in_at, dateadd(hour, 16, p.punch_local_at)),
                dateadd(hour, 16, p.punch_local_at)
            )
        ),
        false
    ) as is_missing_clock_out,
    coalesce(
        f.in_number = 1
        and datediff(
            second, timestamp_ntz_from_parts(s.shift_date, s.shift_start_time), p.punch_local_at
        ) > 300,
        false
    ) as is_late_arrival
from next_punches as p
left join first_in as f on f.punch_id = p.punch_id
left join {{ ref('stg_operations_shifts') }} as s
    on s.employee_id = p.employee_id
    and s.shift_date = to_date(p.punch_local_at)
