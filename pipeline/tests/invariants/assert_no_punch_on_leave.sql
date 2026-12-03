{{ config(tags=['invariant']) }}
-- R3: nobody clocks in or out on a date inside one of their approved leave requests (leave is
-- taken in whole days).
select p.punch_id, p.employee_id, p.work_date, r.leave_request_id
from {{ ref('core_clock_punches') }} as p
inner join {{ ref('core_leave_requests') }} as r
    on r.employee_id = p.employee_id
    and r.request_status = 'approved'
    and p.work_date between r.start_date and r.end_date
