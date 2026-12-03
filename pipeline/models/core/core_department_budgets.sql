-- core_department_budgets: stg_finance_department_budgets, one row per staging row, every column cast to its spec type.
select
    cast(department_id as varchar) as department_id,
    cast(month_start_date as date) as month_start_date,
    cast(budget_usd as number(12,2)) as budget_usd,
    cast(budgeted_headcount as integer) as budgeted_headcount
from {{ ref('stg_finance_department_budgets') }}
