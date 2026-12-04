-- hr_employees.csv as loaded into raw_hr_employees: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(employee_id, '') as integer) as employee_id,
    cast(nullif(first_name, '') as varchar) as first_name,
    cast(nullif(last_name, '') as varchar) as last_name,
    to_date(nullif(birth_date, ''), 'YYYY-MM-DD') as birth_date,
    cast(nullif(gender, '') as varchar) as gender,
    cast(nullif(email, '') as varchar) as email,
    cast(nullif(phone_number, '') as varchar) as phone_number,
    cast(nullif(home_address, '') as varchar) as home_address,
    to_date(nullif(hire_date, ''), 'YYYY-MM-DD') as hire_date,
    to_date(nullif(exit_date, ''), 'YYYY-MM-DD') as exit_date,
    cast(nullif(exit_type, '') as varchar) as exit_type,
    cast(nullif(exit_reason, '') as varchar) as exit_reason
from {{ source('raw', 'raw_hr_employees') }}
