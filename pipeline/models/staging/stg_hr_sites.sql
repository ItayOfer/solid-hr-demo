-- hr_sites.csv as loaded into raw_hr_sites: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(site_id, '') as varchar) as site_id,
    cast(nullif(site_name, '') as varchar) as site_name,
    cast(nullif(site_kind, '') as varchar) as site_kind,
    cast(nullif(city, '') as varchar) as city
from {{ source('raw', 'raw_hr_sites') }}
