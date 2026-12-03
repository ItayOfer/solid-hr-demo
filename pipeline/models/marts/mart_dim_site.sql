-- mart_dim_site: core_sites, one row per site.
select
    cast(site_id as varchar) as site_id,
    cast(site_name as varchar) as site_name,
    cast(site_kind as varchar) as site_kind,
    cast(city as varchar) as city
from {{ ref('core_sites') }}
