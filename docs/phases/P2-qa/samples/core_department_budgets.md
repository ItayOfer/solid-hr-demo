# core_department_budgets

Monthly people budget per department from finance: planned pay cost and planned headcount.

Shown: 20 of 642 rows, picked by a seeded hash of the primary key (department_id, month_start_date). Columns in spec order. Contact details are the generator's fictional ones.

| department_id | month_start_date | budget_usd | budgeted_headcount |
| --- | --- | --- | --- |
| customer_support | 2025-01-01 | 427201.37 | 107 |
| customer_support | 2025-07-01 | 347080.91 | 84 |
| executive | 2024-11-01 | 115563.38 | 6 |
| executive | 2024-12-01 | 119123.45 | 6 |
| finance | 2025-11-01 | 130300.13 | 18 |
| finance | 2026-02-01 | 128431.56 | 18 |
| north_picking | 2023-08-01 | 635285.15 | 157 |
| north_shipping | 2025-04-01 | 323624.96 | 78 |
| north_shipping | 2026-05-01 | 352542.14 | 80 |
| operations | 2023-08-01 | 76047.23 | 12 |
| operations | 2026-06-01 | 101327.53 | 15 |
| people | 2024-01-01 | 87127.44 | 15 |
| people | 2025-10-01 | 95306.14 | 17 |
| sales | 2026-05-01 | 271562.38 | 39 |
| south_picking | 2024-05-01 | 674020.72 | 159 |
| south_picking | 2024-11-01 | 730478.21 | 164 |
| south_picking | 2026-01-01 | 737454.66 | 170 |
| south_picking | 2026-10-01 | 758554.63 | 172 |
| south_shipping | 2023-05-01 | 288430.88 | 71 |
| technology | 2024-04-01 | 399407.31 | 42 |

```sql
select department_id, month_start_date, budget_usd, budgeted_headcount from (select department_id, month_start_date, budget_usd, budgeted_headcount from core_department_budgets order by md5(concat('p2-qa-sample:', concat_ws('|', cast(department_id as varchar), cast(month_start_date as varchar)))), department_id, month_start_date limit 20) as picked order by department_id, month_start_date
```
