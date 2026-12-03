{{ config(enabled=false, tags=['consistency']) }}
-- A3.2: the marts hold every person, event, employee-month and leave day the core holds, and
-- nothing more. An employee-month exists for each month from January 2023 to November 2026 in
-- which the person was employed for at least one day. A leave day exists for each working day
-- (not a weekend or a public holiday) of an approved request. T5 deletes the `enabled`
-- setting (docs/phases/P2.md).
with employments as (
    select employee_id, hire_date, coalesce(exit_date, '2026-11-30'::date) as last_day
    from {{ ref('core_employees') }}
),

employee_months as (
    select e.employee_id, m.month_start_date
    from employments as e
    inner join {{ ref('mart_dim_month') }} as m
        on m.month_start_date between '2023-01-01'::date and '2026-11-01'::date
        and m.month_start_date <= e.last_day
        and m.month_end_date >= e.hire_date
),

leave_days as (
    select r.leave_request_id, d.calendar_date as leave_date
    from {{ ref('core_leave_requests') }} as r
    inner join {{ ref('mart_dim_date') }} as d
        on d.calendar_date between r.start_date and r.end_date
    where r.request_status = 'approved'
        and d.calendar_date >= '2023-01-01'::date
        and dayofweekiso(d.calendar_date) < 6
        and not exists (
            select 1
            from {{ ref('core_public_holidays') }} as h
            where h.holiday_date = d.calendar_date
        )
)

select 'missing from mart_dim_employee' as problem, to_varchar(e.employee_id) as id
from {{ ref('core_employees') }} as e
left join {{ ref('mart_dim_employee') }} as d on d.employee_id = e.employee_id
where d.employee_id is null

union all

select 'in mart_dim_employee but not in core_employees', to_varchar(d.employee_id)
from {{ ref('mart_dim_employee') }} as d
left join {{ ref('core_employees') }} as e on e.employee_id = d.employee_id
where e.employee_id is null

union all

select 'missing from mart_fct_lifecycle_event', to_varchar(c.lifecycle_event_id)
from {{ ref('core_lifecycle_events') }} as c
left join {{ ref('mart_fct_lifecycle_event') }} as m on m.lifecycle_event_id = c.lifecycle_event_id
where m.lifecycle_event_id is null

union all

select 'in mart_fct_lifecycle_event but not in the core', to_varchar(m.lifecycle_event_id)
from {{ ref('mart_fct_lifecycle_event') }} as m
left join {{ ref('core_lifecycle_events') }} as c on c.lifecycle_event_id = m.lifecycle_event_id
where c.lifecycle_event_id is null

union all

select 'an employee-month is missing', x.employee_id || ' ' || x.month_start_date
from employee_months as x
left join {{ ref('mart_fct_employee_month') }} as m
    on m.employee_id = x.employee_id and m.month_start_date = x.month_start_date
where m.employee_id is null

union all

select 'an employee-month outside employment', m.employee_id || ' ' || m.month_start_date
from {{ ref('mart_fct_employee_month') }} as m
left join employee_months as x
    on x.employee_id = m.employee_id and x.month_start_date = m.month_start_date
where x.employee_id is null

union all

select 'a leave day is missing', x.leave_request_id || ' ' || x.leave_date
from leave_days as x
left join {{ ref('mart_fct_leave_day') }} as l
    on l.leave_request_id = x.leave_request_id and l.leave_date = x.leave_date
where l.leave_request_id is null

union all

select 'a leave day matches no working day of an approved request', l.leave_request_id || ' ' || l.leave_date
from {{ ref('mart_fct_leave_day') }} as l
left join leave_days as x
    on x.leave_request_id = l.leave_request_id and x.leave_date = l.leave_date
where x.leave_request_id is null
