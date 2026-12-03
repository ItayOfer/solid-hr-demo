-- hr_compensation.csv as loaded into raw_hr_compensation: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(compensation_id, '') as integer) as compensation_id,
    cast(nullif(employee_id, '') as integer) as employee_id,
    to_date(nullif(effective_date, ''), 'YYYY-MM-DD') as effective_date,
    to_date(nullif(end_date, ''), 'YYYY-MM-DD') as end_date,
    cast(nullif(hourly_rate_usd, '') as number(8,2)) as hourly_rate_usd,
    cast(nullif(annual_salary_usd, '') as number(12,2)) as annual_salary_usd,
    cast(nullif(change_reason, '') as varchar) as change_reason
from {{ source('raw', 'raw_hr_compensation') }}
