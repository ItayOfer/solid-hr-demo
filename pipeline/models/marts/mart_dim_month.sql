-- mart_dim_month: one row per month of mart_dim_date, January 2010 to November 2026 (203 rows).
-- working_days counts the weekdays that are not public holidays.
select
    cast(month_start_date as date) as month_start_date,
    cast(last_day(month_start_date, 'month') as date) as month_end_date,
    cast(year(month_start_date) as integer) as calendar_year,
    cast(quarter(month_start_date) as integer) as calendar_quarter,
    cast(month(month_start_date) as integer) as month_number,
    cast(
        decode(
            month(month_start_date),
            1, 'January', 2, 'February', 3, 'March', 4, 'April', 5, 'May', 6, 'June',
            7, 'July', 8, 'August', 9, 'September', 10, 'October', 11, 'November', 12, 'December'
        ) || ' ' || year(month_start_date) as varchar
    ) as month_name,
    cast(count_if(not is_weekend and not is_public_holiday) as integer) as working_days
from {{ ref('mart_dim_date') }}
group by month_start_date
