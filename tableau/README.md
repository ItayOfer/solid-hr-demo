# Tableau

The Tableau layer of Parcelo's demo: one published extract on the marts, and exactly two dashboards, built by hand in Tableau Cloud (P4, gate G8). The design is ADR-014. The phase spec is `docs/phases/P4.md`.

| Path | What | Written by |
| --- | --- | --- |
| `sketches/` | The two dashboards as approved at G4, and one colour per site | P1 |
| `workbook.yml` | Everything built in Tableau: the data source, parameters, calculated fields, worksheets, dashboards, actions, colours and tooltips | P4-T2 |
| `guide/` | The click-by-click build guide, in five parts, ending with "Check your work" | P4-T2 |
| `parity/checks.yml` | Reference SQL for every worksheet, written from the glossary | P4-T1 |
| `../scripts/tab/reference.py` | Renders the reference SQL for a state, and prints a check's rows | P4-T1 |
| `parity/export/` | Each view's data in the default state, read through the REST API | `make tableau-parity` (P4-T4) |
| `screenshots/` | Both dashboards, rendered through the REST API | `make tableau-screenshots` (P4-T4) |

## Names

| What | Name |
| --- | --- |
| Project | `Parcelo HR` |
| Published data source (extract) | `Parcelo HR marts` |
| Workbook | `Parcelo HR dashboards` |
| Dashboards | `Attendance and overtime anomalies`, `Retention and turnover risk` |
| Worksheets on the attendance dashboard | `overtime_tile`, `late_tile`, `missing_tile`, `budget_tile`, `absence_tile`, `absence_sparkline`, `overtime_by_month_site`, `overtime_heatmap`, `missing_clock_outs_by_week_site`, `data_as_of` |
| Worksheets on the retention dashboard | `headcount_tile`, `turnover_tile`, `exits_tile`, `hires_tile`, `turnover_by_month_site`, `risk_matrix`, `turnover_by_manager`, `data_as_of` |

## Rules for everything built

- **Every visible field carries its mart column name, in lower case.** The data source adds its tables in one order: `mart_dim_department`, `mart_fct_employee_month`, `mart_fct_employee_day`, `mart_fct_department_month`, `mart_dim_date`. Where a column name occurs in more than one of them, the first keeps the bare name and the others are renamed `<column> (<table>)`, for example `site_id (mart_fct_employee_day)`. No aliases.
- **Every calculated field's formula starts with one line that says what it is:**
  - `// glossary: <id>`: a metric from `spec/glossary.yml`. Its caption is the metric's `name`. It reads only mart columns and no other calculated field.
  - `// band: <mart column>`: one of the risk matrix's two band fields.
  - `// helper: <purpose>`: the purpose is `date range`, `min_team_size` or `data as of`.
- **One worksheet per KPI tile,** showing one number.
- **Filters.**
  - Site and department are dashboard filters on `mart_dim_department.site_id` and `mart_dim_department.department_id`.
  - The date range is two parameters, `date_from` and `date_to`. Their controls are titled "From month" and "To month", and they default to the whole history, January 2023 to November 2026.
  - Each worksheet has one `// helper: date range` filter for its grain: months by their start, days by their date, weeks by their Monday.
  - The sketches' `chart_filters` sit on the worksheet's own fact column.
  - `turnover_by_manager` also has `min_team_size`.
  - No other filter.
- **Worksheets stay published as views,** so the REST API can read their data, and sheet tabs are hidden.

## `workbook.yml`

The format is in `docs/phases/P4.md`, section "`tableau/workbook.yml` (format version 1)". `tests/tableau/test_p4_workbook_spec.py` checks it against the sketches, the glossary, the scenario's events and ADR-014. `make tableau-check` checks the published workbook against it.

## Parity

`parity/checks.yml` holds one check per worksheet: its glossary metric, its unit, its columns and a portable SELECT on the marts. `scripts/tab/reference.py` fills its placeholders from one of three states:

| State | Site | Months |
| --- | --- | --- |
| `all` | all | January 2023 to November 2026 (the dashboards' default) |
| `south` | South | January 2023 to November 2026 |
| `south_q1_2025` | South | January to March 2025 |

`uv run python scripts/tab/reference.py --print <worksheet> --state <state>` prints a check's rows from Snowflake, read-only.

`make tableau-parity` runs each check in the three states:
- it reads the view's data through the REST API, with the site as a view filter and the months as parameter values;
- it runs the SQL on Snowflake;
- it compares them, row by row.

Columns match by name, rows match by their dimension values, and numbers match within the unit's tolerance:

| Unit | Tolerance |
| --- | --- |
| count | exact |
| percent (a fraction) | 0.0001 |
| hours, days, usd | 0.01 |
| date | exact |

The full rules are in `docs/phases/P4.md`, section "Reference SQL and parity". `tests/tableau/test_p4_reference.py` runs every query on the G3 fixture and checks the tiles against the glossary's worked examples and `hr_datagen.truth`.

## Signing in to Tableau

The scripts in `scripts/tab/` read `TABLEAU_SERVER_URL`, `TABLEAU_SITE_CONTENT_URL`, `TABLEAU_PAT_NAME` and `TABLEAU_PAT_SECRET` from the main checkout's `.env` (N4). They never print them. They only read from Tableau: they list, download, read view data and render images. Only Itay creates or changes anything in Tableau.
