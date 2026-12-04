-- mart_fct_employee_month: one row per person per month from January 2023 to November 2026 in
-- which they were employed for at least one day. The rules, from spec/schema.yml:
--   * Placement (site, department, job, manager, pay) is the assignment and pay period on the
--     person's last employed day of the month: the month's last day, the exit date, or
--     30 November 2026, whichever comes first.
--   * Whole months (tenure, months since the last promotion) from day a to day b: the calendar
--     months between them, less one when b's day of the month is before a's, unless b is the
--     last day of its month (15 January to 14 March is 1; 31 January to 28 February is 1). So a
--     count read at each month end goes up by exactly one a month, whatever a's day. The
--     generator counts the same way (hr_datagen.dates.whole_months).
--   * Overtime weeks run Monday to Sunday from 2 January 2023 (the first full week of hours
--     data). A week counts with at least 1.0 overtime hour in mart_fct_employee_day. Streaks end
--     at the last full week ending on or before the last employed day of the month. The week
--     containing the hire date counts as a Monday-to-Sunday week, even when the hire is not on a
--     Monday, if it has at least 1.0 overtime hour (the generator's reading; P3 carries the same
--     definition).
--   * Hours and shift days are sums over mart_fct_employee_day, leave days counts over
--     mart_fct_leave_day, both in the calendar month.
--   * pay_cost_usd: each employed day's yearly base pay / 365; less yearly base pay / 260 per
--     unpaid leave day; plus, on a day with an hourly rate, overtime hours x the rate x 1.5. A
--     day with a missing clock-out has null overtime, so it adds no overtime pay.
with months as (
    select month_start_date, month_end_date
    from {{ ref('mart_dim_month') }}
    where month_start_date between '2023-01-01'::date and '2026-11-01'::date
),

employee_months as (
    select
        e.employee_id,
        e.hire_date,
        e.exit_date,
        e.exit_type,
        e.exit_reason,
        m.month_start_date,
        m.month_end_date,
        greatest(m.month_start_date, e.hire_date) as first_day,
        least(m.month_end_date, coalesce(e.exit_date, '2026-11-30'::date)) as last_day
    from {{ ref('core_employees') }} as e
    inner join months as m
        on m.month_start_date <= coalesce(e.exit_date, '2026-11-30'::date)
        and m.month_end_date >= e.hire_date
),

-- The Monday of the last full Monday-to-Sunday week ending on or before last_day, numbered from
-- week 0, the week of 2 January 2023.
with_last_week as (
    select
        employee_months.*,
        datediff(
            day,
            '2023-01-02'::date,
            dateadd(day, -6 - mod(dayofweekiso(last_day), 7), last_day)
        ) / 7 as last_full_week
    from employee_months
),

promotions as (
    select employee_id, event_date
    from {{ ref('core_lifecycle_events') }}
    where event_type = 'promotion'
),

promotion_months as (
    select
        m.employee_id,
        m.month_start_date,
        max(iff(p.event_date <= m.last_day, p.event_date, null)) as last_promotion_date,
        count_if(p.event_date between m.month_start_date and m.month_end_date) > 0
            as is_promoted_this_month
    from employee_months as m
    left join promotions as p on p.employee_id = m.employee_id
    group by m.employee_id, m.month_start_date
),

-- Overtime weeks and their runs (consecutive weeks), as week numbers.
overtime_weeks as (
    select
        employee_id,
        datediff(day, '2023-01-02'::date, dateadd(day, 1 - dayofweekiso(work_date), work_date)) / 7
            as week_number
    from {{ ref('mart_fct_employee_day') }}
    where work_date >= '2023-01-02'::date
    group by employee_id, week_number
    having sum(coalesce(overtime_hours, 0)) >= 1.0
),

overtime_runs as (
    select employee_id, min(week_number) as first_week, max(week_number) as last_week
    from (
        select
            employee_id,
            week_number,
            week_number - row_number() over (partition by employee_id order by week_number)
                as run_id
        from overtime_weeks
    )
    group by employee_id, run_id
),

