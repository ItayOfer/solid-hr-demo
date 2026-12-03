-- operations_company_events.csv as loaded into raw_operations_company_events: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(company_event_id, '') as varchar) as company_event_id,
    to_date(nullif(event_date, ''), 'YYYY-MM-DD') as event_date,
    cast(nullif(site_id, '') as varchar) as site_id,
    cast(nullif(event_kind, '') as varchar) as event_kind,
    cast(nullif(event_title, '') as varchar) as event_title,
    cast(nullif(event_description, '') as varchar) as event_description
from {{ source('raw', 'raw_operations_company_events') }}
