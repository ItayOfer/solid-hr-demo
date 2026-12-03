-- hr_lifecycle_events.csv as loaded into raw_hr_lifecycle_events: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(lifecycle_event_id, '') as integer) as lifecycle_event_id,
    cast(nullif(employee_id, '') as integer) as employee_id,
    to_date(nullif(event_date, ''), 'YYYY-MM-DD') as event_date,
    cast(nullif(event_type, '') as varchar) as event_type,
    cast(nullif(event_reason, '') as varchar) as event_reason
from {{ source('raw', 'raw_hr_lifecycle_events') }}
