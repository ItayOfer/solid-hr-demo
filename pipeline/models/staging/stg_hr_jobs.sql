-- hr_jobs.csv as loaded into raw_hr_jobs: every declared column cast from text to its
-- spec type, an empty value as null. One row per raw row; nothing is deleted.
select
    cast(nullif(job_id, '') as varchar) as job_id,
    cast(nullif(job_title, '') as varchar) as job_title,
    cast(nullif(job_family, '') as varchar) as job_family,
    cast(nullif(job_level, '') as integer) as job_level,
    cast(nullif(pay_basis, '') as varchar) as pay_basis
from {{ source('raw', 'raw_hr_jobs') }}
