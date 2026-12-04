# semantic-mcp

Drafts a semantic layer from what a client already has, lets a person correct and certify it, and serves only the certified metrics to any agent over MCP.

It reads:

- the warehouse's metadata: tables, columns, types, comments, small category values with their labels, and date ranges (Snowflake);
- dbt's manifest: descriptions, keys from `unique` tests, joins from `relationships` tests, and lineage;
- an approved glossary of metric definitions, each with a worked example (format: `spec/README.md`; this demo's is `spec/glossary.yml`);
- optionally, a vocabulary pack of business synonyms shipped with the package (`hr`).

It writes one layer file in format v1 (`semantic/README.md` is the full reference) and a review page for the person who certifies. There is no LLM in the loop: the same inputs give the same draft, byte for byte, and every choice a rule can't settle becomes a flag on the review page.

This repository's own use is in `semantic/`, run through `make semantic-inputs`, `make semantic-build` and `make certify`. To run the agent on it, see the quickstart in the [top-level README](../../README.md).

## Use it on your own warehouse

All commands run from the folder that holds your settings, through `uv run semantic-mcp …`. `semantic-mcp <command> --help` lists each command's options. The steps are introspect, build, correct, certify and serve.

### 0. Settings

Copy [`semantic/build.yml`](../../semantic/build.yml) into a folder of your own (say `semantic/`) and change it: the layer's name and description, the database and schema, the table prefixes (`layers`, `fact_prefix`, `dimension_prefix`, `queryable_prefix`), the calendar table, the person column and minimum group size for privacy, and the paths to your glossary and dbt manifest. Paths in it are relative to its own folder. Add a Snowflake connection entry to `~/.snowflake/connections.toml`, as in the quickstart.

### 1. Introspect

Read the warehouse and dbt into committed snapshots (`inputs/warehouse.json` and `inputs/dbt.json`). Run `dbt parse` (or any dbt command that writes `target/manifest.json`) first.

```bash
uv run semantic-mcp introspect dbt --config semantic/build.yml
uv run semantic-mcp introspect warehouse --config semantic/build.yml --connection <connection>
```

The warehouse snapshot holds no values of personal, contact or pay columns; the dbt snapshot holds no paths, profile, target or timestamps. Introspection is the only step that reaches the warehouse; everything after it runs from the snapshots, so CI can run it.

### 2. Build

Draft the layer from the snapshots, the glossary and the vocabulary packs, then apply corrections and certifications.

```bash
uv run semantic-mcp build --config semantic/build.yml
uv run semantic-mcp validate --layer semantic/hr.semantic.yml --live --connection <connection>
```

`build` writes the layer and `review.md`: for each metric its glossary definition, its computation, the SQL of its worked example, that example's result on the glossary's fixture, its flags and its sources; then every protected column and every dimension. `--check` exits 1 if either file would change; `--no-corrections` shows the draft alone. `validate --live` compiles and runs every metric on Snowflake; `validate --fixture DIR` runs the worked examples on CSV files.

To see the SQL the server would run for one request:

```bash
uv run semantic-mcp compile --layer semantic/hr.semantic.yml --metric headcount --by site --from 2025-01-01 --to 2025-03-31
```

### 3. Correct

Read `review.md` against the glossary. Each change goes in `corrections.yml` with its reason, then rebuild:

```yaml
version: 1
corrections:
  - target: metrics.headcount.snapshot
    set: last_period
    reason: Headcount over several months is the last month's number (glossary).
  - target: metrics.sum_unpaid_leave_days
    drop: true
    reason: Not a number HR asks for.
```

A target is `metrics.<id>.<field>`, `dimensions.<id>.<field>`, `metrics.<id>` or `dimensions.<id>` (with `set` or `drop: true`), or `metrics` or `dimensions` (with `add`). The build applies the corrections in order and refuses a stale one: a target that no longer exists, or a `set` equal to what the draft already says. So the corrections file always shows exactly what the person changed, and why.

### 4. Certify

A person certifies each metric, in a terminal, then rebuilds so the certifications reach the layer:

```bash
uv run semantic-mcp certify --layer semantic/hr.semantic.yml --certifications semantic/certifications.yml
uv run semantic-mcp build --config semantic/build.yml
```

`certify` refuses to run without a terminal, so no script or agent can certify. It shows each metric as the review page does and asks y or n (`--metric ID` asks about one). Each certification stores who (git's `user.name`), when, and a hash of everything that makes the metric's number: its computation and unit, the columns and joins its dimensions resolve to, the privacy class of every column it reads, the calendar, the minimum group size, and the compiled SQL of its worked example. Descriptions and synonyms are left out, so wording can change without re-certifying. `validate --certified` lists the metrics whose hash matches.

### 5. Serve

```bash
uv run semantic-mcp serve --layer semantic/hr.semantic.yml --connection <connection>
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
- **Overlapping groups can narrow down one person's pay change.** Pay metrics hide every group of fewer than 5 people, but comparing two overlapping groups (a site with and without one department, say) can still single out one person's change. This is a limit of any minimum group size; only stronger methods, such as added noise, would close it.
- **An expired Snowflake session isn't reopened.** If the session expires while the server runs, restart the server (in Claude Code, `/mcp`, then reconnect) and sign in again. Tracked in #102.
- **Text values can't contain quotes, backslashes or control characters.** A filter value with a quote or a backslash is refused. A control character (a newline or a tab) isn't refused yet: it is written as Snowflake's escape, which DuckDB reads as two characters, so the same value means something else on each. It can't inject SQL, and no value in this demo's data has one. Refusing it too is #92.
- **Snowflake only, for now.** The SQL is portable (it also runs on DuckDB in the tests), but introspection and the live connection are written for Snowflake.
