{{ config(tags=['invariant']) }}
-- R5: every promotion raises job level and pay, in the same department and job family. A move to
-- another department is a transfer, never a promotion.
select e.lifecycle_event_id, e.employee_id, e.event_date
from {{ ref('core_lifecycle_events') }} as e
left join {{ ref('core_jobs') }} as from_job on from_job.job_id = e.from_job_id
left join {{ ref('core_jobs') }} as to_job on to_job.job_id = e.to_job_id
where e.event_type = 'promotion'
    and not coalesce(
        to_job.job_level > from_job.job_level
        and e.new_annualized_pay_usd > e.old_annualized_pay_usd
        and e.to_department_id = e.from_department_id
        and to_job.job_family = from_job.job_family,
        false
    )
