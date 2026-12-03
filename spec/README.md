# spec/

The design files every later phase builds from. Each is checked by tests in `tests/spec/`, written before the file (`docs/phases/P1.md`). Why these formats: [ADR-011](../docs/decisions/ADR-011-spec-formats.md). Names and types follow [ADR-007](../docs/decisions/ADR-007-one-schema-layer-prefixes.md).

| File | What it holds | Made in | Gate | Tests |
| --- | --- | --- | --- | --- |
| `scenario.yml` | The story: company, sites, departments, events, benchmarked rates, planted facts | P1-T2 | G1 | `tests/spec/test_scenario.py` |
| `schema.yml` | Every table in the warehouse: sources (and so `raw_` and `stg_`), core and mart | P1-T3 | G2 | `tests/spec/test_schema_spec.py` |
| `glossary.yml` | The metric definitions, each with a worked example | P1-T4 | G3 | `tests/spec/test_glossary.py` |
| `fixtures/glossary/<mart>.csv` | The small hand-made data the worked examples run on | P1-T4 | G3 | `tests/spec/test_glossary.py` |
| `../tableau/sketches/` | The two dashboard sketches, their wireframes and the site colours | P1-T5 | G4 | `tests/spec/test_sketches.py` |
| `../docs/erd.md` | The ERD, written from `schema.yml` by `make erd`; never edited by hand. Nine `erDiagram` blocks (one per subject area, one star per fact) and two flowcharts (the layers, the subject-area map) | P1-T3 | G2 | `tests/spec/test_schema_spec.py` |

Every id and name is snake_case. Dates are written as YAML dates (`2025-03-10`, unquoted).

## `scenario.yml`

```yaml
seed: 20261203                    # the generator's integer seed
company:
  name: Parcelo
  industry: …
  headcount_target: 900           # 800 to 1,000
  founded_date: 2010-03-01        # optional; no hire date is earlier, and HR history goes back to each hire
  start_date: 2023-01-01          # exactly; daily history (shifts, punches, leave, hours) starts here
  end_date: 2026-11-30            # exactly
sites:                            # exactly these four ids
  - {id: head_office, name: …, kind: head_office}
  - {id: north, name: …, kind: fulfilment_centre}
  - {id: south, name: …, kind: fulfilment_centre}
  - {id: support, name: …, kind: support_centre}
departments:                      # a tree; at least one per site; ai_automation at head_office
  - {id: ai_automation, name: …, site: head_office, parent: <department id or null>,
     headcount_start: 0, headcount_end: 24}   # optional plan for the generator: people in post in
                                              # the first and last month; across departments they sum
                                              # to about headcount_target at the end
key_people:                       # optional: people the story names, so a fact can filter on them
  - {id: south_picking_manager, employee_id: 4012, department: south_picking, role: …,
     direct_reports: 40, note: …}  # the generator gives this person this employee id
events:                           # become the company-events table
  - {id: …, date: 2024-06-03, site: north, kind: ai_shift_planner, title: …, description: …}
rates:                            # normal levels the generator aims for, each benchmarked
  - id: …
    area: R1                      # R1 to R5; R1, R3, R4 and R5 each need at least one rate
    description: …
    unit: …                       # free text, e.g. "share of headcount per month"
    applies_to: …                 # who it applies to, e.g. "hourly workers at North and South"
    target: 0.03                  # must lie inside the benchmark range
    benchmark: {low: 0.02, high: 0.04, source: …, url: "https://…", retrieved: 2026-12-03}
planted_facts:                    # the story's checkable numbers, recomputed from the marts at G5
  - id: …
    beat: cost                    # growth, rollout, split, cost, fix or clock_wrinkle; each needs a fact
    statement: …                  # in words, what the number is, so its meaning is fixed at G1
    metric: voluntary_turnover_rate   # a glossary metric id (checked once the glossary exists)
    table: mart_fct_employee_month    # a mart in schema.yml; must equal the metric's table
    unit: percent                 # count, percent, hours, days or usd; must equal the metric's unit
    filters:                      # keys are columns of that mart
      site_id: south              # a value,
      department_id: [a, b]       # a list,
      month_start_date: {from: 2025-01-01, to: 2025-02-01}   # or an inclusive range
    target: 0.06
    tolerance: {abs: 0.01}        # exactly one of abs or rel, above 0
```

