-- core_sites: stg_hr_sites, one row per staging row, every column cast to its spec type.
select
    cast(site_id as varchar) as site_id,
    cast(site_name as varchar) as site_name,
    cast(site_kind as varchar) as site_kind,
    cast(city as varchar) as city
from {{ ref('stg_hr_sites') }}
