-- core_assignments: stg_hr_assignments, one row per staging row. The HR system's effective_date
-- and end_date become valid_from_date and valid_to_date (inclusive; null while current).
select
    cast(assignment_id as integer) as assignment_id,
    cast(employee_id as integer) as employee_id,
    cast(department_id as varchar) as department_id,
    cast(job_id as varchar) as job_id,
    cast(manager_employee_id as integer) as manager_employee_id,
    cast(effective_date as date) as valid_from_date,
    cast(end_date as date) as valid_to_date
from {{ ref('stg_hr_assignments') }}
