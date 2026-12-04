# core_department_budgets

Monthly people budget per department from finance: planned pay cost and planned headcount.

Shown: 20 of 642 rows, picked by a seeded hash of the primary key (department_id, month_start_date). Columns in spec order. Contact details are the generator's fictional ones.

| department_id | month_start_date | budget_usd | budgeted_headcount |
| --- | --- | --- | --- |
| ai_automation | 2025-07-01 | 101202.21 | 16 |
| customer_support | 2023-07-01 | 425920.56 | 111 |
| executive | 2024-10-01 | 120895.16 | 6 |
| north_picking | 2023-10-01 | 625392.73 | 160 |
| north_picking | 2024-03-01 | 651128.72 | 162 |
| north_picking | 2024-04-01 | 655181.25 | 163 |
| north_picking | 2025-12-01 | 790968.30 | 176 |
| north_receiving | 2023-10-01 | 324420.22 | 83 |
| north_receiving | 2024-12-01 | 366731.32 | 86 |
| north_shipping | 2025-04-01 | 323624.96 | 78 |
| operations | 2024-07-01 | 89547.70 | 13 |
| people | 2025-12-01 | 104484.54 | 18 |
| people | 2026-02-01 | 95926.68 | 18 |
| sales | 2024-04-01 | 224709.88 | 36 |
| sales | 2026-10-01 | 267053.65 | 40 |
| south_picking | 2026-10-01 | 758554.63 | 172 |
| south_receiving | 2024-01-01 | 319317.36 | 80 |
| south_receiving | 2024-10-01 | 340931.84 | 81 |
| south_shipping | 2025-01-01 | 327592.18 | 75 |
| technology | 2025-08-01 | 441418.98 | 42 |

```sql
select department_id, month_start_date, budget_usd, budgeted_headcount from (select department_id, month_start_date, budget_usd, budgeted_headcount from core_department_budgets order by md5(concat('p2-qa-sample:core_department_budgets:', concat_ws('|', cast(department_id as varchar), cast(month_start_date as varchar)))), department_id, month_start_date limit 20) as picked order by department_id, month_start_date
```
