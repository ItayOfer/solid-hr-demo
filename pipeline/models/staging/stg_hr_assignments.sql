-- hr_assignments.csv as loaded into raw_hr_assignments: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(assignment_id, '') as integer) as assignment_id,
    cast(nullif(employee_id, '') as integer) as employee_id,
    cast(nullif(department_id, '') as varchar) as department_id,
    cast(nullif(job_id, '') as varchar) as job_id,
    cast(nullif(manager_employee_id, '') as integer) as manager_employee_id,
    to_date(nullif(effective_date, ''), 'YYYY-MM-DD') as effective_date,
    to_date(nullif(end_date, ''), 'YYYY-MM-DD') as end_date
from {{ source('raw', 'raw_hr_assignments') }}
