# The semantic layer: format v1

The semantic layer says what each business number means and how to compute it from the marts. The builder (`packages/semantic_mcp`) drafts it from what the client already has. Itay corrects the draft and certifies each metric, and the MCP server serves only certified metrics. Decisions: [ADR-013](../docs/decisions/ADR-013-semantic-layer.md). Phase spec: [P3](../docs/phases/P3.md).

## Files

```mermaid
flowchart LR
    inputs["inputs/*.json<br/>snapshots"] --> build(["make semantic-build"])
    yml["build.yml<br/>(and the glossary it names)"] --> build
    corr["corrections.yml<br/>(a person)"] --> build
    build --> layer["hr.semantic.yml"]
    build --> review["review.md"]
    review -->|"make certify<br/>(a person, in a terminal)"| cert["certifications.yml"]
    cert -->|next build| build
```

| File | Written by | What it holds |
| --- | --- | --- |
| `build.yml` | the semantic-engineer (P3-T5) | The builder's settings: database, schema, queryable prefix, input paths, glossary path, vocabulary packs, privacy, output paths |
| `inputs/warehouse.json` | `make semantic-inputs` | The information schema: objects, columns, types, comments; small category values with labels; first and last dates |
| `inputs/dbt.json` | `make semantic-inputs` | From dbt's manifest: models, descriptions, columns, tests, lineage. No paths, profile, target or timestamps |
| `inputs/tableau.json` | `make semantic-tableau` | From the published workbook: fields, calculated fields, worksheets, filters, dashboards. No server, site, token or connection details |
| `corrections.yml` | Itay (P3-T8, P3-T9) | His corrections to the draft, each with a reason |
| `certifications.yml` | only `make certify`, run by Itay in a terminal | One certification per metric |
| `hr.semantic.yml` | `make semantic-build` | The draft, plus corrections, plus certifications: the layer the server serves |
| `review.md` | `make semantic-build` | The page Itay certifies from |

The builder never reads `spec/schema.yml` or `spec/scenario.yml`: a real client has no such files. Only the tests and the gate scripts read them.

## The layer (`hr.semantic.yml`)

All names are lower case. Dates are `YYYY-MM-DD`.

**Order.** `load` accepts lists and keys in any order. `dump` sorts lists of objects: tables and metrics by `name` or `id`, joins by `from`, and so on. Lists of text (`synonyms`, `filters`, `primary_key`, `dimensions`) and `columns` keep their order. The file is written by `semantic_mcp.layer.dump`, so the same layer always gives the same bytes.

```yaml
version: 1
name: parcelo_hr
description: One paragraph on what the layer covers.
warehouse:
  database: TEST_SANDBOX
  schema: ASSIGNMENT_ITAY
  queryable_prefix: mart_            # the server reads only these tables
  calendar: {table: mart_dim_date, date: calendar_date, week_start: week_start_date}
  data_through: 2026-11-30           # the last date of data in the marts
privacy:
  person_column: employee_id         # the column that identifies a person on a fact table
  min_group_size: 5                  # pay metrics hide any result row covering fewer people
tables: [...]
joins: [...]
dimensions: [...]
metrics: [...]
```

### `tables[]`

| Field | Meaning |
| --- | --- |
| `name` | The table's name. |
| `layer` | `core` or `mart`. Only `mart` tables whose names start with `queryable_prefix` can be read. |
| `description` | The table's comment. |
| `primary_key` | The key columns. |
| `built_from` | For a mart: the core tables and marts it is built from (dbt lineage). |
| `feeds` | For a core table: the marts built from it. |
| `columns[]` | `name`, `type`, `description`, and `privacy` (`none`, `personal`, `contact` or `pay`). `personal` and `contact` columns are never readable; `pay` columns are readable only through a certified metric. |
| `notes` | Optional text for the agent, such as "no fact joins to this table; read it through the fallback". |

### `joins[]`

Each join is `{from: <table>.<column>, to: <table>.<column>}`: many rows to one, where `to` is the other table's whole primary key. Joins come from dbt's `relationships` tests.

### `dimensions[]`

| Field | Meaning |
| --- | --- |
| `id`, `name`, `description` | What the dimension is. |
| `synonyms` | Other words a person may use for it. At least one. |
| `kind` | `category` (`eq`, `in`, `not_in`) or `number` (also `between`, `gte`, `lte`). A value is written as its column's type: text in quotes, numbers bare. |
| `via` | One path per fact table that has the dimension: either `{column: <fact column>}`, or `{column: <fact column>, attribute: <dim table>.<column>}`, reached through the join from that fact column. |
| `values` | For a category with 50 values or fewer: `[{value, label}]`, the labels from the dimension table (`south` → "South fulfilment centre"). |

