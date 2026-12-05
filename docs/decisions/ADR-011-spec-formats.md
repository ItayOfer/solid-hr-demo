# ADR-011 Spec formats, and how they are checked

- **Status:** Accepted, 2026-12-03; amended 2026-12-03 at the P1 close with the format extensions made during P1
- **Date:** 2026-12-03
- **Decided by:** Itay
- **Serves:** A1.1, A1.2, A2.3, R1–R5 (gates G1 to G4)
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

P1 writes four design files that every later phase builds from: the story, the data model, the metric glossary and the dashboard sketches. Their tests are written before the files (tests first), so the formats must be fixed first. They must be easy for Itay to read, easy for agents to write, and checkable in CI without Snowflake.

## Options

1. **Free-form Markdown documents.** Easy to read; nothing can check them, and the generator, dbt and the semantic layer can't read them.
2. **YAML files with JSON Schema files beside them.** Machine-checked and self-documenting, but a second set of files to keep in step, and another library.
3. **YAML files checked by plain pytest tests**, with the format described in `spec/README.md`. One place for the rules (the tests), no new schema library, and CI runs them on every PR.

## Decision

Option 3, with these choices:

- **Files:** `spec/scenario.yml` (story, rates, planted facts), `spec/schema.yml` (every table), `spec/glossary.yml` (metrics), `tableau/sketches/*.yml` (dashboards), read with PyYAML.
- **Raw and staging tables derive from sources.** `spec/schema.yml` lists each file the source systems export once, under `sources`. By rule each becomes `raw_<name>` (every column as text, as delivered, plus `source_file_name VARCHAR`, `source_row_number INTEGER` and `loaded_at TIMESTAMP_NTZ`) and `stg_<name>` (the declared types, plus `is_…` anomaly flags). The spec covers every table in the warehouse without repeating columns. ADR-007's name and type conventions apply to the declared (staging) columns and to core and mart tables; raw tables keep the source's names with text types, because they hold the files exactly as delivered.
- **Worked examples run on DuckDB.** Each glossary metric has a worked example: a question, the calculation by hand, one SQL query, and the expected number. The query runs in DuckDB on a small hand-made CSV fixture shaped like the marts. DuckDB's SQL is close to Snowflake's, needs no account, and runs in CI. P3 can reuse the same fixture to check the semantic layer at G6.
- **The ERD is Mermaid.** `docs/erd.md`, written from the spec by `hr_datagen.erd`; GitHub renders it. A test fails if the file and the spec disagree. The image for the summary document (D1) is made from it in P6.
- **Time of day** (added in review of #36, at its merge). A column holding a time of day, such as a shift's start, is Snowflake `TIME` and its name ends `_time` (`shift_start_time`), extending ADR-007's conventions, which name no time-of-day type. A name starting `is_` is always `BOOLEAN`; the suffix rules don't apply to it (`is_full_time`).
- **Planted facts fix their own meaning.** Each names its mart table, its unit and its filters, so the number Itay approves at G1 means one thing; the glossary at G3 must define a metric that agrees.

### Amendment: format extensions made during P1

_Approved by Itay at the P1 close, 2026-12-03._

Each extension below was made in a task's PR, reviewed there, and approved as part of that artifact at its gate. This amendment records them as format decisions, so P2 (generator, dbt) and P4 (Tableau) can rely on them. `spec/README.md` documents each one field by field.

- **`spec/schema.yml`** (#37, G2):
  - a top-level `subject_areas` list (`id`, `title`, `description`) and a `subject_area` on every core table; the ERD groups and orders its diagrams by them;
  - a `label` on every foreign key: a verb phrase read from the parent side, shown on the ERD's relationship lines.

  Why: G2's review asked for an industry-standard, readable ERD. It is now a subject-area map, one diagram per area, a bus matrix and one star per fact, still generated from the spec. Gate row T3.2 now counts 9 diagrams instead of 2.
- **`spec/scenario.yml`** (#38, G1):
  - optional `company.founded_date`: no hire date is earlier;
  - `departments[].headcount_start` and `headcount_end`: the plan the generator aims for;
  - `key_people`: people the story names, with a fixed employee id;
  - the rule that G5 compares each rate as its average over the whole history for its group, leaving out the planted departures (also recorded in ADR-002's status).

  Why: the generator needs them to plant the story, and the rule keeps G5 from failing on random variation from month to month.
- **`tableau/sketches/`** (#42, G4), optional keys:
  - `headline` and `sparkline`, and the chart kinds `heatmap` and `highlight_table`;
  - a chart `title`, `event_ids`, `bands` (pinned band edges), `chart_filters` and `min_team_size`;
  - `fields` on click actions.

  Why: G4's review asked for distinct, calm layouts. Pinned bands and declared action fields make every chart and click action buildable in P4, and reproducible by the semantic layer.

## Why

The formats double as the contract between agents: the data-engineer, the lead, the tableau-guide and later the semantic-engineer and eval-author all read the same files, and the tests catch drift between them on every PR.

## At scale

A real client already has a data catalog and BI definitions; the spec would be generated from them, not written by hand, and the checks would run against the warehouse as well.

## With more time

JSON Schema files for editor autocompletion, and the ERD published as an image on every merge.
