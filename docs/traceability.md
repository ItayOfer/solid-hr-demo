# Traceability: the assignment, line by line

This is the north star. Every requirement of the assignment has an owner phase, a check, and the gate that proves it. Every phase spec and every gate re-reads this table. A task that serves no row here waits, unless Itay approves a decision record for it.

Our phases follow the assignment's order: our **P2** is its phase 1 (data), **P4** its phase 2 (Tableau), **P3** its phase 3 (agent). P0 and P1 prepare; P5 proves; P6 delivers.

The **Evidence** column is filled at each gate with a link to the gate report section that shows the check passing.

| ID | Assignment requirement | Phase | How we verify | Gate | Evidence |
| --- | --- | --- | --- | --- | --- |
| R1 | Employee profiles: personal details, contact info, hire and termination/exit dates | P2 | Columns exist per the spec; exit date never before hire date | G5 | G5: the profile columns in Snowflake match the spec (T5.3); `assert_exit_not_before_hire` and `assert_lifecycle_events_consistent` pass ([P2 gate report](phases/P2-gate.md), T4.3) |
| R2 | Organizational structure: roles, job titles, departments, manager hierarchies | P2 | No cycles in the hierarchy; every manager employed at the time | G5 | G5: `assert_no_manager_cycles`, `assert_manager_employed_at_the_time` and `assert_assignments_cover_employment` pass ([P2 gate report](phases/P2-gate.md), T4.3) |
| R3 | Time and attendance: clock-in/out logs, working hours, overtime | P2 | No clock-ins outside employment or on full-day leave | G5 | G5: `assert_no_work_outside_employment`, `assert_no_punch_on_leave` and `assert_rostered_staff_have_shifts` pass ([P2 gate report](phases/P2-gate.md), T4.3) |
| R4 | Absences and leaves: vacation, sick leave, unpaid time off | P2 | All three types present; no overlapping leaves per person | G5 | G5: `assert_every_leave_type_used`, `assert_no_overlapping_leave` and `assert_rostered_staff_have_shifts` pass ([P2 gate report](phases/P2-gate.md), T4.3) |
| R5 | Lifecycle events: promotions, salary adjustments, department transfers | P2 | Every promotion raises level and pay; every transfer changes department | G5 | G5: `assert_promotion_raises_level_and_pay`, `assert_transfer_changes_department`, `assert_one_pay_review_per_year`, `assert_compensation_covers_employment` and `assert_lifecycle_events_consistent` pass ([P2 gate report](phases/P2-gate.md), T4.3) |
| A1.1 | Multiple normalized or semi-normalized tables in Snowflake | P2 | ERD generated from the spec; Snowflake's information schema matches the spec | G2, G5 | G2: the data model in [`spec/schema.yml`](../spec/schema.yml) and its [ERD](erd.md), approved by Itay ([P1 gate report](phases/P1-gate.md), T3.1 to T3.4). G5: the 55 tables and views in `TEST_SANDBOX.ASSIGNMENT_ITAY` match the spec, comments included, and `dbt build` passes with all 421 models and tests ([P2 gate report](phases/P2-gate.md), T5.3 and T5.2) |
| A1.2 | Realistic fictitious data over enough time for trends | P2 | January 2023 to November 2026; rates inside the ranges approved at G1 | G1, G5 | G1: the story, 10 benchmarked rates and 21 planted facts in [`spec/scenario.yml`](../spec/scenario.yml), approved by Itay ([P1 gate report](phases/P1-gate.md), T2.1 to T2.5). G5: data from January 2023 to November 2026; the 21 planted facts within tolerance and the 10 rates' whole-history averages inside their G1 ranges, recomputed from the marts ([P2 gate report](phases/P2-gate.md), T5.5 and T5.6); Itay's hand checks on the [evidence](phases/P2-qa/README.md) |
| A2.1 | Tableau connected to Snowflake | P4 | Published data source shows the Snowflake connection, or our documented connector if sign-in blocks it | G0, G8 | G0: Tableau Cloud reached Snowflake with the token ([ADR-005](decisions/ADR-005-tableau-sign-in-order.md); [P0 gate report](phases/P0-gate.md), T6.1 and T6.2). G8: pending |
| A2.2 | An optimized, stored extract as the single source of truth | P4 | One published extract; both dashboards use only it; unused fields hidden | G8 | |
| A2.3 | Exactly two distinct, interactive dashboards | P4 | Count checked through Tableau's API; at least two click actions each | G4, G8 | G4: two sketched dashboards with three click actions each in [`tableau/sketches/`](../tableau/sketches/), approved by Itay ([P1 gate report](phases/P1-gate.md), T5.1 to T5.3). G8: pending |
| A3.1 | An AI agent connected to the BI system or the underlying data | P3 | Our MCP server answers through Claude from a fresh clone | G7 | |
| A3.2 | Answers context-specific questions on the dashboards' metrics and insights | P5 | Dashboard-parity evals at 100% | G10 | |
| A3.3 | Lets end users interact with the data in natural language, beyond the dashboards | P5 | "Beyond the dashboards" evals: at least 90% on the holdout | G10 | |
| D1 | Summary doc: ERD or description of tables and relationships | P6 | ERD image generated from the spec, in the summary doc | G11 | |
| D2 | Summary doc: dashboards overview, data layer in Tableau, links to both | P6 | Links open for a second test account of Itay's | G8, G11 | |
| D3 | Summary doc: agent guide with 3 to 5 sample questions | P6 | Each sample question is in the eval set and passes | G10, G11 | |
| D4 | Tableau invitations to the three reviewers | Last | Sent only on Itay's explicit go | G12 | |
| I1 | Technical interview after review: walk through the environment, demo the dashboards and the agent, in English | P6 | A 20 to 30 minute deck and a timed rehearsal (not part of the submission) | after G11 | |

## Stack required by the assignment

Snowflake (data warehouse), Tableau Cloud (BI), any LLM agent framework (we use Claude through our own MCP server).
