# ADR-004 Our own semantic layer, drafted from the warehouse, dbt code and Tableau, served over MCP

- **Status:** Accepted, 2026-12-02
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** A3.1, A3.2, A3.3
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

The agent must answer questions on the dashboards' metrics exactly, and handle questions beyond them. A trustworthy agent needs a semantic layer built from what a client already has (BI tools, query logs, warehouse metadata, transformation code, documentation) and served to AI agents, including over MCP.

## Options

1. **Agent on raw SQL** with the schema in its prompt. Fast to build; answers drift from the dashboards' definitions.
2. **Snowflake Cortex Analyst** with a hand-written semantic model. Native, but hides the semantic layer, the part worth showing, and ties the agent to one vendor.
3. **Tableau's own MCP server** on the published extract. Matches Tableau by construction; limited to what the extract holds.
4. **Our own semantic layer system:** a builder drafts definitions from warehouse metadata, dbt code, the Tableau workbook and the approved glossary; a human certifies; an MCP server serves only certified definitions.

## Decision

Option 4. Tableau feeds the semantic layer, not the other way round: the assignment calls the Tableau extract "the single source of truth", and a client's BI tool already holds its metric definitions, so it is an input to the layer. Tableau's calculated fields are written from the glossary approved at G3, the builder maps each one to SQL on the marts and flags disagreements, and parity evals prove the agent and the dashboards agree. Option 3 is a stretch comparison on the same questions.

## Why

It shows the capability an HR analytics product needs: answers from governed, certified definitions rather than raw tables. Every answer is traceable to certified SQL, it works with any MCP client, and the package is reusable on any Snowflake schema.

## At scale

Many BI tools and teams with conflicting definitions, change detection when the warehouse or dashboards change, certification workflows with owners per metric, and accuracy monitoring in production.

## With more time

Query-history signals for usage-weighted drafting, and synonyms learned from real user questions.
