-- mart_dim_employee: one row per person in core_employees, without personal or contact details.
-- The latest placement is the assignment on the person's last employed day: the exit date for a
-- leaver (the same rule as core_lifecycle_events, so the one-day assignments that start on an
-- exit date count), 30 November 2026 otherwise. is_active follows its comment literally: an exit
-- date is the last day of employment, so someone leaving on 30 November 2026 was still employed
-- that day.
with employees as (
    select
        employee_id,
        hire_date,
        exit_date,
        exit_type,
        exit_reason,
        coalesce(exit_date, '2026-11-30'::date) as last_day
    from {{ ref('core_employees') }}
),

managers as (
    select distinct manager_employee_id as employee_id
    from {{ ref('core_assignments') }}
    where manager_employee_id is not null
)

select
    cast(e.employee_id as integer) as employee_id,
    cast(e.hire_date as date) as hire_date,
    cast(e.exit_date as date) as exit_date,
    cast(e.exit_date is null or e.exit_date >= '2026-11-30'::date as boolean) as is_active,
    cast(iff(e.exit_date is null, null, e.exit_type = 'voluntary') as boolean) as is_voluntary_exit,
    cast(iff(e.exit_date is null, null, e.exit_reason) as varchar) as exit_reason,
    cast(d.site_id as varchar) as latest_site_id,
    cast(a.department_id as varchar) as latest_department_id,
    cast(a.job_id as varchar) as latest_job_id,
    cast(a.manager_employee_id as integer) as latest_manager_employee_id,
    cast(m.employee_id is not null as boolean) as is_people_manager
from employees as e
left join {{ ref('core_assignments') }} as a
    on a.employee_id = e.employee_id
    and e.last_day between a.valid_from_date and coalesce(a.valid_to_date, '9999-12-31'::date)
left join {{ ref('core_departments') }} as d on d.department_id = a.department_id
left join managers as m on m.employee_id = e.employee_id
