{{ config(tags=['invariant']) }}
-- R2: no cycle in the manager hierarchy. From every assignment, walk up the chain of managers as
-- of the assignment's first day. A chain fails if it returns to the person it started from, or
-- runs more than 20 levels. Checking at each assignment's first day finds every cycle: in any
-- cycle, the member whose assignment started last starts a walk on a day when all the others'
-- assignments already hold.
with recursive walk (
    start_assignment_id, start_employee_id, as_of_date, manager_employee_id, depth
) as (
    select assignment_id, employee_id, valid_from_date, manager_employee_id, 1
    from {{ ref('core_assignments') }}
    where manager_employee_id is not null

    union all

    select w.start_assignment_id, w.start_employee_id, w.as_of_date, a.manager_employee_id, w.depth + 1
    from walk as w
    inner join {{ ref('core_assignments') }} as a
        on a.employee_id = w.manager_employee_id
        and a.valid_from_date <= w.as_of_date
        and (a.valid_to_date is null or a.valid_to_date >= w.as_of_date)
    where a.manager_employee_id is not null
        and w.manager_employee_id <> w.start_employee_id
        and w.depth <= 20
)

select
    start_assignment_id,
    start_employee_id,
    as_of_date,
    depth,
    iff(
        manager_employee_id = start_employee_id,
        'the chain of managers returns to its start',
        'the chain of managers runs more than 20 levels'
    ) as problem
from walk
where manager_employee_id = start_employee_id or depth > 20
