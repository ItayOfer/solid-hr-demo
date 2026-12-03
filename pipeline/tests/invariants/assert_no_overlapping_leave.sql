{{ config(tags=['invariant']) }}
-- R4: two approved leave requests of one person never share a date.
select a.employee_id, a.leave_request_id, b.leave_request_id as overlapping_request_id
from {{ ref('core_leave_requests') }} as a
inner join {{ ref('core_leave_requests') }} as b
    on b.employee_id = a.employee_id
    and b.leave_request_id > a.leave_request_id
    and b.start_date <= a.end_date
    and a.start_date <= b.end_date
where a.request_status = 'approved' and b.request_status = 'approved'
