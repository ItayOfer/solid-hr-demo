-- core_company_events: stg_operations_company_events, one row per staging row, every column cast to its spec type.
select
    cast(company_event_id as varchar) as company_event_id,
    cast(event_date as date) as event_date,
    cast(site_id as varchar) as site_id,
    cast(event_kind as varchar) as event_kind,
    cast(event_title as varchar) as event_title,
    cast(event_description as varchar) as event_description
from {{ ref('stg_operations_company_events') }}
