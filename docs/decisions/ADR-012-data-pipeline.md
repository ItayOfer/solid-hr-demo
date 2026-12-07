# ADR-012 The data pipeline: generated files, full reloads, dbt built from the spec

- **Status:** Accepted, 2026-12-03
- **Date:** 2026-12-03
- **Decided by:** Itay
- **Serves:** R1–R5, A1.1, A1.2 (gate G5)
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

P2 turns the approved design (`spec/scenario.yml`, `spec/schema.yml`, `spec/glossary.yml`) into data in `TEST_SANDBOX.ASSIGNMENT_ITAY`: a generator writes the files Parcelo's source systems would export, a loader puts them into `raw_` tables, and dbt builds `stg_`, `core_` and `mart_` (ADR-003, ADR-007). The planted facts and several rates have narrow tolerances (P1 handoff). dbt must sign in without a phone prompt and without a credential in any file (ADR-010). Every choice below must keep the warehouse matching the spec exactly, comments included.

## Options

1. **Generate:** draw every event at random from the rates and hope the narrow bands land; or plant the rates and facts by quota, so each lands on its target by design, and have the generator check itself.
2. **Load:** load only new rows each run (incremental); or reload everything each run from the files.
3. **dbt's YAML (descriptions and tests):** write it by hand; or generate it from `spec/schema.yml`, like the ERD.
4. **dbt's sign-in:** a second copy of the token in `.env`; a key pair, which needs a statement on Itay's user; or read the named connection `solid_hr` and pass it to dbt in memory.

## Decision

- **Files.** `uv run python -m hr_datagen.generate` writes the 14 CSV files the spec lists, plus `truth.json`, to the git-ignored `data/out/`. They are never committed: the seed in `spec/scenario.yml` recreates them byte for byte. Contact details are fictional by construction: emails on the reserved `parcelo.example` domain, phone numbers in the reserved `555-01xx` range.
- **Quotas, and a generator that checks itself.** Each rate and planted fact is planted by count (the generator places the number of events its target implies), not left to chance. The generator computes every planted fact and every rate on its own output, as the glossary and the phase spec define them, and records those values in `truth.json`. The gate then recomputes the same numbers from the marts in Snowflake: if the generator's numbers pass and the marts' don't, the fault is in the pipeline.
- **Full reload.** `make load` recreates each `raw_` table from the spec (every column as text, plus the three load columns, with the spec's comments), then copies its file in through a temporary stage and file format named `zz_…`, which the loader drops at the end (ADR-007; Snowflake would drop them with the session anyway). Nothing else is left in the schema.
- **dbt from the spec.** `stg_` views, `core_` and `mart_` tables. Descriptions and generic tests (`not_null`, `unique`, `relationships`) are generated from `spec/schema.yml` by `hr_datagen.dbt_yaml`, with a `--check` mode like the ERD's. Descriptions are written to Snowflake as table and column comments (`persist_docs`). The invariants (R1 to R5) and the agreement between marts are singular tests in `pipeline/tests/`. No dbt packages, snapshots, seeds, incremental models, custom schemas or stored test failures: dbt creates only the spec's tables and views, in `ASSIGNMENT_ITAY`. This narrows ADR-003, which allowed `dbt_utils` if a test needed it: none does (a composite key is tested with dbt's own `unique` on an expression).
- **dbt's sign-in.** `make dbt` runs dbt through a small wrapper. If the installed dbt-snowflake can sign in through the named connection itself, the profile uses that. Otherwise the wrapper reads the `solid_hr` entry with the Snowflake connector's own configuration reader and passes it to the dbt process in its environment only, the token under a `DBT_ENV_SECRET_…` name, which dbt hides in its logs. Either way, `pipeline/profiles.yml` holds no credential and no account identifier, and after each run the wrapper checks that the token appears in no file dbt wrote. The route used is recorded below by P2-T4.

## Result

Recorded at P2-T4 (2026-12-03).

- **Versions:** dbt-core 1.12.8 and dbt-snowflake 1.12.6, pinned exactly in the `dev` group of `pyproject.toml`. The Snowflake connector stays at the version already locked.
- **Sign-in route: the wrapper.** dbt-snowflake 1.12.6 can't sign in through a named connection: its profile needs the account and the other settings as fields of its own. So `make dbt` runs `scripts/sf/run_dbt.py`. It reads the `solid_hr` entry with the Snowflake connector's own configuration reader and checks that the entry signs in with a programmatic access token. Then it passes the account, user, role and warehouse to the dbt process as `DBT_SNOWFLAKE_…` variables, and the token as `DBT_ENV_SECRET_SNOWFLAKE_TOKEN`. `pipeline/profiles.yml` names those variables and sets `authenticator: programmatic_access_token`, database `TEST_SANDBOX` and schema `ASSIGNMENT_ITAY`. It holds no credential and no account identifier.
- **What the wrapper guards.** It refuses any target but `TEST_SANDBOX.ASSIGNMENT_ITAY`, and any argument that would point dbt at another project, profile, target or output folder. dbt's output passes through with the account, user, role and warehouse shown as `<set>`. After every run, the wrapper fails if the token appears in any file under `pipeline/target` or `pipeline/logs`, and deletes that file without printing the token. dbt's usage statistics are switched off, so nothing but the queries leaves the machine.
- **Proof:** `make dbt ARGS=debug < /dev/null` gave exit 0, with no prompt and dbt's "Connection test: OK connection ok".

## Why

Quotas make the narrow bands a property of the data, not luck, and the self-check gives the generator fast feedback without Snowflake. A full reload is simple and repeatable at this size (about two million rows). Generating dbt's YAML keeps one source of truth, the same way the ERD is made, and the comments it writes are what the semantic layer builder reads in P3. Passing the token in memory needs nothing new on Itay's user and keeps the one copy of it where ADR-010 put it.

## At scale

Source systems would deliver files or change streams on a schedule; loads would be incremental with deduplication, and dbt models incremental, with freshness checks and alerts. dbt would sign in as a service user with a key pair and a role per layer.

## With more time

A smaller mode of the generator for fast tests, dbt unit tests for the trickiest mart logic (overtime streaks, daily pay cost), and dbt docs published as a site.