The story's five dated beats must be events: `ai_shift_planner` at `north` and `support_copilot` at `support` between 1 May and 31 August 2024; `team_formed` at `head_office` in 2024; `ai_shift_planner` at `south` in June 2025; `time_clock_replacement` at `south` in March 2025.

A comparison (South against North, before against after) is two facts. A number with no public benchmark is a planted fact, labelled in its statement as our assumption, not a rate.

At G5 each rate is compared as its average over the whole history (January 2023 to November 2026) for its `applies_to` group, leaving out the planted facts' departures; a season or a single month may sit outside the range. Each planted fact is computed exactly as its metric, table and filters say.

## `schema.yml`

```yaml
version: 1
requirements:                     # exactly R1 to R5, each a list of core or mart columns
  R1: [core_employees.hire_date, core_employees.exit_date, core_employees.email, …]
subject_areas:                    # the areas core tables fall into, in the order the ERD draws them
  - {id: people, title: People and careers, description: …}
sources:                          # one per file the source systems export
  - name: hr_employees
    system: hr                    # hr, time_clock, leave, finance or operations
    file: hr_employees.csv        # always <name>.csv
    comment: …
    grain: one row per employee
    primary_key: [employee_id]
    columns:                      # with the types they get in staging
      - {name: employee_id, type: INTEGER, comment: …, nullable: false}
      - {name: email, type: VARCHAR, comment: …, pii: contact}
      - {name: manager_employee_id, type: INTEGER, comment: …, references: hr_employees.employee_id, label: manages}   # a source references a source by its name, not stg_…
    flags:                        # optional anomaly flags, added in staging
      - {name: is_missing_clock_out, comment: …, rule: "clock-in with no clock-out the same day"}
tables:                           # core and mart tables
  - name: core_assignments
    layer: core                   # core or mart
    subject_area: people          # core only: organization, people, attendance or leave
    comment: …
    grain: one row per employee per assignment period
    primary_key: [assignment_id]
    history: effective_dated      # core only: none, effective_dated or event
    built_from: [stg_hr_assignments]   # core: stg_ tables; mart: core or other mart tables
    columns:
      - {name: assignment_id, type: INTEGER, comment: …, nullable: false}
      - {name: employee_id, type: INTEGER, comment: …, references: core_employees.employee_id, label: holds}
      - {name: valid_from_date, type: DATE, comment: …, nullable: false}
      - {name: valid_to_date, type: DATE, comment: "… null while current"}
```

- **Derived tables.** Each source becomes `raw_<name>` (every column as `VARCHAR`, as delivered, plus `source_file_name VARCHAR`, `source_row_number INTEGER` and `loaded_at TIMESTAMP_NTZ`) and `stg_<name>` (the declared columns and types, plus the flags as `BOOLEAN`). They are not written out in the file.
- **Types:** `NUMBER(p,s)`, `NUMBER`, `INTEGER`, `FLOAT`, `VARCHAR`, `VARCHAR(n)`, `BOOLEAN`, `DATE`, `TIME` (a time of day), `TIMESTAMP_NTZ`.
- **Names and types agree** (ADR-007), on declared columns: a name ends `_date` exactly when its type is `DATE`, ends `_at` exactly when it is `TIMESTAMP_NTZ` (UTC), ends `_time` exactly when it is `TIME` (a time of day, such as `shift_start_time`), and starts `is_` exactly when it is `BOOLEAN`. A name starting `is_` is always `BOOLEAN`, and the suffix rules don't apply to it (`is_full_time`, `is_after_exit_date`). The `raw_` tables keep the source's names with text types.
- **Table names:** core `core_…` (plural entities, `core_employees`); marts `mart_fct_…` (singular grain, `mart_fct_employee_month`) or `mart_dim_…`.
- **Keys:** `references: <table>.<column>` points at that table's single-column primary key, in the same layer (sources reference sources), with the same type.
- **Relationship labels:** every column with `references` also has `label`, a verb phrase read from the parent side (`hosts`, `employs`, `manages`, `is the from-department of`): the ERD prints it on the line between the two tables, so `core_sites ||--o{ core_departments : "hosts"` reads "a site hosts departments". Without one, the ERD falls back to the column name.
- **Subject areas:** the top-level `subject_areas` list gives each area an `id`, a `title` and a one-sentence `description`, in the order the ERD draws them (that order sets the layout of the subject-area map). Every core table has `subject_area`, one of those ids. The ERD draws a map of the areas (one box per area, one arrow per pair of areas joined by a foreign key) and one diagram per area.
- **History:** `effective_dated` tables have `valid_from_date` (not nullable) and `valid_to_date` (nullable: null means current); `event` tables have a date or timestamp column.
- **Personal data:** a non-boolean column whose name contains `email`, `phone` or `address`, or is `birth_date`, carries `pii` (`contact`, `personal` or `pay`). No mart column is `pii: contact`.
- **Lineage:** every source feeds a core table, and every core table feeds at least one mart.

