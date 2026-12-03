{{ config(tags=['invariant']) }}
-- R1, R5: one hire event on the hire date; for a leaver, one exit event on the exit date; no exit
-- event for someone still employed; no event outside employment; at most one event per person
-- per day.
with employees as (
    select employee_id, hire_date, exit_date, coalesce(exit_date, '2026-11-30'::date) as last_day
    from {{ ref('core_employees') }}
),

events as (
    select lifecycle_event_id, employee_id, event_date, event_type
    from {{ ref('core_lifecycle_events') }}
),

per_person as (
    select
        e.employee_id,
        e.exit_date,
        count_if(v.event_type = 'hire') as hires,
        count_if(v.event_type = 'hire' and v.event_date = e.hire_date) as hires_on_hire_date,
        count_if(v.event_type = 'exit') as exits,
        count_if(v.event_type = 'exit' and v.event_date = e.exit_date) as exits_on_exit_date
    from employees as e
    left join events as v on v.employee_id = e.employee_id
    group by e.employee_id, e.exit_date
)

select employee_id, 'hire events: ' || hires || ', on the hire date: ' || hires_on_hire_date as problem
from per_person
where hires <> 1 or hires_on_hire_date <> 1

union all

select employee_id, 'exit events of a leaver: ' || exits || ', on the exit date: ' || exits_on_exit_date
from per_person
where exit_date is not null and (exits <> 1 or exits_on_exit_date <> 1)

union all

select employee_id, 'an exit event for someone still employed'
from per_person
where exit_date is null and exits > 0

union all

select v.employee_id, 'event ' || v.lifecycle_event_id || ' on ' || v.event_date || ' is outside employment'
from events as v
inner join employees as e on e.employee_id = v.employee_id
where v.event_date < e.hire_date or v.event_date > e.last_day

union all

select employee_id, 'two or more events on ' || event_date
from events
group by employee_id, event_date
having count(*) > 1
