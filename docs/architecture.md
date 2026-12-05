# Architecture

![System design: what the data team builds once (the data platform, the dashboards and the certified semantic layer) and what happens at every question (the person, their MCP client, the MCP server and the marts)](architecture.png)

The picture has two lanes.

- **Build, once, by the data team.** A fictional company, Parcelo, is generated from a spec and modelled in Snowflake in four layers. Tableau publishes one extract and two dashboards on the marts. A builder reads what a client already has (the warehouse's metadata, the dbt code, the Tableau workbook and an approved glossary) and drafts a semantic layer. The data owner reviews it and certifies each metric, before anyone asks a question.
- **Ask, at every question, by any user.** A person asks their MCP client in plain English. The MCP server on their machine answers from the certified layer only: it compiles the SQL, checks it, runs one read-only SELECT on the marts with the person's own Snowflake sign-in, and returns the number with the SQL that ran. The person asking never certifies anything.

Checks run across both lanes.

Each section below names the component's entities, its decision record and its check. `spec/` and `semantic/hr.semantic.yml` are the source of truth. This page explains them.

## 1. The spec and the generator

**Code:** `spec/`, `packages/hr_datagen`. **Decisions:** [ADR-002](decisions/ADR-002-story-parcelo.md), [ADR-011](decisions/ADR-011-spec-formats.md).

- `spec/schema.yml`: every table, column, type, key, relationship and comment. It drives the generator, the Snowflake DDL, the dbt sources, the ERD and the spec-against-warehouse check.
- `spec/scenario.yml`: Parcelo's sites, departments and size, its events from January 2023 to November 2026, ten rates with benchmark ranges and 21 planted facts, each with a target and a tolerance.
- `spec/glossary.yml`: 23 metrics, each with a plain-words definition, formula, grain, filters, unit and a worked example.
- The generator simulates the company day by day from a fixed seed. The same seed always gives byte-identical files.

**Check:** `make gate-p1` lints the spec; `make gate-p2` rebuilds everything from the seed and compares it with `truth.json`.

## 2. The source files

**Code:** `data/out` (generated, not committed). **Decision:** [ADR-012](decisions/ADR-012-data-pipeline.md).

The generator writes what Parcelo's source systems would export: 14 CSV files from five source systems (HR, time clock, leave, finance and operations), plus `truth.json` with the planted facts. Anomalies are planted on purpose: missing clock-outs, double punches and late arrivals.

**Check:** the 14 invariants (R1 to R5), ported to DuckDB, pass on the files before anything is loaded.

## 3. The Snowflake layers

**Code:** `pipeline/`, `scripts/sf/`, in `TEST_SANDBOX.ASSIGNMENT_ITAY`. **Decisions:** [ADR-003](decisions/ADR-003-dbt-basics.md), [ADR-007](decisions/ADR-007-one-schema-layer-prefixes.md).

One schema holds four layers, marked by prefix.

| Layer | Built by | What it holds |
| --- | --- | --- |
| `raw_` | The loader: files put to an internal stage, then COPY INTO | The source files as delivered, all text, plus load metadata |
| `stg_` | dbt views | Typed and renamed; anomalies flagged, never deleted |
| `core_` | dbt tables | The normalised model: effective-dated assignments, pay history, lifecycle events, clock events, leave requests |
| `mart_` | dbt tables | A star schema for analysis: `mart_fct_employee_month`, `mart_fct_employee_day`, `mart_fct_department_month`, leave and event facts, and `mart_dim_…` dimensions |

Every table and column carries a Snowflake comment generated from the spec. That metadata is what the semantic layer builder reads first.

**Check:** `make dbt-build` runs every model and dbt test; `make check-warehouse` and `make row-counts` compare Snowflake with the spec; `make truth` recomputes the planted facts from the marts.

## 4. The Tableau extract and dashboards

**Code:** `tableau/`, `scripts/tab/`. **Decisions:** [ADR-005](decisions/ADR-005-tableau-sign-in-order.md), [ADR-014](decisions/ADR-014-tableau-data-model.md), [ADR-015](decisions/ADR-015-tableau-built-by-script.md).

- One published extract on the marts, on a relationship tree rooted at `mart_dim_department`.
- One workbook with exactly two dashboards: **Attendance and overtime anomalies** and **Retention and turnover risk**. They are the only published views; the 17 worksheets behind them are hidden.
- Calculated fields are written from the glossary, so Tableau and the semantic layer start from the same definitions.
- A script generates the data source and the workbook from `tableau/workbook.yml` and `tableau/layout.yml`, validates them against Tableau's schema and publishes them. It may touch only the data source, the workbook and the project.

**Check:** `make tableau-check` runs 14 checks on the published workbook and extract; `make tableau-preview` draws the layout. Before the worksheets were hidden, `make tableau-parity` compared 51 views with reference SQL; the result is in the [P4 gate report](phases/P4-gate.md).

## 5. The semantic layer builder

**Code:** `packages/semantic_mcp` (`introspect`, `draft`, `build`, `validate`, `certify`), `semantic/`. **Decisions:** [ADR-004](decisions/ADR-004-semantic-layer-and-mcp.md), [ADR-013](decisions/ADR-013-semantic-layer.md).

**Inputs**, everything a client already has:

1. Warehouse metadata: tables, columns, types, keys and comments from the information schema.
2. The dbt manifest: models, sources, tests, descriptions and lineage.
3. The Tableau workbook: data source fields, calculated fields and the dashboards that use them, read from the workbook file downloaded through Tableau's REST API.
4. The approved glossary.
5. Not built: query history as a usage signal (an optional extra in ADR-001).

**Steps:** introspect, draft, corrections, certify, serve.

- *Introspect:* `make semantic-inputs` writes clean snapshots to `semantic/inputs/`, with no values of private columns.
- *Draft:* `make semantic-build` proposes metrics, dimensions, join paths and grains by fixed rules, with no language model. A flag marks every doubt, such as a dimension outside a metric's glossary grain.
- *Corrections:* a person settles each flag in `semantic/corrections.yml`.
- *Certify:* the data owner marks each metric certified, once, in their own terminal with `make certify`, which writes a hash per metric. An uncertified metric is never served, and neither is one whose definition changed after it was certified.
- *Output:* `semantic/hr.semantic.yml`, the certified layer, with 31 metrics.

Tableau feeds the layer, not the other way round: the assignment calls the extract the single source of truth, and the builder reads the workbook as one more input.

**Check:** `make semantic-live` compiles and runs every metric on Snowflake; `make layer-facts` rebuilds the 21 planted facts from the layer; `make gate-p3` covers both.

## 6. The MCP server

**Code:** `packages/semantic_mcp` (`compiler`, `guard`, `server`, `warehouse`). **Decisions:** [ADR-006](decisions/ADR-006-reviewers-run-the-agent.md), [ADR-013](decisions/ADR-013-semantic-layer.md).

- It runs locally over stdio, started with `uv` from a clone. Each user signs in to Snowflake with their own connection. Nothing is hosted and no credential is stored in the repository.
- The **compiler** turns a metric request into one canonical SELECT from the certified definitions. The same request always gives the same SQL.
- The **guard** parses every statement and allows one SELECT on listed `mart_` tables in the right schema. It refuses writes, other schemas, protected columns and anything it cannot check. Row limits, a statement timeout and a query tag apply to every statement.
- Four tools:
  - `list_metrics`: the certified metrics, with their dimensions and grains.
  - `describe_metric`: one metric in full.
  - `query_metric`: a metric by dimensions, filters and dates.
  - `run_sql`: a guarded read-only SELECT for what the layer cannot express, labelled ad hoc.
- Every answer returns the SQL it ran. Pay metrics hide groups that are too small.

**Check:** `make gate-p3` runs the compiler snapshots, the guardrail tests, the contract tests over stdio and the fresh-clone README test (`make fresh-clone`).

## 7. The client

**Code:** the README quickstart. **Decision:** [ADR-006](decisions/ADR-006-reviewers-run-the-agent.md).

The client is Claude Code or Claude Desktop, with the server added by one line; any other MCP client can start the same server (the README's "Other MCP clients"). A reviewer installs it from a clone and asks questions in plain English. The agent lists the certified metrics, describes the one that fits and queries it, and falls back to ad hoc SQL only when no metric fits.

**Check:** `make fresh-clone` clones the repository, follows the quickstart and gets an answer from Snowflake.

## 8. The checks across it

**Code:** `scripts/gates/`, `evals/`, `.github/`. **Decisions:** [ADR-008](decisions/ADR-008-delivery-process.md), [ADR-009](decisions/ADR-009-evals.md), [ADR-016](decisions/ADR-016-p5-one-scored-run.md).

| Part | Check | Gate |
| --- | --- | --- |
| Spec | Lint: grain, keys, comments, foreign keys | G2 |
| Generator | Determinism and the invariants for R1 to R5 | G5 |
| Warehouse | Information schema against the spec; dbt tests; `truth.json` against the marts | G5 |
| Semantic layer | Coverage; every metric compiles and runs; the 21 planted facts; Tableau fields reproduced | G6 |
| MCP server | Compiler snapshots; guardrails; contract tests over stdio; fresh-clone install | G7 |
| Tableau | Two dashboards on one extract; views against reference SQL | G8 |
| Agent | One scored run of 63 questions: dashboard parity, questions beyond the dashboards, and behaviour | G9, G10 |

- **Gates:** `make gate-p0` to `make gate-p6` run the automated checks and write a gate report. A gate passes when they are green and the hand checks are done.
- **CI:** every pull request runs lint and the tests that need no credentials.
- **Parity:** each dashboard number is compared with reference SQL written without seeing the layer.
- **Evals:** `make eval` sends each question to the agent, compares numbers by code and has a model judge only behaviour. The holdout is hashed before any tuning. The dated report is in `evals/reports/`.

## What is generic and what is demo

| Generic, reusable on any Snowflake schema | Specific to this demo |
| --- | --- |
| `packages/semantic_mcp`: builder, compiler, guard, MCP server and CLI | `packages/hr_datagen`, `spec/`, `pipeline/`, `semantic/hr.semantic.yml`, `tableau/`, `evals/questions/` |
