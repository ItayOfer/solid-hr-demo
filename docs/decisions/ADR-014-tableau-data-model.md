# ADR-014 Tableau: one extract, one workbook, filters that keep the glossary exact

- **Status:** Accepted, 2026-12-04; amended by [ADR-015](ADR-015-tableau-built-by-script.md): the build is by script, not by hand
- **Date:** 2026-12-04
- **Decided by:** Itay
- **Serves:** A2.1, A2.2, A2.3; groundwork for A3.2 (the agent and the dashboards give the same number)
- **Note:** Edited for submission under ADR-018: wording only. Since P6-T4 (#113) the worksheets are hidden and only the two dashboards are published views; the rest of the decision is unchanged.

## Context

The assignment asks for one optimised, stored extract as the single source of truth, and exactly two interactive dashboards. Our dashboards read three facts at different grains under one set of date, site and department filters: employee-month, employee-day and department-month. The glossary fixes how a date range selects rows. Months count when their start lies in the range, days when their date does, and a week counts when its Monday does. The agent (P3) follows the same rules, and it must give the same numbers as the dashboards.

What we found on 4 December:
- Tableau's multi-fact models ("shared dimensions") are documented for Desktop and Public only, and this project works in Tableau Cloud without Desktop.
- Every fact row's `site_id` equals its department's site, and no fact row lacks a department (checked in Snowflake).
- Tableau's REST API returns only a dashboard's first sheet as data.
- The Metadata API needs Data Management on Tableau Cloud.

## Options

1. **Multi-fact model with shared date, site and department tables.** Native filters everywhere. But it isn't documented for the browser, and a shared date filter cuts the edge weeks of the weekly absence rate.
2. **A department-month spine as the root,** with every fact related to it. Native filters, built in the browser. But the same edge-week cut, so the absence tile disagrees with the agent under a date filter.
3. **A tree rooted at the department table, with the date range as two month parameters.** Site and department are native filters through the root. The date range is two parameters, and each worksheet has one filter that applies the glossary's rule for its own fact. Exact under any filter, and built in the browser. Costs one extra filter per worksheet and two date controls instead of one.
4. **A data source per fact.** Breaks "one extract".

## Decision

Option 3:

- **One published data source,** "Parcelo HR marts", stored as an extract. Its logical tables form a tree rooted at `mart_dim_department`:
  - `mart_fct_employee_month`, `mart_fct_employee_day` and `mart_fct_department_month`, each on `department_id`;
  - `mart_dim_date` under the day fact, on `work_date = calendar_date`, for `week_start_date`.

  Columns no worksheet, calculation, filter, control, action or relationship uses are hidden before the extract is made, so the extract leaves them out.
- **What "optimised" means here:** the extract holds only the five marts the dashboards read and only their used columns, stored as one table per logical table. Tableau's engine reads it locally and joins only the tables a view needs, and the calculations run on it at query time.
- **Every visible field is renamed to its mart column name.** Where a name repeats, the first table in the order above keeps it bare and the others become `<column> (<table>)`.
- **One workbook,** "Parcelo HR dashboards", in the project "Parcelo HR", with exactly two dashboards. Its worksheets are named by the sketch ids. Until P6-T4 each one was also a view of its own, so parity could read its data through the REST API; since P6-T4 (#113) they are hidden and only the two dashboards are views. Sheet tabs are hidden.
- **Calculated fields and parameters live in the workbook.** Every formula starts with one line that says what it is: `// glossary: <id>`, `// band: <mart column>` or `// helper: <purpose>`.
- **Filters:**
  - **Site and department** are dashboard filters on the root's `site_id` and `department_id`. The sketches' chart filters sit on each fact's own `site_id` or `pay_basis`, because Tableau keeps one filter per field per worksheet.
  - **The date range** is the parameters `date_from` and `date_to`, month starts defaulting to January 2023 and November 2026. One `// helper: date range` filter per worksheet applies the glossary's rule for its grain:
    - months whose start lies from `date_from` to `date_to`;
    - days from `date_from` to the last day of `date_to`'s month;
    - weeks whose Monday lies in that same span.

    P3's semantic layer reads the same defaults as its range, agreed with the P3 lead on 4 December.
  - **The dashboards open** on the whole history.
- **The checks read the workbook and the data source by downloading their files through the REST API.** They don't use the Metadata API. Views are read in three states: the default, the site on South, and South from January to March 2025 (parameter values through the REST API).

**Accepted knowingly at the go:**
- The date range is two month controls ("From month", "To month"), not one date filter.
- The metric formulas live in the workbook, not in the data source.

The full contract is in `docs/phases/P4.md` and `tableau/README.md`.

## Why

- **Exactness first.** Under any date range, each tile and chart counts the same rows as the glossary and the agent, including the Monday rule for weeks.
- **It builds in the browser.** Relationship trees, parameters, extracts and filters are all available in Tableau Cloud's browser editor.
- **It keeps the mart names**, so the semantic layer builder (P3-T9) can map every field.

## At scale

- A conformed date dimension and a multi-fact model, built in Tableau Desktop by the client's BI team.
- Extract refreshes on a schedule after each load, under a service account.
- Published calculations certified in the data source rather than the workbook.

## With more time

- A dashboard extension or a shared date table for a single native date control.
- The workbook generated from `tableau/workbook.yml` and published through the API, rather than built by hand.

## Result

Published on Tableau Cloud 2026.3.4, in the project "Parcelo HR":
- the data source "Parcelo HR marts", an extract (content URL `ParceloHRmarts`), with Itay's Snowflake token embedded by him;
- the workbook "Parcelo HR dashboards", holding the dashboards "Attendance and overtime anomalies" and "Retention and turnover risk" and the 17 worksheets named in `tableau/workbook.yml`.

What changed from this ADR in the build:
- **The build itself.** The dashboards were generated by script, not built by hand (ADR-015).
- **The extract's refresh time** (check 5) is read from the extract's own refresh record in the downloaded data source: the latest successful `refresh-event`, else `update-time`. The REST record's `updated_at` also moves on a republish or a connection edit, and the site's job list can't name the data source. P4.md's "When a criterion can't pass" had planned the job history for this case. It now names the extract's record instead.
- **Unchanged.** The data model (the tree rooted at `mart_dim_department`), the field names, the formulas, the parameters, the filters and the worksheet names are as decided here.
- **Evidence.** `make tableau-check` gives `checks: 14 ok of 14`, and `make tableau-parity` gives `views: 51 ok of 51`.
