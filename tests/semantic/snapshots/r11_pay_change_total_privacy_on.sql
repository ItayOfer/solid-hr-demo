SELECT AVG(pay_change_pct) AS value, COUNT(DISTINCT employee_id) AS group_size FROM mart_fct_lifecycle_event WHERE NOT pay_change_pct IS NULL HAVING COUNT(DISTINCT employee_id) >= 3
