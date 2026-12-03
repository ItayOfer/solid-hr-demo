{{ config(tags=['invariant']) }}
-- R1: an exit date is never before its hire date (docs/phases/P2.md, "Invariant tests").
select employee_id, hire_date, exit_date
from {{ ref('core_employees') }}
where exit_date < hire_date
