{{ config(tags=['invariant']) }}
-- R4: vacation, sick leave and unpaid leave are all present, each with approved requests.
with required as (
    select column1 as leave_type_id
    from (values ('vacation'), ('sick'), ('unpaid'))
)

select q.leave_type_id, 'no approved request of this leave type' as problem
from required as q
where not exists (
    select 1
    from {{ ref('core_leave_requests') }} as r
    where r.leave_type_id = q.leave_type_id and r.request_status = 'approved'
)
