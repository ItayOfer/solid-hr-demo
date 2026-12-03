-- core_public_holidays: stg_hr_public_holidays, one row per staging row, every column cast to its spec type.
select
    cast(holiday_date as date) as holiday_date,
    cast(holiday_name as varchar) as holiday_name
from {{ ref('stg_hr_public_holidays') }}
