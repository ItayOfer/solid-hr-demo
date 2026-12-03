{{ config(tags=['invariant']) }}
-- R5, issue #40: the salary adjustment is the yearly pay review, 0% raises included. Nobody has
-- two in a calendar year, and everyone employed for a whole calendar year (to 30 November in
-- 2026, the last day of data) has one in it.
with years as (
    select 2009 + row_number() over (order by seq4()) as calendar_year
    from table(generator(rowcount => 17))
),

reviews as (
    select employee_id, year(event_date) as calendar_year, count(*) as review_count
    from {{ ref('core_lifecycle_events') }}
    where event_type = 'salary_adjustment'
    group by employee_id, year(event_date)
),

whole_years as (
    select e.employee_id, y.calendar_year
    from {{ ref('core_employees') }} as e
    inner join years as y
        on e.hire_date <= date_from_parts(y.calendar_year, 1, 1)
        and coalesce(e.exit_date, '2026-11-30'::date)
        >= least(date_from_parts(y.calendar_year, 12, 31), '2026-11-30'::date)
)

select employee_id, calendar_year, 'salary adjustments in the year: ' || review_count as problem
from reviews
where review_count > 1

union all

select w.employee_id, w.calendar_year, 'employed the whole year with no salary adjustment'
from whole_years as w
left join reviews as r on r.employee_id = w.employee_id and r.calendar_year = w.calendar_year
where r.employee_id is null
