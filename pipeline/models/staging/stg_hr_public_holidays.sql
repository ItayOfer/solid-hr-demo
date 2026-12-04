-- hr_public_holidays.csv as loaded into raw_hr_public_holidays: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    to_date(nullif(holiday_date, ''), 'YYYY-MM-DD') as holiday_date,
    cast(nullif(holiday_name, '') as varchar) as holiday_name
from {{ source('raw', 'raw_hr_public_holidays') }}
