# semantic-mcp

Drafts a semantic layer from what a client already has, lets a person correct and certify it, and serves only the certified metrics to any agent over MCP.

It reads:

- the warehouse's metadata: tables, columns, types, comments, small category values with their labels, and date ranges (Snowflake);
- dbt's manifest: descriptions, keys from `unique` tests, joins from `relationships` tests, and lineage;
- an approved glossary of metric definitions, each with a worked example (format: `spec/README.md`; this demo's is `spec/glossary.yml`);
- optionally, a vocabulary pack of business synonyms shipped with the package (`hr`);
- optionally, a published Tableau workbook: its fields, calculated fields, worksheets and dashboards (see "Optional: a Tableau workbook" below).

It writes one layer file in format v1 (`semantic/README.md` is the full reference) and a review page for the person who certifies. There is no LLM in the loop: the same inputs give the same draft, byte for byte, and every choice a rule can't settle becomes a flag on the review page.

This repository's own use is in `semantic/`, run through `make semantic-inputs`, `make semantic-build`, `make semantic-tableau` and `make certify`. To run the agent on it, see the quickstart in the [top-level README](../../README.md).

## How it works

```mermaid
flowchart TD
    subgraph external["What the client already has"]
        wh["Snowflake's<br/>information schema"]
        dbt["dbt manifest"]
        tab["Tableau workbook<br/>through its REST API (optional)"]
    end
    subgraph ours["Written by us"]
        gl["Approved glossary"]
        vp["Vocabulary pack"]
        corr["Corrections<br/>(by a person)"]
        cert["Certifications<br/>(by a person, a hash per metric)"]
    end
    wh --> intro["introspect"]
    dbt --> intro
    tab --> intro
    intro --> draft["draft by fixed rules<br/>(no LLM)"]
    gl --> draft
    vp --> draft
    draft --> review["review.md"]
    review -->|correct| corr
    corr -->|rebuild| draft
    review -->|certify| cert
    draft --> layer["the certified layer<br/>(one YAML file)"]
    cert --> layer
    layer --> serve["serve<br/>MCP over stdio"]
    agent["The agent<br/>(any MCP client)"] -->|asks| serve
    serve --> guard["compiler and guard"]
    guard -->|one read-only SELECT| sf[("Snowflake<br/>mart_ tables")]
    sf --> answer["the answer, with its SQL"]
    answer --> agent
```

## Use it on your own warehouse

The package is installed only inside this repository's workspace, so how you run the command depends on where you are:

- **Inside this repository:** `uv run semantic-mcp …`.
- **In a folder of your own:** `uvx --from <clone>/packages/semantic_mcp semantic-mcp …`, with `<clone>` the full path of this repository's clone. Or add the package to your own uv project with `uv add <clone>/packages/semantic_mcp`, then use `uv run semantic-mcp …` there.

The commands below are shown without the `uv run` or `uvx --from …` prefix: put the one for your case in front of each. Run them from the folder that holds your settings folder. `semantic-mcp <command> --help` lists each command's options. The steps are introspect, build, correct, certify and serve.

### 0. Settings

Copy [`semantic/build.yml`](../../semantic/build.yml) into a folder of your own (say `my_layer/`) and change it: the layer's name and description, the database and schema, the table prefixes (`layers`, `fact_prefix`, `dimension_prefix`, `queryable_prefix`), the calendar table, the person column and minimum group size for privacy, and the paths to your glossary and dbt manifest. Paths in it are relative to its own folder; `output` names the layer and review files it writes (below, `hr.semantic.yml` and `review.md`). Add a Snowflake connection entry to your `connections.toml`, as in the quickstart.

### 1. Introspect

Read the warehouse and dbt into committed snapshots (`inputs/warehouse.json` and `inputs/dbt.json`). Run `dbt parse` (or any dbt command that writes `target/manifest.json`) first.

```bash
semantic-mcp introspect dbt --config my_layer/build.yml
semantic-mcp introspect warehouse --config my_layer/build.yml --connection <connection>
```

The warehouse snapshot holds no values of personal, contact or pay columns; the dbt snapshot holds no paths, profile, target or timestamps. Introspection is the only build step that reaches the warehouse: `build` runs from the snapshots, so CI can run it. `validate --live` and `serve` reach the warehouse too, to run SQL.

### 2. Build

Draft the layer from the snapshots, the glossary and the vocabulary packs, then apply corrections and certifications.

```bash
semantic-mcp build --config my_layer/build.yml
semantic-mcp validate --layer my_layer/hr.semantic.yml --live --connection <connection>
```

`build` writes the layer and `review.md`: for each metric its glossary definition, its computation, the SQL of its worked example, that example's result on the glossary's fixture, its flags and its sources; then every protected column and every dimension. `--check` exits 1 if either file would change; `--no-corrections` shows the draft alone. `validate --live` compiles and runs every metric on Snowflake; `validate --fixture DIR` runs the worked examples on CSV files.

To see the SQL the server would run for one request:

```bash
semantic-mcp compile --layer my_layer/hr.semantic.yml --metric headcount --by site --from 2025-01-01 --to 2025-03-31
```

### Optional: a Tableau workbook

If the client's dashboards are a published Tableau workbook, the layer can map its calculated fields and prove it reproduces their numbers. Each calculated field's formula starts with a line that says what it is: `// glossary: <metric id>`, `// band: <mart column>` or `// helper: <purpose>`.

```bash
semantic-mcp introspect tableau --config my_layer/build.yml --workbook "<workbook>" --env-file <env file>
semantic-mcp build --config my_layer/build.yml
semantic-mcp validate --layer my_layer/hr.semantic.yml --tableau --config my_layer/build.yml --tableau-input my_layer/inputs/tableau.json --env-file <env file> --connection <connection>
```

- **`introspect tableau`** downloads the workbook and its published data source, without extracts, into a temporary folder that it deletes after the run. It writes `inputs/tableau.json` (the path `inputs.tableau` names in `build.yml`): the data source's fields and the mart columns they read, the parameters, the calculated fields with their kind, the worksheets with their fields and filters, and the dashboards. The file holds no server, site, token or connection details. `--project` picks the project when two workbooks share a name.
- **`build`** then maps each glossary field to its metric's `sources.tableau` and each band field to its dimension's, and lists the helper fields on the review page. A field whose glossary id is unknown, or whose formula reads other columns than its metric, is flagged.
- **`validate --tableau`** first builds the draft without corrections and fails on any Tableau flag that no correction resolves. A metric's Tableau flag is resolved only by the correction that removes it, and only if that correction's reason contains the phrase `Tableau field "<caption>"`: the words in any case, the field's caption exactly, in double quotes (for example `Tableau field "Headcount": …`). A note about a field that no metric or dimension carries is resolved by any correction whose reason contains that phrase. Then it reads each worksheet that shows a mapped field through Tableau's REST API, in the dashboards' default state and with the date range set to January to March 2025. Every row the view shows must equal the layer's number for the same group. It prints `ok <field> <worksheet>: N rows` or `fail …`, then `fields: N ok of M`.

Both Tableau commands read four keys from the env file, and nothing else: `TABLEAU_SERVER_URL`, `TABLEAU_SITE_CONTENT_URL`, `TABLEAU_PAT_NAME` and `TABLEAU_PAT_SECRET` (a personal access token). They never print them. Each run signs in once and signs out at the end. A second sign-in with the same token ends the first session, so run one Tableau command at a time.

In this repository, `make semantic-tableau` runs all three steps (with `build --check` in place of `build`), reading the main checkout's `.env`.

### 3. Correct

Read `review.md` against the glossary. Each change goes in `corrections.yml` with its reason, then rebuild:

```yaml
version: 1
corrections:
  - target: metrics.department_month_count
    drop: true
    reason: 'Not certified by Itay: a technical row count; HR never asks for it.'
  - target: metrics.promotions.filters
    set:
      - event_type = 'promotion'
      - event_date >= CAST('2023-01-01' AS DATE)
    reason: Lifecycle history before 2023 holds only people still employed in 2023, so all-time counts
      would understate those years; every other fact starts on 1 January 2023.
  - target: metrics.promotions.time.first
    set: 2023-01-01
    reason: The metric's data starts on 1 January 2023, after the filter above.
```

These three are from this repository's `semantic/corrections.yml`. A target is a dotted path into the draft, as deep as it needs to go: `metrics.<id>`, `metrics.<id>.<field>`, `metrics.promotions.time.first`, and the same for `dimensions`. Each entry has its `reason` and exactly one of `set`, `drop: true` or `add` (which appends to a list, such as `metrics` or `dimensions`). The build applies the corrections in order and refuses a stale one: a target that no longer exists, or a `set` equal to what the draft already says. So the corrections file always shows exactly what the person changed, and why.

### 4. Certify

A person certifies each metric, in a terminal, then rebuilds so the certifications reach the layer:

```bash
semantic-mcp certify --layer my_layer/hr.semantic.yml --certifications my_layer/certifications.yml
semantic-mcp build --config my_layer/build.yml
```

`certify` refuses to run without a terminal, so no script or agent can certify. It shows each metric as the review page does and asks y or n (`--metric ID` asks about one). Each certification stores who (git's `user.name`), when, and a hash of everything that makes the metric's number: its computation and unit, the columns and joins its dimensions resolve to, the privacy class of every column it reads, the calendar, the minimum group size, and the compiled SQL of its worked example. Descriptions and synonyms are left out, so wording can change without re-certifying. `validate --certified` lists the metrics whose hash matches.

### 5. Serve

```bash
semantic-mcp serve --layer my_layer/hr.semantic.yml --connection <connection>
```

The server speaks MCP over stdio, so any MCP client can start it (the quickstart shows Claude Code and Claude Desktop). Run the client from a folder outside your repository, so the agent answers from the server rather than from your files. `--duckdb DIR` (repeatable) serves from CSV files instead of Snowflake, for tests.

Four tools, all read-only:

| Tool | What it does |
| --- | --- |
| `list_metrics` | The certified metrics, with their dimensions, time grains, time range and `data_through`. |
| `describe_metric` | One certified metric in full: definition, formula, filters, dimensions with their values, who certified it and when. |
| `query_metric` | One metric request (dimensions, filters, dates, grain), compiled with privacy on, checked and run. Returns the SQL that ran, the rows, and notes: the filters applied, the periods covered, `data_through`, and rows hidden for privacy. |
| `run_sql` | One guarded SELECT over the `mart_` tables, for questions no metric answers. Labelled "ad hoc: not a certified metric". |

A metric is served only while its stored hash matches the layer. Every statement, compiled or typed by the agent, goes through the guard (`guard.py`), and only the SQL the guard regenerates runs. The session sets a query tag (`semantic_mcp`), a 60-second statement timeout, one statement per call and Monday weeks, and the server refuses a session that lands outside the layer's database and schema. Results over 1,000 rows are refused. The server stores no credentials: it signs in through the user's own connection entry.

## Known limits

- **The drafting rules fit this glossary.** They were developed against this demo's glossary, with its wording, and won't fit every glossary. For example, a metric counted at one point in time is drafted as a snapshot only when its definition uses wording the rules know ("last day of the month", "end of the month", "at month end", or the last month of a period). Other snapshot wording drafts a plain sum over the period, and a person has to correct it.
- **Dimensions outside a glossary grain are settled by people.** The draft offers each metric every dimension its table can reach, and flags the ones the glossary's grain doesn't name. Whether such a dimension stays is a human correction, made before certifying.
- **`run_sql` refuses a protected column by name, in any table.** So department-month `pay_cost_usd` in `mart_fct_department_month`, which is organisational finance, is refused there because the same name is a pay column in `mart_fct_employee_month`. Use the certified metric instead (`pay_cost_usd`). The guard fails closed on purpose.
- **Department pay is shown for every department, however small.** Department-month pay cost (`pay_cost_usd`) and budget variance (`budget_variance_usd`) count as organisational finance (ADR-013), so the minimum group size doesn't apply to them. A department-month with few people shows their pay cost, as the dashboards do; with one person, it is that person's pay.
- **Overlapping groups can narrow down one person's pay change.** Person-level pay metrics hide every group of fewer than 5 people, but comparing two overlapping groups (a site with and without one department, say) can still single out one person's change. This is a limit of any minimum group size; only stronger methods, such as added noise, would close it.
- **An expired Snowflake session isn't reopened.** If the session expires while the server runs, restart the server (in Claude Code, `/mcp`, then reconnect) and sign in again. Tracked in #102.
- **Text values can't contain quotes, backslashes or control characters.** A filter value with a quote or a backslash is refused. A control character (a newline or a tab) isn't refused yet: it is written as Snowflake's escape, which DuckDB reads as two characters, so the same value means something else on each. It can't inject SQL, and no value in this demo's data has one. Refusing it too is #92.
- **Snowflake only, for now.** The SQL is portable (it also runs on DuckDB in the tests), but introspection and the live connection are written for Snowflake.