| `sources` | Optional: `{tableau: [...]}`, the Tableau calculated fields mapped to it (a band, for example). |

A dimension's path never ends at a `personal`, `contact` or `pay` column.

### `metrics[]`

| Field | Meaning |
| --- | --- |
| `id`, `name`, `description` | What the number means, in the glossary's words. |
| `area` | `R1` to `R5`, the assignment's data areas. |
| `unit` | `count`, `percent` (a fraction from 0 to 1), `hours`, `days` or `usd`. |
| `synonyms` | Other words for it. At least one. |
| `table` | The one mart it reads. |
| `time` | `{column, grain, first, last}`: its time column (such as `month_start_date`, `event_date` or `work_date`), the grain of that column (`month` or `day`), and its first and last period in the data. |
| `expression` | One SQL expression of aggregates over the table's columns. |
| `numerator`, `denominator` | For a ratio, instead of `expression`. The result is `numerator / nullif(denominator, 0)`. |
| `snapshot` | Optional: `last_period` (see "Snapshots"). |
| `per` | Optional: `{entity: <column>, period: week}` (see "Two-step metrics"). |
| `filters` | SQL predicates over the table's columns, always applied. |
| `dimensions` | The dimension ids it may be grouped or filtered by. |
| `example` | `{request, expected}`: the glossary's worked example as a request, and its expected value on the glossary fixture. |
| `origin` | `glossary`, `warehouse` or `tableau`: where the definition came from. |
| `sources` | `{glossary, dbt, tableau, columns}`: the glossary id, the dbt model, the Tableau calculated fields mapped to it, and the columns it reads. |
| `flags` | The builder's notes for the reviewer: each a sentence on something it couldn't decide. Empty when nothing is open. |
| `certified` | `{by, on, hash}` from `certifications.yml`, or null. |

A metric that reads a `pay` column is a **pay metric**.

## Requests

A request asks for one metric. `semantic_mcp.compiler.compile` takes it as a mapping (a dict, as loaded from YAML or JSON):

```yaml
metric: voluntary_turnover_rate
group_by: [site]                     # dimension ids; the output columns follow this order
filters:
  - {dimension: site, op: in, values: [north, south]}
  - {dimension: months_since_last_promotion, op: gte, values: [24]}
time_from: 2025-01-01                # optional
time_to: 2025-03-31                  # optional
time_grain: month                    # optional: day, week, month, quarter or year
```

- **Ops:** `eq` and `gte`/`lte` take one value, `between` takes two, `in` and `not_in` take one or more. `between`, `gte` and `lte` need a `number` dimension.
- `not_in` keeps rows where the dimension is empty: 'everyone not managed by 1' includes the people with no manager.
- **Values:** a category filter value must be one of the dimension's `values` when the layer lists them. Otherwise the request is refused with `unknown value '<v>' for <dimension>; did you mean '<closest value or label>'?`.
- **Allowed dimensions:** every dimension in `group_by` and `filters` must be in the metric's `dimensions`.
- **Allowed grains:** `day` only for a metric whose time grain is `day`; `week` only for a `day` metric or a `per` week metric; `month`, `quarter` and `year` for any.
- **Range:** `time_from` must not be after `time_to`.

## How the compiler reads a request

