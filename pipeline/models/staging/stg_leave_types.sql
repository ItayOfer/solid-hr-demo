-- leave_types.csv as loaded into raw_leave_types: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(leave_type_id, '') as varchar) as leave_type_id,
    cast(nullif(leave_type_name, '') as varchar) as leave_type_name,
    to_boolean(nullif(is_paid, '')) as is_paid
from {{ source('raw', 'raw_leave_types') }}