streaks as (
    select
        m.employee_id,
        m.month_start_date,
        coalesce(
            max(iff(r.last_week >= m.last_full_week, m.last_full_week - r.first_week + 1, 0)), 0
        ) as current_overtime_streak_weeks,
        coalesce(max(least(r.last_week, m.last_full_week) - r.first_week + 1), 0)
            as longest_overtime_streak_weeks
    from with_last_week as m
    left join overtime_runs as r
        on r.employee_id = m.employee_id and r.first_week <= m.last_full_week
    group by m.employee_id, m.month_start_date
),

hours as (
    select
        employee_id,
        date_trunc('month', work_date) as month_start_date,
        count_if(is_scheduled) as scheduled_shift_days,
        sum(scheduled_hours) as scheduled_hours,
        sum(coalesce(worked_hours, 0)) as worked_hours,
        sum(coalesce(overtime_hours, 0)) as overtime_hours
    from {{ ref('mart_fct_employee_day') }}
    group by employee_id, date_trunc('month', work_date)
),

leave as (
    select
        employee_id,
        date_trunc('month', leave_date) as month_start_date,
        count_if(leave_type_id = 'sick') as sick_leave_days,
        count_if(leave_type_id = 'vacation') as vacation_leave_days,
        count_if(leave_type_id = 'unpaid') as unpaid_leave_days
    from {{ ref('mart_fct_leave_day') }}
    group by employee_id, date_trunc('month', leave_date)
),

-- Pay cost, in three parts: base pay per employed day, less unpaid leave, plus overtime.
base_pay as (
    select
        m.employee_id,
        m.month_start_date,
        sum(
            c.annualized_pay_usd
            * (
                datediff(
                    day,
                    greatest(c.valid_from_date, m.first_day),
                    least(coalesce(c.valid_to_date, '9999-12-31'::date), m.last_day)
                )
                + 1
            )
            / 365
        ) as base_cost
    from employee_months as m
    inner join {{ ref('core_compensation') }} as c
        on c.employee_id = m.employee_id
        and c.valid_from_date <= m.last_day
        and coalesce(c.valid_to_date, '9999-12-31'::date) >= m.first_day
    group by m.employee_id, m.month_start_date
),

unpaid_pay as (
    select
        l.employee_id,
        date_trunc('month', l.leave_date) as month_start_date,
        sum(c.annualized_pay_usd / 260) as unpaid_cost
    from {{ ref('mart_fct_leave_day') }} as l
    inner join {{ ref('core_compensation') }} as c
        on c.employee_id = l.employee_id
        and l.leave_date between c.valid_from_date and coalesce(c.valid_to_date, '9999-12-31'::date)
    where l.leave_type_id = 'unpaid'
    group by l.employee_id, date_trunc('month', l.leave_date)
),

overtime_pay as (
    select
        d.employee_id,
        date_trunc('month', d.work_date) as month_start_date,
        sum(d.overtime_hours * c.hourly_rate_usd * 1.5) as overtime_cost
    from {{ ref('mart_fct_employee_day') }} as d
    inner join {{ ref('core_compensation') }} as c
        on c.employee_id = d.employee_id
        and d.work_date between c.valid_from_date and coalesce(c.valid_to_date, '9999-12-31'::date)
    where d.overtime_hours > 0 and c.hourly_rate_usd is not null
    group by d.employee_id, date_trunc('month', d.work_date)
)

