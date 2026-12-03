-- core_compensation: stg_hr_compensation, one row per staging row. annualized_pay_usd is the
-- annual salary, or the hourly rate times 2,080 hours (40 a week), so hourly and salaried pay
-- compare. effective_date and end_date become valid_from_date and valid_to_date.
select
    cast(compensation_id as integer) as compensation_id,
    cast(employee_id as integer) as employee_id,
    cast(hourly_rate_usd as number(8, 2)) as hourly_rate_usd,
    cast(annual_salary_usd as number(12, 2)) as annual_salary_usd,
    cast(coalesce(annual_salary_usd, hourly_rate_usd * 2080) as number(12, 2))
        as annualized_pay_usd,
    cast(change_reason as varchar) as change_reason,
    cast(effective_date as date) as valid_from_date,
    cast(end_date as date) as valid_to_date
from {{ ref('stg_hr_compensation') }}
