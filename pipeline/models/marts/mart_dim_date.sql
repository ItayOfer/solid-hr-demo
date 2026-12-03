-- mart_dim_date: every day from 1 January 2010 to 30 November 2026 (6,178 rows), with its
-- Monday-to-Sunday week, its month, and the weekend and public-holiday markers from
-- core_public_holidays. Days of the week use ISO numbering (1 Monday to 7 Sunday), so the result
-- doesn't depend on the session's WEEK_START.
with days as (
    select dateadd(day, row_number() over (order by seq4()) - 1, '2010-01-01'::date) as calendar_date
    from table(generator(rowcount => 7000))
),

calendar as (
    select calendar_date, dayofweekiso(calendar_date) as day_of_week_number
    from days
    where calendar_date <= '2026-11-30'::date
)

select
    cast(c.calendar_date as date) as calendar_date,
    cast(dateadd(day, 1 - c.day_of_week_number, c.calendar_date) as date) as week_start_date,
    cast(date_trunc('month', c.calendar_date) as date) as month_start_date,
    cast(year(c.calendar_date) as integer) as calendar_year,
    cast(c.day_of_week_number as integer) as day_of_week_number,
    cast(
        decode(
            c.day_of_week_number,
            1, 'Monday', 2, 'Tuesday', 3, 'Wednesday', 4, 'Thursday',
            5, 'Friday', 6, 'Saturday', 7, 'Sunday'
        ) as varchar
    ) as day_name,
    cast(c.day_of_week_number >= 6 as boolean) as is_weekend,
    cast(h.holiday_date is not null as boolean) as is_public_holiday,
    cast(h.holiday_name as varchar) as holiday_name
from calendar as c
left join {{ ref('core_public_holidays') }} as h on h.holiday_date = c.calendar_date
