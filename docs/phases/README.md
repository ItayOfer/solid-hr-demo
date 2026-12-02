# Phases

The current phase is in `docs/phases/CURRENT`. Each phase has a spec, `P<N>.md`, written by the lead in plan mode at the start of the phase (P0's is ready), and a gate report, `P<N>-gate.md`, written by `make gate-p<N>` at the end. Phases start and end exactly as `docs/process/phase-transition.md` says.

Our phases follow the assignment's order: **P2** is its phase 1, **P4** its phase 2, **P3** its phase 3.

![Roadmap by day: data Thursday, agent and dashboards Friday, proof Saturday](roadmap.png)

| Phase | Serves | Ready to start when | Key tasks (owner) | When | Ends with |
| --- | --- | --- | --- | --- | --- |
| P0 Setup and access | Groundwork for A1.1, A2.1, A3.1 | Tools installed; the pack in the clone | Bootstrap PR; Snowflake sign-in for scripts; privilege probe; Tableau connection test; CI and guards (lead, with Itay) | Wed night | G0, v0.1.0 |
| P1 Design | R1–R5, A1.1, A1.2, A2.3 | G0 green | Story and benchmark ranges (lead); spec and ERD (data-engineer); metric glossary with worked examples (lead); dashboard sketches (tableau-guide) | Thu morning | G1–G4, v0.2.0 |
| P2 Data (assignment phase 1) | R1–R5, A1.1, A1.2 | G1–G4 approved; acceptance tests committed, failing | Generator and source files; stage and COPY INTO `raw_`; dbt `stg_`, `core_`, `mart_` with tests; truth checks (data-engineer). Profile report and three employee histories (data-qa) | Thu afternoon and evening | G5, v0.3.0 |
| P3 Semantic layer and MCP (assignment phase 3) | A3.1 | v0.3.0 tagged | Introspection of the warehouse and dbt code, then the Tableau workbook once G8 passes; drafting; SQL compiler (semantic-engineer). Server, guardrails, CLI, README quickstart (mcp-engineer). Question set from the story and glossary only (eval-author) | Fri | G6 and G7 Fri evening, v0.4.0 |
| P4 Tableau (assignment phase 2) | A2.1–A2.3 | v0.3.0 tagged and G4 approved | Itay publishes the extract and builds both dashboards from the click-by-click guide; calculated fields written from the glossary; parity export (tableau-guide) | Fri | G8, v0.5.0 |
| P5 Evals | A3.2, A3.3, D3 | G7 and G8 green | Harness and dated reports (eval-author, lead); dev runs that fix the semantic layer's descriptions, never the answers; the holdout run once; baseline | G9 Fri evening; runs Sat morning | G9, G10, v0.6.0 |
| Stretch | Tier 3 extras | G10 green by Sat noon | Query-history signals for the builder; Tableau's MCP server compared on the same questions | Sat midday | A short report in `evals/` |
| P6 Deliver | D1–D3 | G10 green, or Itay's call at 14:00 | Summary doc, ERD image, agent guide, README polish (docs-writer); demo dry run and backup recording (Itay) | Sat afternoon | G11, v1.0.0 |
| Interview deck | I1 | G11 green | A 20 to 30 minute walkthrough in English: story, architecture, data model, dashboards, the agent live, evals, what changes at scale (docs-writer drafts, Itay owns it); a timed rehearsal | Sat evening, 1 to 2 hours | Rehearsal done; can move to Sunday, it isn't submitted |
| Invites | D4 | G11 green | Itay adds the three reviewers in Tableau and shares the repo | Sat night | G12 |

## When time runs short

- **Cut in this order:** the stretch; the baseline comparison; the behaviour set, down to its safety questions; beyond-the-dashboards questions, down to 15 with at least 8 in the holdout.
- **Never cut:** the invariant tests, 100% dashboard parity, the reviewers' way to run the agent themselves, and the fresh-clone README test.
- **Go/no-go, Saturday 14:00.** If G10 isn't green, Itay chooses: cut further and submit Saturday night, or take Sunday.
- **If Friday slips.** If the dashboards aren't done by Friday evening, Itay certifies the layer from the warehouse and the glossary alone, and the builder adds the Tableau input on Saturday morning, before the evals run.

## Writing a phase spec

Copy the structure of `P0.md`: goal; requirement IDs served; inputs from the previous phase; needs from Itay; tasks, each with owner agent, model, effort, module paths and acceptance criteria written as a command and its expected result; the gate's automated checks and hand checks; out of scope; and an empty handoff note at the end.
