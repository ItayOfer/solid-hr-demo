# core_department_budgets

Monthly people budget per department from finance: planned pay cost and planned headcount.

Shown: 20 of 642 rows, picked by a seeded hash of the primary key (department_id, month_start_date). Columns in spec order. Contact details are the generator's fictional ones.

| department_id | month_start_date | budget_usd | budgeted_headcount |
| --- | --- | --- | --- |
| customer_support | 2025-01-01 | 437926.12 | 108 |
| customer_support | 2025-07-01 | 347736.48 | 86 |
| executive | 2024-11-01 | 121102.97 | 6 |
| executive | 2024-12-01 | 124833.69 | 6 |
| finance | 2025-11-01 | 128026.93 | 18 |
| finance | 2026-02-01 | 113955.67 | 18 |
| north_picking | 2023-08-01 | 633810.27 | 157 |
| north_shipping | 2025-04-01 | 327910.26 | 78 |
| north_shipping | 2026-05-01 | 350277.76 | 80 |
| operations | 2023-08-01 | 72968.06 | 12 |
| operations | 2026-06-01 | 101328.41 | 15 |
| people | 2024-01-01 | 80518.43 | 15 |
| people | 2025-10-01 | 97899.61 | 17 |
| sales | 2026-05-01 | 274117.70 | 39 |
| south_picking | 2024-05-01 | 665118.57 | 159 |
| south_picking | 2024-11-01 | 725348.68 | 164 |
| south_picking | 2026-01-01 | 731659.87 | 170 |
| south_picking | 2026-10-01 | 763816.13 | 172 |
| south_shipping | 2023-05-01 | 287986.76 | 71 |
| technology | 2024-04-01 | 388933.24 | 42 |

```sql
select department_id, month_start_date, budget_usd, budgeted_headcount from (select department_id, month_start_date, budget_usd, budgeted_headcount from core_department_budgets order by md5(concat('p2-qa-sample:', concat_ws('|', cast(department_id as varchar), cast(month_start_date as varchar)))), department_id, month_start_date limit 20) as picked order by department_id, month_start_date
```
