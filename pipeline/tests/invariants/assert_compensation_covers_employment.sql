{{ config(tags=['invariant']) }}
-- R5: each person's pay periods run from the hire date to the exit date with no gap and no
-- overlap; only the current period of someone still employed is open-ended (valid_to_date null).
with periods as (
    select
        p.employee_id,
        p.compensation_id as period_id,
        p.valid_from_date,
        p.valid_to_date,
        e.hire_date,
        e.exit_date,
        lag(p.valid_to_date) over (
            partition by p.employee_id order by p.valid_from_date, p.compensation_id
        ) as previous_to_date,
        row_number() over (
            partition by p.employee_id order by p.valid_from_date, p.compensation_id
        ) as period_number,
        count(*) over (partition by p.employee_id) as period_count
    from {{ ref('core_compensation') }} as p
    inner join {{ ref('core_employees') }} as e on e.employee_id = p.employee_id
)

select employee_id, period_id, 'the first period does not start on the hire date' as problem
from periods
where period_number = 1 and valid_from_date <> hire_date

union all

select employee_id, period_id, 'a gap or an overlap with the period before'
from periods
where period_number > 1
    and (previous_to_date is null or valid_from_date <> dateadd(day, 1, previous_to_date))

union all

select employee_id, period_id, 'the period ends before it starts'
from periods
where valid_to_date < valid_from_date

union all

select employee_id, period_id, 'the last period of a leaver does not end on the exit date'
from periods
where period_number = period_count
    and exit_date is not null
    and (valid_to_date is null or valid_to_date <> exit_date)

union all

select employee_id, period_id, 'the current period of someone still employed is closed'
from periods
where period_number = period_count and exit_date is null and valid_to_date is not null

union all

select e.employee_id, null, 'no period at all'
from {{ ref('core_employees') }} as e
where not exists (
    select 1 from {{ ref('core_compensation') }} as p where p.employee_id = e.employee_id
)
