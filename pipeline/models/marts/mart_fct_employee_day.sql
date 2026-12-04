-- mart_fct_employee_day: one row per person and date, 1 January 2023 to 30 November 2026, with a
-- scheduled shift, a clock punch or a working day of approved leave (mart_fct_leave_day).
-- Placement is the assignment on that date.
--
-- Hours, by the column comments in spec/schema.yml:
--   * A pair is a clock-in that is not a double punch and its clock-out: the first out punch
--     after it, which exists exactly when core_clock_punches did not flag the clock-in as
--     missing its clock-out. A pair counts towards the clock-in's date.
--   * worked_hours: the pairs' time minus the scheduled break (no break on an unscheduled day),
--     rounded to 2 decimals; 0 with no clock-in; null when a clock-out is missing.
--   * overtime_hours: worked minus scheduled hours, never below 0; null when worked is null.
--   * late_minutes: whole minutes from the scheduled start to the first clock-in, 0 when on
--     time or early; null when not scheduled or no clock-in.
with shifts as (
    select
        employee_id,
        shift_date as work_date,
        planning_method,
        shift_start_time,
        shift_end_time,
        break_minutes,
        scheduled_hours
    from {{ ref('core_scheduled_shifts') }}
    where shift_date between '2023-01-01'::date and '2026-11-30'::date
),

punches as (
    select
        employee_id,
        work_date,
        punch_type,
        punch_local_at,
        is_double_punch,
        is_missing_clock_out,
        is_late_arrival,
        lead(iff(punch_type = 'out', punch_local_at, null)) ignore nulls over (
            partition by employee_id order by punch_local_at, punch_id
        ) as next_out_at
    from {{ ref('core_clock_punches') }}
),

punch_days as (
    select
        employee_id,
        work_date,
        count(*) as punch_count,
        min(iff(punch_type = 'in', punch_local_at, null)) as first_clock_in_at,
        max(iff(punch_type = 'out' and not is_double_punch, punch_local_at, null))
            as last_clock_out_at,
        sum(
            iff(
                punch_type = 'in' and not is_double_punch and not is_missing_clock_out,
                datediff(second, punch_local_at, next_out_at),
                0
            )
        ) as paired_seconds,
        boolor_agg(is_missing_clock_out) as is_missing_clock_out,
        boolor_agg(is_double_punch) as is_double_punch,
        boolor_agg(is_late_arrival) as is_late_arrival
    from punches
    where work_date between '2023-01-01'::date and '2026-11-30'::date
    group by employee_id, work_date
),

leave_days as (
    select employee_id, leave_date as work_date, leave_type_id
    from {{ ref('mart_fct_leave_day') }}
),

person_days as (
    select employee_id, work_date from shifts
    union
    select employee_id, work_date from punch_days
    union
    select employee_id, work_date from leave_days
),

days as (
    select
        k.employee_id,
        k.work_date,
        dep.site_id,
        a.department_id,
        a.job_id,
        a.manager_employee_id,
        j.pay_basis,
        s.employee_id is not null as is_scheduled,
        s.planning_method,
        s.shift_start_time,
        s.shift_end_time,
        coalesce(s.scheduled_hours, 0) as scheduled_hours,
        p.first_clock_in_at,
        p.last_clock_out_at,
        coalesce(p.punch_count, 0) as punch_count,
        case
            when coalesce(p.is_missing_clock_out, false) then null
            when p.first_clock_in_at is null then 0
            else round((p.paired_seconds - coalesce(s.break_minutes, 0) * 60) / 3600, 2)
        end as worked_hours,
        coalesce(p.is_late_arrival, false) as is_late_arrival,
        coalesce(p.is_missing_clock_out, false) as is_missing_clock_out,
        coalesce(p.is_double_punch, false) as is_double_punch,
        l.employee_id is not null as is_on_leave,
        l.leave_type_id
    from person_days as k
    inner join {{ ref('core_assignments') }} as a
        on a.employee_id = k.employee_id
        and k.work_date between a.valid_from_date and coalesce(a.valid_to_date, '9999-12-31'::date)
    inner join {{ ref('core_jobs') }} as j on j.job_id = a.job_id
    inner join {{ ref('core_departments') }} as dep on dep.department_id = a.department_id
    left join shifts as s on s.employee_id = k.employee_id and s.work_date = k.work_date
    left join punch_days as p on p.employee_id = k.employee_id and p.work_date = k.work_date
    left join leave_days as l on l.employee_id = k.employee_id and l.work_date = k.work_date
)

select
    cast(employee_id as integer) as employee_id,
    cast(work_date as date) as work_date,
    cast(site_id as varchar) as site_id,
    cast(department_id as varchar) as department_id,
    cast(job_id as varchar) as job_id,
    cast(manager_employee_id as integer) as manager_employee_id,
    cast(pay_basis as varchar) as pay_basis,
    cast(is_scheduled as boolean) as is_scheduled,
    cast(planning_method as varchar) as shift_planning_method,
    cast(shift_start_time as time) as scheduled_start_time,
    cast(shift_end_time as time) as scheduled_end_time,
    cast(scheduled_hours as number(5, 2)) as scheduled_hours,
    cast(first_clock_in_at as time) as first_clock_in_time,
    cast(iff(is_missing_clock_out or first_clock_in_at is null, null, last_clock_out_at) as time)
        as last_clock_out_time,
    cast(punch_count as integer) as punch_count,
    cast(worked_hours as number(5, 2)) as worked_hours,
    cast(greatest(worked_hours - scheduled_hours, 0) as number(5, 2)) as overtime_hours,
    cast(
        iff(
            is_scheduled and first_clock_in_at is not null,
            greatest(
                floor(
                    datediff(
                        second,
                        timestamp_ntz_from_parts(work_date, shift_start_time),
                        first_clock_in_at
                    ) / 60
                ),
                0
            ),
            null
        ) as integer
    ) as late_minutes,
    cast(is_late_arrival as boolean) as is_late_arrival,
    cast(is_missing_clock_out as boolean) as is_missing_clock_out,
    cast(is_double_punch as boolean) as is_double_punch,
    cast(is_on_leave as boolean) as is_on_leave,
    cast(leave_type_id as varchar) as leave_type_id
from days
