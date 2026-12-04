-- core_employees: stg_hr_employees, one row per staging row, every column cast to its spec type.
select
    cast(employee_id as integer) as employee_id,
    cast(first_name as varchar) as first_name,
    cast(last_name as varchar) as last_name,
    cast(birth_date as date) as birth_date,
    cast(gender as varchar) as gender,
    cast(email as varchar) as email,
    cast(phone_number as varchar) as phone_number,
    cast(home_address as varchar) as home_address,
    cast(hire_date as date) as hire_date,
    cast(exit_date as date) as exit_date,
    cast(exit_type as varchar) as exit_type,
    cast(exit_reason as varchar) as exit_reason
from {{ ref('stg_hr_employees') }}