select
    cast(m.employee_id as integer) as employee_id,
    cast(m.month_start_date as date) as month_start_date,
    cast(dep.site_id as varchar) as site_id,
    cast(a.department_id as varchar) as department_id,
    cast(a.job_id as varchar) as job_id,
    cast(j.job_level as integer) as job_level,
    cast(a.manager_employee_id as integer) as manager_employee_id,
    cast(j.pay_basis as varchar) as pay_basis,
    cast(datediff(day, m.first_day, m.last_day) + 1 as integer) as employed_days,
    cast(m.hire_date <= m.month_start_date as boolean) as is_active_at_month_start,
    cast(m.exit_date is null or m.exit_date >= m.month_end_date as boolean)
        as is_active_at_month_end,
    cast(m.hire_date between m.month_start_date and m.month_end_date as boolean)
        as is_hired_this_month,
    cast(coalesce(m.exit_date between m.month_start_date and m.month_end_date, false) as boolean)
        as is_exited_this_month,
    cast(
        iff(m.exit_date between m.month_start_date and m.month_end_date, m.exit_type = 'voluntary', null)
        as boolean
    ) as is_voluntary_exit,
    cast(
        iff(m.exit_date between m.month_start_date and m.month_end_date, m.exit_reason, null)
        as varchar
    ) as exit_reason,
    cast(p.is_promoted_this_month as boolean) as is_promoted_this_month,
    cast(
        greatest(
            datediff(month, m.hire_date, m.last_day)
            - iff(
                day(m.last_day) < day(m.hire_date) and m.last_day <> last_day(m.last_day, 'month'),
                1,
                0
            ),
            0
        ) as integer
    ) as tenure_months,
    cast(
        greatest(
            datediff(month, coalesce(p.last_promotion_date, m.hire_date), m.last_day)
            - iff(
                day(m.last_day) < day(coalesce(p.last_promotion_date, m.hire_date))
                and m.last_day <> last_day(m.last_day, 'month'),
                1,
                0
            ),
            0
        ) as integer
    ) as months_since_last_promotion,
    cast(s.current_overtime_streak_weeks as integer) as current_overtime_streak_weeks,
    cast(s.longest_overtime_streak_weeks as integer) as longest_overtime_streak_weeks,
    cast(coalesce(h.scheduled_shift_days, 0) as integer) as scheduled_shift_days,
    cast(coalesce(h.scheduled_hours, 0) as number(7, 2)) as scheduled_hours,
    cast(coalesce(h.worked_hours, 0) as number(7, 2)) as worked_hours,
    cast(coalesce(h.overtime_hours, 0) as number(7, 2)) as overtime_hours,
    cast(coalesce(l.sick_leave_days, 0) as integer) as sick_leave_days,
    cast(coalesce(l.vacation_leave_days, 0) as integer) as vacation_leave_days,
    cast(coalesce(l.unpaid_leave_days, 0) as integer) as unpaid_leave_days,
    cast(c.annualized_pay_usd as number(12, 2)) as annualized_pay_usd,
    cast(
        b.base_cost - coalesce(u.unpaid_cost, 0) + coalesce(o.overtime_cost, 0) as number(12, 2)
    ) as pay_cost_usd
from with_last_week as m
inner join {{ ref('core_assignments') }} as a
    on a.employee_id = m.employee_id
    and m.last_day between a.valid_from_date and coalesce(a.valid_to_date, '9999-12-31'::date)
inner join {{ ref('core_jobs') }} as j on j.job_id = a.job_id
inner join {{ ref('core_departments') }} as dep on dep.department_id = a.department_id
inner join {{ ref('core_compensation') }} as c
    on c.employee_id = m.employee_id
    and m.last_day between c.valid_from_date and coalesce(c.valid_to_date, '9999-12-31'::date)
inner join promotion_months as p
    on p.employee_id = m.employee_id and p.month_start_date = m.month_start_date
inner join streaks as s
    on s.employee_id = m.employee_id and s.month_start_date = m.month_start_date
inner join base_pay as b
    on b.employee_id = m.employee_id and b.month_start_date = m.month_start_date
left join hours as h on h.employee_id = m.employee_id and h.month_start_date = m.month_start_date
left join leave as l on l.employee_id = m.employee_id and l.month_start_date = m.month_start_date
left join unpaid_pay as u
    on u.employee_id = m.employee_id and u.month_start_date = m.month_start_date
left join overtime_pay as o
    on o.employee_id = m.employee_id and o.month_start_date = m.month_start_date
