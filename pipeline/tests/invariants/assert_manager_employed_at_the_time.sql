{{ config(tags=['invariant']) }}
-- R2: every manager is employed on every day of the assignment periods they manage, and nobody
-- manages themself.
select
    a.assignment_id,
    a.employee_id,
    a.manager_employee_id,
    case
        when a.manager_employee_id = a.employee_id then 'manages themself'
        when m.employee_id is null then 'the manager is not in core_employees'
        else 'the manager is not employed on every day of the period'
    end as problem
from {{ ref('core_assignments') }} as a
left join {{ ref('core_employees') }} as m on m.employee_id = a.manager_employee_id
where a.manager_employee_id is not null
    and (
        a.manager_employee_id = a.employee_id
        or m.employee_id is null
        or m.hire_date > a.valid_from_date
        or coalesce(m.exit_date, '2026-11-30'::date)
        < coalesce(a.valid_to_date, '2026-11-30'::date)
    )
