# ADR-007 One schema, layers marked by prefixes, and naming conventions

- **Status:** Accepted, 2026-12-02
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** A1.1
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

The assignment gives one database and one schema, `TEST_SANDBOX.ASSIGNMENT_ITAY`. A layered model usually uses separate schemas per layer, and we likely can't create schemas or roles elsewhere.

## Options

1. **Separate schemas per layer.** Clean, but outside the space we were given, and may not be allowed.
2. **One schema, layer prefixes.** Stays inside the client's space; the ERD doesn't need schemas.

## Decision

Option 2, with these conventions:

- Layer prefixes: `raw_`, `stg_`, `core_`, `mart_`. Inside marts, `mart_fct_…` for facts and `mart_dim_…` for dimensions.
- snake_case everywhere; table names plural for entities in `core_` (`core_employees`), singular grain in fact names (`mart_fct_employee_month`).
- Keys: `<entity>_id` surrogate keys; foreign keys named after the referenced key.
- Dates and times: `_date` for dates, `_at` for timestamps (UTC), `_local_at` where local time matters.
- Flags: `is_…`, booleans only.
- A comment on every table and column, generated from the spec.
- Temporary or probe objects start `zz_` and are dropped by the code that created them.

## Why

Staying inside the space a client gave you reads well, and consistent names make the warehouse self-describing for the builder.

## At scale

Separate schemas or databases per layer and environment, with roles per layer.
