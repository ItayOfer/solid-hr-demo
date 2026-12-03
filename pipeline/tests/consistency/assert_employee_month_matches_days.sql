{{ config(enabled=false, tags=['consistency']) }}
-- A3.2: an employee-month's shift days and hours are the sums over mart_fct_employee_day in that
-- month (a null counts as 0), and its sick, vacation and unpaid days are the counts in
-- mart_fct_leave_day; no day row falls in a month without an employee-month. Hours within 0.01.
-- T5 deletes the `enabled` setting (docs/phases/P2.md).
with days as (
    select
        employee_id,
        date_trunc('month', work_date) as month_start_date,
        sum(iff(is_scheduled, 1, 0)) as scheduled_shift_days,
        sum(scheduled_hours) as scheduled_hours,
        sum(coalesce(worked_hours, 0)) as worked_hours,
        sum(coalesce(overtime_hours, 0)) as overtime_hours
    from {{ ref('mart_fct_employee_day') }}
    group by employee_id, date_trunc('month', work_date)
),

leave as (
    select
        employee_id,
        date_trunc('month', leave_date) as month_start_date,
        sum(iff(leave_type_id = 'sick', 1, 0)) as sick_leave_days,
        sum(iff(leave_type_id = 'vacation', 1, 0)) as vacation_leave_days,
        sum(iff(leave_type_id = 'unpaid', 1, 0)) as unpaid_leave_days
    from {{ ref('mart_fct_leave_day') }}
    group by employee_id, date_trunc('month', leave_date)
)

select m.employee_id, m.month_start_date, 'hours or leave differ from the day marts' as problem
from {{ ref('mart_fct_employee_month') }} as m
left join days as d on d.employee_id = m.employee_id and d.month_start_date = m.month_start_date
left join leave as l on l.employee_id = m.employee_id and l.month_start_date = m.month_start_date
where m.scheduled_shift_days <> coalesce(d.scheduled_shift_days, 0)
    or abs(m.scheduled_hours - coalesce(d.scheduled_hours, 0)) > 0.01
    or abs(m.worked_hours - coalesce(d.worked_hours, 0)) > 0.01
    or abs(m.overtime_hours - coalesce(d.overtime_hours, 0)) > 0.01
    or m.sick_leave_days <> coalesce(l.sick_leave_days, 0)
    or m.vacation_leave_days <> coalesce(l.vacation_leave_days, 0)
    or m.unpaid_leave_days <> coalesce(l.unpaid_leave_days, 0)

union all

select d.employee_id, d.month_start_date, 'working days in a month with no employee-month'
from days as d
left join {{ ref('mart_fct_employee_month') }} as m
    on m.employee_id = d.employee_id and m.month_start_date = d.month_start_date
where m.employee_id is null

union all

select l.employee_id, l.month_start_date, 'leave days in a month with no employee-month'
from leave as l
left join {{ ref('mart_fct_employee_month') }} as m
    on m.employee_id = l.employee_id and m.month_start_date = l.month_start_date
where m.employee_id is null
