-- hr_departments.csv as loaded into raw_hr_departments: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(department_id, '') as varchar) as department_id,
    cast(nullif(department_name, '') as varchar) as department_name,
    cast(nullif(site_id, '') as varchar) as site_id,
    cast(nullif(parent_department_id, '') as varchar) as parent_department_id
from {{ source('raw', 'raw_hr_departments') }}
