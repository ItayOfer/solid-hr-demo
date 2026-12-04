-- mart_dim_leave_type: core_leave_types, one row per leave type.
select
    cast(leave_type_id as varchar) as leave_type_id,
    cast(leave_type_name as varchar) as leave_type_name,
    cast(is_paid as boolean) as is_paid
from {{ ref('core_leave_types') }}
