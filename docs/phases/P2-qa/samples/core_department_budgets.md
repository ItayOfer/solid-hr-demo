# core_department_budgets

Monthly people budget per department from finance: planned pay cost and planned headcount.

Shown: 20 of 642 rows, picked by a seeded hash of the primary key (department_id, month_start_date). Columns in spec order. Contact details are the generator's fictional ones.

| department_id | month_start_date | budget_usd | budgeted_headcount |
| --- | --- | --- | --- |
| customer_support | 2025-01-01 | 440644.80 | 109 |
| customer_support | 2025-07-01 | 359743.69 | 87 |
| executive | 2024-11-01 | 120114.35 | 6 |
| executive | 2024-12-01 | 123814.61 | 6 |
| finance | 2025-11-01 | 136368.70 | 18 |
| finance | 2026-02-01 | 125468.95 | 18 |
| north_picking | 2023-08-01 | 635948.69 | 157 |
| north_shipping | 2025-04-01 | 326362.56 | 78 |
| north_shipping | 2026-05-01 | 352898.87 | 80 |
| operations | 2023-08-01 | 71993.77 | 12 |
| operations | 2026-06-01 | 105182.39 | 15 |
| people | 2024-01-01 | 86885.66 | 15 |
| people | 2025-10-01 | 98915.41 | 17 |
| sales | 2026-05-01 | 283877.11 | 39 |
| south_picking | 2024-05-01 | 665874.25 | 159 |
| south_picking | 2024-11-01 | 713962.34 | 164 |
| south_picking | 2026-01-01 | 730273.65 | 170 |
| south_picking | 2026-10-01 | 754384.48 | 172 |
| south_shipping | 2023-05-01 | 286394.19 | 71 |
| technology | 2024-04-01 | 397215.38 | 42 |

```sql
select department_id, month_start_date, budget_usd, budgeted_headcount from (select department_id, month_start_date, budget_usd, budgeted_headcount from core_department_budgets order by md5(concat('p2-qa-sample:', concat_ws('|', cast(department_id as varchar), cast(month_start_date as varchar)))), department_id, month_start_date limit 20) as picked order by department_id, month_start_date
```
