# ADR-013 The semantic layer: format, builder, certification, compiler, server and guardrails

- **Status:** Accepted, 2026-12-04
- **Date:** 2026-12-04
- **Decided by:** Itay
- **Serves:** A3.1; groundwork for A3.2, A3.3 and D3 (gates G6 and G7)
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

ADR-004 chose our own semantic layer system: a builder drafts definitions from what a client already has, a human certifies them, and an MCP server serves only certified ones. P3 builds it. Before the tests can be written, these must be fixed: the layer's format, how the builder drafts, how certification is enforced, what SQL the compiler writes, and what the server refuses. The package must be generic for any Snowflake schema, simple enough for a home assignment, and good enough that every number it serves can be proved.

## Options

1. **Format: dbt's MetricFlow semantic models.** A known standard, but it ties the layer to dbt's engine and its adapters, and our two-step weekly absence rates need workarounds.
2. **Format: Snowflake semantic views with Cortex Analyst.** Native to Snowflake, but it hides the semantic layer, the part worth showing, and ties the agent to one vendor (rejected in ADR-004).
3. **Format: our own small YAML, validated in code.** Covers exactly the metric kinds our glossary has, is easy to read and review, and can be exported to other formats later.
4. **Drafting by an LLM.** Closer to how commercial semantic layer products draft, but the draft changes from run to run, and it needs an API key now.
5. **Drafting by fixed rules, with flags.** The same inputs always give the same draft, it needs no key, and whatever a rule can't decide is put in front of the human.

## Decision

Options 3 and 5. The parts:

1. **Format.** `semantic/hr.semantic.yml`, version 1, documented field by field in `semantic/README.md` and validated with pydantic: tables, joins, dimensions (each with one join path per fact, `via`), metrics and their certification.
2. **Builder.** It reads four inputs, saved as committed snapshots in `semantic/inputs/`: the warehouse's information schema, the dbt manifest, the glossary and, once the dashboards exist, the Tableau workbook. It never reads `spec/schema.yml` or `spec/scenario.yml`. It drafts by fixed rules, flags what it can't decide, and writes a review page, `semantic/review.md`. An optional vocabulary pack shipped with the package (`hr`) adds business synonyms.
3. **Human in the loop.**
   - Itay's corrections live in `semantic/corrections.yml`, each with a reason.
   - His certifications live in `semantic/certifications.yml`, written only by `make certify`, which refuses to run without a terminal. Only Itay certifies (AGENTS.md).
   - A certification stores a hash of everything that makes the metric's number:
     - its computation fields and unit;
     - the columns and join paths of its dimensions;
     - the privacy class of each column it reads;
     - the calendar settings and the minimum group size;
     - the compiled SQL of its example request.
   - Descriptions and synonyms are left out, so P5 can tune wording without re-certifying.
   - The server serves a metric only while its hash matches.
4. **Compiler.**
   - **Metric kinds:** an expression of aggregates (ratios as numerator ÷ `nullif(denominator, 0)`), a snapshot (the last period of each time bucket), and a two-step average over entity-periods.
   - **Time:** weeks come from the calendar table, as the glossary says.
   - **Output:** the same request gives the same SQL, in sqlglot's canonical Snowflake form. It runs on Snowflake and, for tests, on DuckDB.
5. **Server.**
   - **MCP over stdio,** with the official Python SDK, and four tools: list metrics, describe a metric, query a metric, and a guarded read-only SQL fallback labelled ad hoc.
   - **Every answer returns** the SQL that ran, the filters applied, the periods covered and the date the data runs to.
   - **Its instructions tell the agent:** use certified metrics first, show the SQL, ask or state an assumption when a question is vague, and decline individual pay and contact details.
6. **Guardrails, in code, because the role can write** (ADR-010).
   - **Parsing:** sqlglot parses the statement, and only the regenerated SQL runs. Allowed: one SELECT on `mart_` tables in the layer's database and schema, with no table functions, stages, `system$`, identity or user-defined function calls.
   - **Protected columns:** personal and contact columns are refused everywhere; pay columns are refused in the fallback.
   - **Pay metrics** can't be grouped or filtered by a person, and any result row covering fewer than 5 people is hidden.
   - **Limits:** results over 1,000 rows are refused; a 60-second statement timeout.
   - **Session:** `QUERY_TAG = 'semantic_mcp'`, `WEEK_START = 1` and `MULTI_STATEMENT_COUNT = 1` on every session.
   - **Privacy calls:**
     - `mart_fct_lifecycle_event.pay_change_pct` counts as pay;
     - department-month pay (`pay_cost_usd`, `budget_variance_usd` in `mart_fct_department_month`) is organisational finance, not personal.
7. **No `.mcp.json` at the repo root.** A project server would put the layer into the build sessions and into the eval-author, which must never see it (ADR-009). The README sets the server up per client from a folder outside the clone, in about three commands (ADR-006): at most 4 command lines.

## Why

- **Every number can be traced:** to certified SQL, to the person who certified it, and to the inputs it was drafted from.
- **The builder is reproducible and honest about what it doesn't know:** the review page counts the corrections it needed.
- **The guardrails don't depend on the client** granting a read-only role.
- **The package stays generic:** nothing in it names Parcelo except the optional `hr` vocabulary pack.

## Known limits

- A one-person department-month shows that person's pay cost, as the dashboards do.
- The rules are tuned to the input types this warehouse has. Other clients' dbt projects may need more rules, and their flags will show where.
- The hash doesn't cover the warehouse data itself; every answer states its `data_through` date instead.

## At scale

- **Drafting:** an LLM-assisted draft reviewed against the same oracle, and query history as a usage signal to rank and name metrics.
- **Review:** certification owners per metric, with change detection that re-opens a certification when the dbt model or the Tableau field changes.
- **Interchange:** exporting the certified layer to dbt's MetricFlow, Snowflake semantic views or the Open Semantic Interchange format, so other tools can read it.
- **Deployment:** a hosted server inside the client's VPC, with per-user sign-in.

## With more time

Claude drafting descriptions and synonyms, scored against the human corrections; and a comparison with Tableau's own MCP server on the same questions (the stretch).
