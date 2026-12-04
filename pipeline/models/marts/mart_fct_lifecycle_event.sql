-- mart_fct_lifecycle_event: one row per event in core_lifecycle_events, back to each hire date.
-- Before and after follow core_lifecycle_events' rule: "just after" is the event date; "just
-- before" is the day before, except for an exit, which takes effect at the end of its date (the
-- last day of employment), so its "before" is the exit date itself; a hire has no "before".
-- The manager is the one in the "before" assignment, and for a hire the first one.
-- site_id and department_id are after the event, or for an exit the ones the person left.
-- pay_change_pct is (new - old) / old on yearly base pay, rounded half away from zero to 4
-- decimals by the cast. tenure_months counts whole months as mart_fct_employee_month does: a
-- month counts when the event day is on or after the hire day, or is its month's last day.
with events as (
    select
        l.*,
        e.hire_date,
        e.exit_type,
        case
            when l.event_type = 'hire' then l.event_date
            when l.event_type = 'exit' then l.event_date
            else dateadd(day, -1, l.event_date)
        end as manager_date
    from {{ ref('core_lifecycle_events') }} as l
    inner join {{ ref('core_employees') }} as e on e.employee_id = l.employee_id
)

select
    cast(ev.lifecycle_event_id as integer) as lifecycle_event_id,
    cast(ev.employee_id as integer) as employee_id,
    cast(ev.event_date as date) as event_date,
    cast(date_trunc('month', ev.event_date) as date) as event_month_start_date,
    cast(ev.event_type as varchar) as event_type,
    cast(ev.event_reason as varchar) as event_reason,
    cast(iff(ev.event_type = 'exit', ev.exit_type = 'voluntary', null) as boolean)
        as is_voluntary_exit,
    cast(coalesce(to_dep.site_id, from_dep.site_id) as varchar) as site_id,
    cast(coalesce(ev.to_department_id, ev.from_department_id) as varchar) as department_id,
    cast(a.manager_employee_id as integer) as manager_employee_id,
    cast(from_dep.site_id as varchar) as from_site_id,
    cast(to_dep.site_id as varchar) as to_site_id,
    cast(ev.from_department_id as varchar) as from_department_id,
    cast(ev.to_department_id as varchar) as to_department_id,
    cast(ev.from_job_id as varchar) as from_job_id,
    cast(ev.to_job_id as varchar) as to_job_id,
    cast(from_job.job_level as integer) as old_job_level,
    cast(to_job.job_level as integer) as new_job_level,
    cast(ev.old_annualized_pay_usd as number(12, 2)) as old_annualized_pay_usd,
    cast(ev.new_annualized_pay_usd as number(12, 2)) as new_annualized_pay_usd,
    cast(
        iff(
            ev.event_type in ('hire', 'exit'),
            null,
            ev.new_annualized_pay_usd - ev.old_annualized_pay_usd
        ) as number(12, 2)
    ) as pay_change_usd,
    cast(
        iff(
            ev.event_type in ('hire', 'exit'),
            null,
            cast(ev.new_annualized_pay_usd - ev.old_annualized_pay_usd as number(38, 12))
            / ev.old_annualized_pay_usd
        ) as number(7, 4)
    ) as pay_change_pct,
    cast(
        greatest(
            datediff(month, ev.hire_date, ev.event_date)
            - iff(
                day(ev.event_date) < day(ev.hire_date)
                and ev.event_date <> last_day(ev.event_date, 'month'),
                1,
                0
            ),
            0
        ) as integer
    ) as tenure_months
from events as ev
left join {{ ref('core_departments') }} as from_dep on from_dep.department_id = ev.from_department_id
left join {{ ref('core_departments') }} as to_dep on to_dep.department_id = ev.to_department_id
left join {{ ref('core_jobs') }} as from_job on from_job.job_id = ev.from_job_id
left join {{ ref('core_jobs') }} as to_job on to_job.job_id = ev.to_job_id
left join {{ ref('core_assignments') }} as a
    on a.employee_id = ev.employee_id
    and ev.manager_date between a.valid_from_date and coalesce(a.valid_to_date, '9999-12-31'::date)