- **Time range.** It picks the periods the rows belong to.
  - A metric whose time grain is `month` takes the months whose start lies between `time_from` and `time_to`.
  - A `day` metric takes the dates between them.
  - A `per` week metric takes the weeks whose Monday (the calendar's `week_start`) lies between them. Weeks at the edges of the data are partial: 1 January 2023 is a Sunday.
  - No range means all data.
- **Time grain.** It groups by the period, output as `period`: the date the period starts.
  - `day` is the time column itself.
  - `week` is the calendar's `week_start`, joined on the calendar's `date`.
  - `month`, `quarter` and `year` are `date_trunc` of the time column (of the week's Monday for a `per` week metric).
- **Snapshots.** A `last_period` metric is evaluated on one period per output time bucket: the last period of the bucket, after clamping the range to the metric's `time.last`. The last period is taken over the whole range, not per group, so a group with no rows in it gets no value. A count over a period with no matching rows is 0.
- **Two-step metrics.** A `per` metric first evaluates `expression` per entity, per period and per requested dimension, then averages it: the share of person-weeks with an absence, for example.
- **Dimensions.** Each is reached by its `via` path for the metric's table: the fact column itself, or the attribute through the join.
- **Output.** One row per group, with lower-case column names:
  - the `group_by` dimension ids;
  - `period`, if there is a time grain;
  - `value`;
  - `numerator` and `denominator`, for a ratio;
  - `group_size`, for a pay metric: the distinct people in the row.

  Counts are coalesced to 0. Rows are ordered by the `group_by` columns, then `period`.
- **Privacy.** `compile(layer, request, enforce_privacy=True)` is the default, and the server always uses it.
  - A pay metric can't group or filter by a dimension whose path ends at `privacy.person_column`: `compile` raises `PrivacyRefused`, a subclass of `RequestError`, and the server reports it as `refused:`.
  - Every row of a pay metric, a whole total included, needs `count(distinct <person_column>) >= min_group_size` over the rows the metric reads after its filters, or it is left out (`having`). A pay metric's filters leave out rows with no pay value (the average pay change has `pay_change_pct is not null`, as the glossary leaves hires and exits out), so the group counts only people whose pay is in the number.
  - The server adds a note when a pay metric's rows may be hidden: a sentence with the words "hidden" and "privacy".
  - The fixture checks, the review page and the planted-fact check call it with `enforce_privacy=False`, because they check the computation, not what is served.
- **Determinism and form.**
  - The same request gives the same SQL, byte for byte. The order of `filters` doesn't matter; the order of `group_by` does.
  - The SQL is sqlglot's canonical Snowflake form: `sqlglot.parse_one(sql, read="snowflake").sql(dialect="snowflake")` returns it unchanged. The guard regenerates the same way, so the SQL a tool returns is the SQL that ran.
  - Table names are unqualified; the session's database and schema are the layer's.
  - It is one SELECT that reads only queryable tables and the calendar, and it runs on Snowflake and on DuckDB.

Two requests are **the same** when their metric, their resolved filters (the column or attribute each dimension resolves to, the op and the values) and their resolved periods are the same; their text may differ.

## Corrections (`corrections.yml`)

```yaml
version: 1
corrections:
  - target: metrics.headcount.snapshot
    set: last_period
    reason: Headcount over several months is the last month's number (glossary).
  - target: metrics.employee_month_count
    drop: true
    reason: 'Not certified by Itay: a technical row count; headcount is the HR number.'
  - target: dimensions
    add: {id: shift_planning_method, name: Shift planning method, ...}
    reason: ...
```

- **Fields:** each entry has a `target` (a dotted path: `metrics.<id>.<field>`, `dimensions.<id>.<field>`, `metrics.<id>`, `dimensions.<id>`, or `metrics` or `dimensions` to add), exactly one of `set`, `drop: true` or `add`, and a `reason`.
- **Order:** the build applies the corrections in order.
- **Refusals:** the build refuses a stale correction: one whose target doesn't exist in the draft, or whose `set` equals what the draft already says.

## Tableau fields (`inputs/tableau.json`)

When a published Tableau workbook is an input, each calculated field's formula starts with a line that says what it is:

- `// glossary: <id>`: written from one glossary metric. The build adds its caption to that metric's `sources.tableau`. An unknown glossary id, or a formula that reads other columns than the metric, is flagged.
- `// band: <column>`: a band of that column. The build adds it to the `sources.tableau` of the dimension whose path is that column.
- `// helper: <purpose>`: neither, for example the date range. It is listed on the review page and mapped to nothing.

A Tableau flag is resolved only by the correction that removes it, and only if that correction's `reason` contains `Tableau field "<caption>"` (the caption exactly, in double quotes). A blanket `flags` correction with another reason doesn't resolve it. A note about a field that no metric or dimension carries, such as an unknown glossary id, is resolved by any correction whose reason contains that phrase. `make semantic-tableau` then checks that every view showing a glossary field equals the layer's number for the same group (`packages/semantic_mcp/README.md`).

## Certifications (`certifications.yml`)

```yaml
version: 1
certifications:
  headcount: {by: Itay Ofer, on: 2026-12-04, hash: "sha256:..."}
```

- **Who writes it:** only `make certify`, run by Itay in his own terminal. Agents never edit it (AGENTS.md).
- **What the hash covers** (`semantic_mcp.layer.metric_hash`): everything that makes the metric's number:
  - `table`, `time`, `expression` or `numerator` and `denominator`, `snapshot`, `per`, `filters` and `unit`;
  - for each of its dimensions, the resolved path for its table;
  - the `privacy` of each column it reads;
  - the warehouse's `calendar`, and `privacy.min_group_size`;
  - the compiled SQL of its `example` request.
- **What it leaves out:** names, descriptions, synonyms, flags and sources, so wording can be tuned without re-certifying.
- **Serving:** the server serves a metric only while its stored hash equals the hash of the layer it loaded.

## The review page (`review.md`)

For each metric:
- its glossary definition;
- its computation;
- the SQL for its worked example;
- the example's result on the glossary fixture against the expected value;
- its flags and its sources;
- whether it is certified.

Then a table of every column whose privacy isn't `none`, a table of dimensions with their synonyms, and the number of corrections the draft needed.
