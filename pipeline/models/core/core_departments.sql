-- core_departments: stg_hr_departments, one row per staging row, every column cast to its spec type.
select
    cast(department_id as varchar) as department_id,
    cast(department_name as varchar) as department_name,
    cast(site_id as varchar) as site_id,
    cast(parent_department_id as varchar) as parent_department_id
from {{ ref('stg_hr_departments') }}
