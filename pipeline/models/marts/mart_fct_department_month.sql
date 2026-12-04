-- mart_fct_department_month: one row per department and month, January 2023 to November 2026,
-- with a budget in core_department_budgets or anyone placed there in mart_fct_employee_month.
-- Every people, hours and pay figure is a sum over mart_fct_employee_month by its department_id
-- (the month-end rule), so the two marts always agree; a budget-only month has zeros.
with people as (
    select
        department_id,
        month_start_date,
        sum(pay_cost_usd) as pay_cost_usd,
        count_if(is_active_at_month_start) as headcount_at_month_start,
        count_if(is_active_at_month_end) as headcount_at_month_end,
        count_if(is_hired_this_month) as hire_count,
        count_if(is_exited_this_month) as exit_count,
        count_if(is_voluntary_exit) as voluntary_exit_count,
        sum(overtime_hours) as overtime_hours
    from {{ ref('mart_fct_employee_month') }}
    group by department_id, month_start_date
),

budgets as (
    select department_id, month_start_date, budget_usd, budgeted_headcount
    from {{ ref('core_department_budgets') }}
    where month_start_date between '2023-01-01'::date and '2026-11-01'::date
),

department_months as (
    select department_id, month_start_date from people
    union
    select department_id, month_start_date from budgets
)

select
    cast(k.department_id as varchar) as department_id,
    cast(k.month_start_date as date) as month_start_date,
    cast(d.site_id as varchar) as site_id,
    cast(b.budget_usd as number(12, 2)) as budget_usd,
    cast(b.budgeted_headcount as integer) as budgeted_headcount,
    cast(coalesce(p.pay_cost_usd, 0) as number(12, 2)) as pay_cost_usd,
    cast(b.budget_usd - coalesce(p.pay_cost_usd, 0) as number(12, 2)) as budget_variance_usd,
    cast(coalesce(p.headcount_at_month_start, 0) as integer) as headcount_at_month_start,
    cast(coalesce(p.headcount_at_month_end, 0) as integer) as headcount_at_month_end,
    cast(coalesce(p.hire_count, 0) as integer) as hire_count,
    cast(coalesce(p.exit_count, 0) as integer) as exit_count,
    cast(coalesce(p.voluntary_exit_count, 0) as integer) as voluntary_exit_count,
    cast(coalesce(p.overtime_hours, 0) as number(9, 2)) as overtime_hours
from department_months as k
inner join {{ ref('core_departments') }} as d on d.department_id = k.department_id
left join people as p
    on p.department_id = k.department_id and p.month_start_date = k.month_start_date
left join budgets as b
    on b.department_id = k.department_id and b.month_start_date = k.month_start_date
