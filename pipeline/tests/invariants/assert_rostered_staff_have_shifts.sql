{{ config(tags=['invariant']) }}
-- R3, R4, issue #41: everyone at North, South or support is rostered, managers included. Anyone
-- in a department at those sites on the 15th of a month (January 2023 to November 2026), not on
-- approved leave that day, has a scheduled shift in that month. People in a head-office
-- department have no shifts and no punches.
with months as (
    select dateadd(month, row_number() over (order by seq4()) - 1, '2023-01-01'::date) as month_start_date
    from table(generator(rowcount => 47))
),

placed as (
    select
        a.employee_id,
        d.site_id,
        a.valid_from_date,
        coalesce(a.valid_to_date, '2026-11-30'::date) as valid_to_date
    from {{ ref('core_assignments') }} as a
    inner join {{ ref('core_departments') }} as d on d.department_id = a.department_id
),

on_the_15th as (
    select p.employee_id, m.month_start_date, dateadd(day, 14, m.month_start_date) as day_15
    from months as m
    inner join placed as p
        on dateadd(day, 14, m.month_start_date) between p.valid_from_date and p.valid_to_date
    where p.site_id in ('north', 'south', 'support')
)

select o.employee_id, o.month_start_date as day, 'at a rostered site with no shift that month' as problem
from on_the_15th as o
where not exists (
    select 1
    from {{ ref('core_leave_requests') }} as r
    where r.employee_id = o.employee_id
        and r.request_status = 'approved'
        and o.day_15 between r.start_date and r.end_date
)
and not exists (
    select 1
    from {{ ref('core_scheduled_shifts') }} as s
    where s.employee_id = o.employee_id
        and s.shift_date >= o.month_start_date
        and s.shift_date < dateadd(month, 1, o.month_start_date)
)

union all

select s.employee_id, s.shift_date, 'a scheduled shift while in a head-office department'
from {{ ref('core_scheduled_shifts') }} as s
inner join placed as p
    on p.employee_id = s.employee_id and s.shift_date between p.valid_from_date and p.valid_to_date
where p.site_id = 'head_office'

union all

select c.employee_id, c.work_date, 'a clock punch while in a head-office department'
from {{ ref('core_clock_punches') }} as c
inner join placed as p
    on p.employee_id = c.employee_id and c.work_date between p.valid_from_date and p.valid_to_date
where p.site_id = 'head_office'
