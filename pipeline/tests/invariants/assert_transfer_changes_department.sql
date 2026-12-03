{{ config(tags=['invariant']) }}
-- R5: every transfer changes department; a salary adjustment (the yearly pay review) changes
-- neither job nor department, and never lowers pay.
select lifecycle_event_id, employee_id, event_date, 'a transfer within one department' as problem
from {{ ref('core_lifecycle_events') }}
where event_type = 'transfer'
    and not coalesce(from_department_id <> to_department_id, false)

union all

select
    lifecycle_event_id,
    employee_id,
    event_date,
    'a salary adjustment that changes job or department, or lowers pay'
from {{ ref('core_lifecycle_events') }}
where event_type = 'salary_adjustment'
    and not coalesce(
        from_job_id = to_job_id
        and from_department_id = to_department_id
        and new_annualized_pay_usd >= old_annualized_pay_usd,
        false
    )
