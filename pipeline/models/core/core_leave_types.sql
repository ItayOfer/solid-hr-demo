-- core_leave_types: stg_leave_types, one row per staging row, every column cast to its spec type.
select
    cast(leave_type_id as varchar) as leave_type_id,
    cast(leave_type_name as varchar) as leave_type_name,
    cast(is_paid as boolean) as is_paid
from {{ ref('stg_leave_types') }}
