# ADR-003 dbt for transformations, basics only

- **Status:** Accepted, 2026-12-02
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** A1.1, A1.2
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

Raw files must become typed staging tables, a normalized core model and analysis marts, with tests. Itay knows ETL into Snowflake well but is new to dbt.

## Options

1. **Plain SQL scripts** run in order by Python. Familiar; no lineage, docs or tests for free.
2. **dbt Core, basics only:** models as SELECT statements, sources, schema tests, descriptions. Lineage, docs and tests come with it.
3. **dbt with advanced features** (macros, packages, snapshots, incremental models). More power, more to learn and explain.

## Decision

dbt Core with the basics: sources, models (`stg_` views, `core_` and `mart_` tables), generic and a few singular tests, and descriptions that become Snowflake comments. No snapshots: history is generated as effective-dated rows. At most one small package (`dbt_utils`) if a test needs it.

## Why

It is the "T" of ELT and close to the ETL work Itay knows: each model is a SELECT, dbt runs them in dependency order and tests them. Its manifest is also an input to the semantic layer builder, since transformation code is part of what a client already has.

## At scale

Incremental models, snapshots for slowly changing sources, CI that builds only changed models, and freshness checks.

## With more time

dbt docs published as a site, and contracts on the mart models.
