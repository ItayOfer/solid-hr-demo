-- core_lifecycle_events: stg_hr_lifecycle_events, one row per staging row, with what changed.
-- "Just after" an event is the person's assignment and pay period on the event date; "just
-- before" is the one on the day before. An exit takes effect at the end of its date (the last
-- day of employment), so for an exit "just before" is the event date itself and there is no
-- "after". A hire has no "before". Assignment and pay periods never overlap, so each join finds
-- at most one row.
with events as (
    select
        lifecycle_event_id,
        employee_id,
        event_date,
        event_type,
        event_reason,
        iff(event_type = 'exit', event_date, dateadd(day, -1, event_date)) as before_date
    from {{ ref('stg_hr_lifecycle_events') }}
),

pay as (
    select
        employee_id,
        effective_date,
        end_date,
        coalesce(annual_salary_usd, hourly_rate_usd * 2080) as annualized_pay_usd
    from {{ ref('stg_hr_compensation') }}
)

select
    cast(e.lifecycle_event_id as integer) as lifecycle_event_id,
    cast(e.employee_id as integer) as employee_id,
    cast(e.event_date as date) as event_date,
    cast(e.event_type as varchar) as event_type,
    cast(e.event_reason as varchar) as event_reason,
    cast(before_job.department_id as varchar) as from_department_id,
    cast(after_job.department_id as varchar) as to_department_id,
    cast(before_job.job_id as varchar) as from_job_id,
    cast(after_job.job_id as varchar) as to_job_id,
    cast(before_pay.annualized_pay_usd as number(12, 2)) as old_annualized_pay_usd,
    cast(after_pay.annualized_pay_usd as number(12, 2)) as new_annualized_pay_usd
from events as e
left join {{ ref('stg_hr_assignments') }} as before_job
    on e.event_type <> 'hire'
    and before_job.employee_id = e.employee_id
    and e.before_date between before_job.effective_date
    and coalesce(before_job.end_date, '9999-12-31'::date)
left join {{ ref('stg_hr_assignments') }} as after_job
    on e.event_type <> 'exit'
    and after_job.employee_id = e.employee_id
    and e.event_date between after_job.effective_date
    and coalesce(after_job.end_date, '9999-12-31'::date)
left join pay as before_pay
    on e.event_type <> 'hire'
    and before_pay.employee_id = e.employee_id
    and e.before_date between before_pay.effective_date
    and coalesce(before_pay.end_date, '9999-12-31'::date)
left join pay as after_pay
    on e.event_type <> 'exit'
    and after_pay.employee_id = e.employee_id
    and e.event_date between after_pay.effective_date
    and coalesce(after_pay.end_date, '9999-12-31'::date)
