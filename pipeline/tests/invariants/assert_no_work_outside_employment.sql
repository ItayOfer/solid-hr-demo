{{ config(tags=['invariant']) }}
-- R3: no scheduled shift, clock punch or approved leave outside employment.
with employees as (
    select employee_id, hire_date, coalesce(exit_date, '2026-11-30'::date) as last_day
    from {{ ref('core_employees') }}
)

select s.employee_id, s.shift_date as day, 'a scheduled shift outside employment' as problem
from {{ ref('core_scheduled_shifts') }} as s
inner join employees as e on e.employee_id = s.employee_id
where s.shift_date < e.hire_date or s.shift_date > e.last_day

union all

select p.employee_id, p.work_date, 'a clock punch outside employment'
from {{ ref('core_clock_punches') }} as p
inner join employees as e on e.employee_id = p.employee_id
where p.work_date < e.hire_date or p.work_date > e.last_day

union all

select r.employee_id, r.start_date, 'approved leave outside employment'
from {{ ref('core_leave_requests') }} as r
inner join employees as e on e.employee_id = r.employee_id
where r.request_status = 'approved' and (r.start_date < e.hire_date or r.end_date > e.last_day)