## `glossary.yml`

```yaml
version: 1
metrics:
  - id: voluntary_turnover_rate
    name: Voluntary turnover rate
    area: R1                      # R1 to R5; at least two metrics per area
    definition: …                 # plain words, what an HR head would mean
    formula: voluntary leavers in the period ÷ average headcount in the period
    table: mart_fct_employee_month    # the mart it is computed from
    grain: …                      # the finest level it is valid at
    filters:                      # a non-empty list of sentences
      - "Employees only; contractors are not in the data."
    unit: percent                 # count, percent, hours, days or usd; a percent is a fraction 0 to 1
    worked_example:
      question: "What was South's voluntary turnover in January 2025?"
      by_hand: "2 resignations ÷ average headcount (10 + 8) / 2 = 9 → 0.2222"
      sql: |
        select … from mart_fct_employee_month where …
      expected: 0.2222            # the SQL's result, rounded to 4 decimals, must equal this
```

The worked example's SQL is exactly one SELECT that returns one number. It runs in a fresh DuckDB database per example, on `fixtures/glossary/`: each `<mart>.csv` is loaded as a table of that name (header row, types detected). Its columns must be columns of that mart in `schema.yml`. Write plain SQL that runs the same on Snowflake and DuckDB.

## `tableau/sketches/`

```yaml
# <slug>.yml, exactly two of them
dashboard: Retention and turnover risk
title: Who is leaving, from where, and what predicts it?   # a question
palette: palette.yml
filters: [date, site, department]          # at least these three
kpi_tiles:                                 # 3 to 5
  - {id: headcount_tile, label: Headcount, metric: headcount}
main_chart: {id: …, kind: line, metrics: [voluntary_turnover_rate], dimensions: [month_start_date, site_id], event_markers: true}
supporting_charts:                         # at most 3
  - {id: …, kind: bar, metrics: […], dimensions: […]}
click_actions:                             # at least 2, between this dashboard's tiles and charts
  - {source: …, targets: [ …, … ], kind: filter}    # filter or highlight
data_as_of: true
metric_tooltips: glossary                  # every metric's tooltip shows its glossary definition
```

- `<slug>.svg`: a wireframe of the layout.
- `palette.yml`: `sites: {head_office: "#RRGGBB", north: …, south: …, support: …}`, a distinct colour per site, used by both dashboards.
- Every tile and chart is a mapping (never a bare name), and its metric is a glossary id; at least one chart per dashboard marks the company events (`event_markers: true`).
- Optional keys, for the P4 build; the tests don't check them:
  - On the dashboard: `headline` (one short line under the title saying what to look at, 12 words or fewer).
  - On a tile: `sparkline: true` (a small trend inside the tile).
  - Chart `kind` values: `line`, `bar`, `heatmap` (one measure over two dimensions, shown as cell shade) and `highlight_table` (a table of cells shaded by one measure, for example two bands).
  - On a chart: `title` (shown above it); `event_ids` (the company events it marks, ids from `scenario.yml`); `bands` (the fixed edges of a dimension Tableau computes from a mart column, `{current_overtime_streak_weeks: ["0", "1-5", "6+"]}`); `chart_filters` (filters fixed on that chart, `{pay_basis: hourly}`); `min_team_size` (the fewest direct reports a manager needs, on average in the period, to appear in a manager chart).
  - On a click action: `fields` (the columns the click passes on, for example `[site_id, month_start_date]`); Tableau must be able to apply each one on the target chart.
  - A dimension that comes from another table says so, for example "week (calendar week of work_date, from mart_dim_date.week_start_date)".
