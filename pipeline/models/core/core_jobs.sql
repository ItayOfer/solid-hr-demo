-- core_jobs: stg_hr_jobs, one row per staging row, every column cast to its spec type.
select
    cast(job_id as varchar) as job_id,
    cast(job_title as varchar) as job_title,
    cast(job_family as varchar) as job_family,
    cast(job_level as integer) as job_level,
    cast(pay_basis as varchar) as pay_basis
from {{ ref('stg_hr_jobs') }}
