-- mart_fct_leave_day: one row per working day of an approved leave request, from 1 January 2023
-- to 30 November 2026 (where mart_dim_date ends). A working day is a weekday that is not a public
-- holiday, whether or not the person was rostered that day. Placement is the assignment on the
-- leave day.
select
    cast(r.leave_request_id as integer) as leave_request_id,
    cast(d.calendar_date as date) as leave_date,
    cast(r.employee_id as integer) as employee_id,
    cast(r.leave_type_id as varchar) as leave_type_id,
    cast(dep.site_id as varchar) as site_id,
    cast(a.department_id as varchar) as department_id,
    cast(j.pay_basis as varchar) as pay_basis
from {{ ref('core_leave_requests') }} as r
inner join {{ ref('mart_dim_date') }} as d
    on d.calendar_date between r.start_date and r.end_date
inner join {{ ref('core_assignments') }} as a
    on a.employee_id = r.employee_id
    and d.calendar_date between a.valid_from_date and coalesce(a.valid_to_date, '9999-12-31'::date)
inner join {{ ref('core_jobs') }} as j on j.job_id = a.job_id
inner join {{ ref('core_departments') }} as dep on dep.department_id = a.department_id
where r.request_status = 'approved'
    and d.calendar_date >= '2023-01-01'::date
    and not d.is_weekend
    and not d.is_public_holiday
