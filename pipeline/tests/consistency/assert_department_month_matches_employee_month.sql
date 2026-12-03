{{ config(enabled=false, tags=['consistency']) }}
-- A3.2: every people, hours and pay figure of a department-month is the sum over the
-- employee-months placed in that department (month-end rule), so both marts give one answer.
-- Counts must match exactly, hours and dollars within 0.01. A department-month with no
-- employee-month (a budget only) has zeros. T5 deletes the `enabled` setting (docs/phases/P2.md).
with from_people as (
    select
        department_id,
        month_start_date,
        sum(iff(is_active_at_month_start, 1, 0)) as headcount_at_month_start,
        sum(iff(is_active_at_month_end, 1, 0)) as headcount_at_month_end,
        sum(iff(is_hired_this_month, 1, 0)) as hire_count,
        sum(iff(is_exited_this_month, 1, 0)) as exit_count,
        sum(iff(is_voluntary_exit, 1, 0)) as voluntary_exit_count,
        sum(overtime_hours) as overtime_hours,
        sum(pay_cost_usd) as pay_cost_usd
    from {{ ref('mart_fct_employee_month') }}
    group by department_id, month_start_date
)

select
    coalesce(d.department_id, p.department_id) as department_id,
    coalesce(d.month_start_date, p.month_start_date) as month_start_date,
    iff(
        d.department_id is null,
        'employee-months with no department-month',
        'the department-month differs from the employee-month sums'
    ) as problem
from {{ ref('mart_fct_department_month') }} as d
full outer join from_people as p
    on p.department_id = d.department_id and p.month_start_date = d.month_start_date
where d.department_id is null
    or (
        p.department_id is not null
        and (
            d.headcount_at_month_start <> p.headcount_at_month_start
            or d.headcount_at_month_end <> p.headcount_at_month_end
            or d.hire_count <> p.hire_count
            or d.exit_count <> p.exit_count
            or d.voluntary_exit_count <> p.voluntary_exit_count
            or abs(d.overtime_hours - p.overtime_hours) > 0.01
            or abs(d.pay_cost_usd - p.pay_cost_usd) > 0.01
        )
    )
    or (
        p.department_id is null
        and (
            d.headcount_at_month_start <> 0
            or d.headcount_at_month_end <> 0
            or d.hire_count <> 0
            or d.exit_count <> 0
            or d.voluntary_exit_count <> 0
            or d.overtime_hours <> 0
            or d.pay_cost_usd <> 0
        )
    )
