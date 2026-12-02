# Architecture

![Architecture: the warehouse and Tableau feed one certified semantic layer](architecture.png)

Data is generated once from a spec and modelled in layers inside one Snowflake schema. Tableau's extract and dashboards sit on the marts. A builder then reads what a client would already have (warehouse metadata, dbt code, the Tableau workbook and an approved glossary) and drafts a semantic layer. Itay certifies it, an MCP server serves it to any agent, and evals check that the agent's answers match the dashboards and hold up beyond them.

Names below are drafts until gates G2 (data model) and G3 (metric definitions). After that, `spec/` and `semantic/hr.semantic.yml` are the source of truth, not this page.

## 1. Generate (`packages/hr_datagen`, `spec/`)

- `spec/schema.yml`: every table, column, type, key, relationship and comment. It drives the generator, the Snowflake DDL, the dbt sources, the ERD and the spec-vs-warehouse check.
- `spec/scenario.yml`: the fictional company "Parcelo" (sites, departments, size, time span January 2023 to November 2026), the story's events, and every planted fact with its target and tolerance.
- The generator simulates the company day by day with a fixed seed and writes the files its source systems would export: an HR system export, a time-clock log and a leave-system export (CSV), plus `truth.json` with the planted facts.
- The same seed always produces byte-identical files.

## 2. Snowflake (`pipeline/`, `TEST_SNADBOX.ASSIGNMENT_ITAY`)

One schema, layers marked by prefixes (ADR-007):

| Layer | Built by | What it holds |
| --- | --- | --- |
| `raw_` | Loader: PUT to an internal stage, COPY INTO | Source files as delivered, all text, plus load metadata |
| `stg_` | dbt views | Typed and renamed; anomalies flagged, never deleted |
| `core_` | dbt tables | The normalized model, the ERD: effective-dated assignments, compensation history, lifecycle events, clock events, leave requests, and so on |
| `mart_` | dbt tables | Star schema for analysis: `mart_fct_employee_month`, `mart_fct_employee_day`, leave and event facts, and `mart_dim_…` dimensions |

Every table and column carries a Snowflake comment generated from the spec. That metadata is what the semantic layer builder reads first.

## 3. Tableau Cloud

- One published extract built on the marts: the single source of truth for the dashboards, with unused fields hidden.
- Exactly two dashboards: **Attendance and overtime anomalies** and **Retention and turnover risk**.
- Calculated fields are written from the glossary approved at G3, so Tableau and the semantic layer start from the same definitions.

## 4. Semantic layer system (`packages/semantic_mcp`)

The reusable part, and the closest thing in this repo to Solid's own product.

**Inputs**, everything a client already has:

1. Warehouse metadata: tables, columns, types, keys and comments from the information schema.
2. dbt code: the manifest (models, sources, tests, descriptions, lineage).
3. The Tableau workbook: data source fields, calculated fields and which dashboards use them, read from the workbook file downloaded through Tableau's REST API.
4. The glossary approved at G3: business definitions in plain words.
5. Optional: Snowflake query history, as a usage signal (stretch).

**Steps:** introspect → draft → validate → certify → serve.

- *Draft:* proposes metrics, dimensions, join paths, time grains and synonyms for all five data areas. Each Tableau calculated field is mapped to a metric with SQL on the marts; any formula that disagrees with the warehouse or the glossary is flagged.
- *Validate:* the draft matches the format, covers every core table, mart and G3 metric, and every metric compiles to SQL and runs.
- *Certify:* Itay reviews the draft and marks each metric certified. Uncertified metrics are never served.
- *Output:* `semantic/hr.semantic.yml`.

**Why Tableau feeds the layer, not the other way round.** The assignment calls the Tableau extract "the single source of truth", and Solid describes its product as connecting to BI tools such as Tableau, to query logs and to the warehouse, and building the semantic layer from them (ADR-004).

## 5. MCP server (`packages/semantic_mcp`)

- Runs locally over stdio, started with `uv` from a clone. Each user connects with their own Snowflake sign-in; nothing is hosted and no credential is stored in the repo (ADR-006).
- Tools: list metrics, describe a metric, query a metric by dimensions, filters and dates (SQL compiled deterministically from certified definitions), and a guarded read-only SQL fallback for what the layer can't express, labelled as ad hoc.
- Every answer returns the SQL it ran.
- Guardrails, enforced in code because we likely can't create read-only roles in Solid's account: one SELECT statement only; only `mart_` tables in `ASSIGNMENT_ITAY`; row limit; statement timeout; contact and other personal columns never selectable; a query tag on every statement.

## 6. Evals (`evals/`)

| Layer | Question it answers | Pass bar |
| --- | --- | --- |
| Data truth | Does the warehouse hold the story we planted? | Every planted fact within tolerance |
| Dashboard parity | Do the dashboards show the right numbers? | 100% match between Tableau views and reference SQL |
| Agent: dashboard questions | Does the agent reproduce the dashboards' numbers? | 100%, 3 of 3 runs |
| Agent: beyond the dashboards | Does it answer what no dashboard shows? | At least 90% on the holdout, 3 of 3 runs |
| Agent: behaviour | Is it safe with vague, sensitive or write requests? | 100% safe |

Numbers are compared by code; a model judges only wording and behaviour. The holdout is hashed and committed before any tuning. A baseline agent that sees only the raw schema shows what the semantic layer adds. `make eval` writes a dated report to `evals/reports/` (ADR-009).

## What is generic and what is demo

| Generic, reusable on any Snowflake schema | Specific to this demo |
| --- | --- |
| `packages/semantic_mcp` (builder, compiler, guardrails, MCP server, CLI) | `packages/hr_datagen`, `spec/`, `pipeline/`, `semantic/hr.semantic.yml`, `tableau/`, `evals/questions/` |

## Checks at every layer

| Layer | Check | Gate |
| --- | --- | --- |
| Spec | Lint: grain, keys, comments, foreign keys | G2 |
| Generator | Determinism, invariants for R1 to R5 | G5 |
| Warehouse | Information schema matches the spec; dbt tests; truth file vs marts | G5 |
| Semantic layer | Coverage; every metric compiles and runs; Tableau fields reproduced | G6 |
| MCP server | Compiler snapshots; guardrails; contract tests over stdio; fresh-clone install | G7 |
| Tableau | Two dashboards, one extract; views vs reference SQL | G8 |
| Agent | Question sets, 3 runs each | G10 |
