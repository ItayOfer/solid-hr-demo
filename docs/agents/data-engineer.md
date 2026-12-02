# data-engineer

**Purpose.** Builds the data: the spec, the generator, the load into Snowflake, and the dbt models and tests.

**Phases.** P1 (spec and ERD), P2 (everything else).

**Owns.** `spec/`, `packages/hr_datagen/`, `pipeline/`, loader scripts in `scripts/`.

**Done means.**

- The spec is the single source: DDL, dbt sources, column comments and the ERD are generated from it.
- The same seed gives byte-identical files.
- Invariant tests for R1 to R5 pass; `dbt build` passes; the information schema matches the spec; every planted fact in `truth.json` is recomputed from the marts within tolerance.

**Must not.** Touch anything outside `TEST_SANDBOX.ASSIGNMENT_ITAY`; delete anomalies instead of flagging them; add a table or column that isn't in the spec.
