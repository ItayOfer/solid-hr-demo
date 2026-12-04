SELECT site_id AS site, COALESCE(COUNT(*), 0) AS value FROM mart_fct_employee_month WHERE is_active_at_month_end AND month_start_date = CAST('2025-02-01' AS DATE) GROUP BY 1 ORDER BY 1
