-- mart_dim_department: core_departments, one row per department, with its parent's name.
select
    cast(d.department_id as varchar) as department_id,
    cast(d.department_name as varchar) as department_name,
    cast(d.site_id as varchar) as site_id,
    cast(d.parent_department_id as varchar) as parent_department_id,
    cast(p.department_name as varchar) as parent_department_name
from {{ ref('core_departments') }} as d
left join {{ ref('core_departments') }} as p on p.department_id = d.parent_department_id
