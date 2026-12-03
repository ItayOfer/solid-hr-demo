-- finance_department_budgets.csv as loaded into raw_finance_department_budgets: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(department_id, '') as varchar) as department_id,
    to_date(nullif(month_start_date, ''), 'YYYY-MM-DD') as month_start_date,
    cast(nullif(budget_usd, '') as number(12,2)) as budget_usd,
    cast(nullif(budgeted_headcount, '') as integer) as budgeted_headcount
from {{ source('raw', 'raw_finance_department_budgets') }}
