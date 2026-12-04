# core_department_budgets

Monthly people budget per department from finance: planned pay cost and planned headcount.

Shown: 20 of 642 rows, picked by a seeded hash of the primary key (department_id, month_start_date). Columns in spec order. Contact details are the generator's fictional ones.

| department_id | month_start_date | budget_usd | budgeted_headcount |
| --- | --- | --- | --- |
| ai_automation | 2025-07-01 | 93259.45 | 16 |
| customer_support | 2023-07-01 | 431181.71 | 111 |
| executive | 2024-10-01 | 122314.03 | 6 |
| north_picking | 2023-10-01 | 641477.47 | 160 |
| north_picking | 2024-03-01 | 654353.58 | 162 |
| north_picking | 2024-04-01 | 656826.14 | 163 |
| north_picking | 2025-12-01 | 785493.01 | 176 |
| north_receiving | 2023-10-01 | 330814.03 | 83 |
| north_receiving | 2024-12-01 | 358032.11 | 86 |
| north_shipping | 2025-04-01 | 324807.01 | 78 |
| operations | 2024-07-01 | 77076.12 | 13 |
| people | 2025-12-01 | 113551.94 | 18 |
| people | 2026-02-01 | 95172.33 | 18 |
| sales | 2024-04-01 | 222912.28 | 36 |
| sales | 2026-10-01 | 281949.93 | 40 |
| south_picking | 2026-10-01 | 768448.13 | 172 |
| south_receiving | 2024-01-01 | 324829.56 | 80 |
| south_receiving | 2024-10-01 | 336075.92 | 81 |
| south_shipping | 2025-01-01 | 325197.19 | 75 |
| technology | 2025-08-01 | 426205.64 | 42 |

```sql
select department_id, month_start_date, budget_usd, budgeted_headcount from (select department_id, month_start_date, budget_usd, budgeted_headcount from core_department_budgets order by md5(concat('p2-qa-sample:core_department_budgets:', concat_ws('|', cast(department_id as varchar), cast(month_start_date as varchar)))), department_id, month_start_date limit 20) as picked order by department_id, month_start_date
```
