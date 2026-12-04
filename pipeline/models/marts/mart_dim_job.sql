-- mart_dim_job: core_jobs, one row per job.
select
    cast(job_id as varchar) as job_id,
    cast(job_title as varchar) as job_title,
    cast(job_family as varchar) as job_family,
    cast(job_level as integer) as job_level,
    cast(pay_basis as varchar) as pay_basis
from {{ ref('core_jobs') }}
