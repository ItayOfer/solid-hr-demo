# Architecture

![System design: the data team and an HR user; the repository, Snowflake, Tableau Cloud and the user's machine; each component with its technology, and how they connect](architecture.png)

*Grey: built once, by the data team. Pink: one question, at run time. The data team certifies the layer; the HR user only asks.*

## 1. Context

Parcelo is a fictional company of about 900 people. Its HR data is generated, modelled in Snowflake and shown in two Tableau dashboards. An AI agent answers questions about it in plain English, from a semantic layer of certified metrics, and returns the SQL behind every number.

- **Build, once, by the data team:** the data platform, the dashboards and the semantic layer. The data owner certifies each metric before anyone asks.
- **Ask, at every question, by any user:** the person asks their MCP client; the MCP server on their machine answers from the certified layer only. The person asking never certifies anything.

**Constraints:** one Snowflake schema, `TEST_SANDBOX.ASSIGNMENT_ITAY`; Tableau Cloud; any MCP client. Nothing is hosted, and no credential is stored in the repository.

## 2. Building blocks

| Block | Responsibility | Technology | Code | Decisions |
| --- | --- | --- | --- | --- |
| Spec | The single source: every table and column, the story and its planted facts, a glossary of 23 metrics | YAML in the repository | `spec/` | [ADR-011](decisions/ADR-011-spec-formats.md) |
| Data generator | Simulates Parcelo day by day from one seed; writes 14 CSV files from five source systems | Python | `packages/hr_datagen` | [ADR-002](decisions/ADR-002-story-parcelo.md), [ADR-012](decisions/ADR-012-data-pipeline.md) |
| Loader | Stages the files and copies them into `raw_` | Python, Snowflake COPY INTO | `scripts/sf/` | [ADR-012](decisions/ADR-012-data-pipeline.md) |
| Warehouse | Four layers in one schema: `raw_` → `stg_` → `core_` → `mart_` | Snowflake, dbt | `pipeline/` | [ADR-003](decisions/ADR-003-dbt-basics.md), [ADR-007](decisions/ADR-007-one-schema-layer-prefixes.md) |
| BI | One published extract of five marts and two dashboards, the only published views; generated and published by script | Tableau Cloud | `tableau/`, `scripts/tab/` | [ADR-014](decisions/ADR-014-tableau-data-model.md), [ADR-015](decisions/ADR-015-tableau-built-by-script.md) |
| Layer builder | Drafts metrics, dimensions, joins and grains by fixed rules, with no language model | Python CLI | `packages/semantic_mcp` | [ADR-004](decisions/ADR-004-semantic-layer-and-mcp.md), [ADR-013](decisions/ADR-013-semantic-layer.md) |
| Certified layer | 31 metrics, each certified by the data owner and locked by a hash | YAML in the repository | `semantic/` | [ADR-013](decisions/ADR-013-semantic-layer.md) |
| MCP server | Compiles a metric request to SQL, guards it, runs it, returns the number with the SQL; four tools | Python, MCP over stdio, on the user's machine | `packages/semantic_mcp` | [ADR-006](decisions/ADR-006-reviewers-run-the-agent.md), [ADR-013](decisions/ADR-013-semantic-layer.md) |
| MCP client | The user's agent | Claude Code, Claude Desktop or any MCP client | [README quickstart](../README.md#quickstart-ask-the-agent-yourself) | [ADR-006](decisions/ADR-006-reviewers-run-the-agent.md) |

## 3. Runtime: one question

1. The person asks their MCP client a question in plain English.
2. The client calls the server's tools: `list_metrics`, `describe_metric`, then `query_metric` with dimensions, filters and dates. When no metric fits, `run_sql` sends one guarded SELECT, labelled ad hoc.
3. The server compiles the request into one canonical SELECT from the certified definition (the same request always gives the same SQL) and the guard checks it.
4. The server runs it on the `mart_` tables with the person's own Snowflake sign-in, tagged `semantic_mcp`.
5. The answer returns the number and the SQL that ran.

## 4. Build: the certified layer

| Step | What happens | Command |
| --- | --- | --- |
| Introspect | Reads warehouse metadata and the dbt manifest, and separately the Tableau workbook, into clean snapshots with no values of private columns | `make semantic-inputs`; the workbook with `semantic-mcp introspect tableau` |
| Draft | Proposes metrics from the snapshots and the glossary, by fixed rules; a flag marks every doubt | `make semantic-build` |
| Correct | The data owner settles each flag in `semantic/corrections.yml` | by hand |
| Certify | The data owner certifies each metric, once, in their own terminal; a hash is written per metric | `make certify` |
| Serve | The server serves only certified metrics whose definition is unchanged since certification | `semantic-mcp serve` |

Tableau feeds the layer, not the other way round: the assignment calls the extract the single source of truth, and its calculated fields are written from the same glossary. Query history as a usage signal is not built (an optional extra in [ADR-001](decisions/ADR-001-scope.md)).

## 5. Data model

| Layer | Built by | Holds |
| --- | --- | --- |
| `raw_` | The loader | The 14 source files as delivered, all text, plus load metadata |
| `stg_` | dbt views | Typed and renamed; anomalies flagged, never deleted |
| `core_` | dbt tables | The normalised model: effective-dated assignments, pay history, lifecycle events, clock events, leave requests |
| `mart_` | dbt tables | A star schema: five facts (`mart_fct_employee_month`, `mart_fct_employee_day`, `mart_fct_department_month`, leave and lifecycle events) and eight dimensions |

Every table and column carries a comment generated from the spec; that metadata is what the layer builder reads first. The full ERD is in [erd.md](erd.md).

## 6. Deployment

| Where | What runs there | Sign-in |
| --- | --- | --- |
| The data team's machine | The generator, the loader, dbt, the layer builder, the Tableau build script | Snowflake through a named connection; a Tableau token in a git-ignored `.env` |
| Snowflake | The four layers in `TEST_SANDBOX.ASSIGNMENT_ITAY` | - |
| Tableau Cloud | One project: the extract and the workbook with the two dashboards | The extract's own Snowflake connection |
| Each user's machine | The MCP client and the MCP server, started from a clone with `uv` | The user's own Snowflake connection |

## 7. Cross-cutting concerns

**Security and privacy.** The server's code (its guard and its layer loader) refuses: a metric that isn't certified or changed since; anything but one read-only SELECT; tables outside `mart_` in the assignment's schema; personal and contact columns; one person's pay (pay groups under 5 people are hidden); results over 1,000 rows and statements over 60 seconds.

**Quality.** Each part has its check, and each phase ends at a gate (`make gate-pN`: automated rows, then hand checks).

| Part | Check | Gate |
| --- | --- | --- |
| Spec | Lint: grain, keys, comments, foreign keys | G2 |
| Generator | Determinism; the invariants for R1 to R5 | G5 |
| Warehouse | Information schema against the spec; dbt tests; the planted facts from the marts | G5 |
| Semantic layer | Every metric compiles and runs; the 21 planted facts; Tableau fields reproduced | G6 |
| MCP server | Compiler snapshots, guardrails, contract tests over stdio, a fresh-clone install | G7 |
| Tableau | Two dashboards on one extract; every view against reference SQL, at G8 | G8 |
| Agent | One scored run of 63 questions: dashboard parity, questions beyond the dashboards, and behaviour; numbers compared by code | G9, G10 |

CI runs lint and every test that needs no credentials on each pull request.

**Determinism.** The same seed gives byte-identical files; the same metric request gives the same SQL.

## 8. Decisions

Every real choice has a decision record in [decisions](decisions/). The key ones, grouped by part, are in [How it was built](how-it-was-built.md#key-decisions).

## 9. Generic and demo-specific

| Generic, reusable on any Snowflake schema | Specific to this demo |
| --- | --- |
| `packages/semantic_mcp`: builder, compiler, guard, MCP server and CLI | `packages/hr_datagen`, `spec/`, `pipeline/`, `semantic/hr.semantic.yml`, `tableau/`, `evals/questions/` |
