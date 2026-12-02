# solid-hr-demo

An HR analytics demo environment: simulated company data modelled in Snowflake, two Tableau dashboards on one stored extract, and an AI agent that answers questions about the data through a certified semantic layer served over MCP.

> Status: bootstrap. The quickstart for running the agent yourself arrives in phase 3; this README is finished in phase 6.

## How it fits together

```
spec ─► generator ─► source files ─► Snowflake: raw_ ─► stg_ ─► core_ ─► mart_
                                                                     │
                                  Tableau extract ─► two dashboards ◄┘
                                                                     │
   warehouse metadata + dbt code + Tableau workbook + glossary ─► semantic layer builder
                                                                     │  (a human certifies)
                                                certified semantic layer ─► MCP server ─► any agent
```

See `docs/architecture.md` for the full picture and `docs/traceability.md` for how each requirement of the assignment is met and checked.

## Repository map

| Path | What it holds |
| --- | --- |
| `packages/semantic_mcp/` | Reusable: introspect → draft → certify → serve over MCP |
| `packages/hr_datagen/` | The demo company: simulation and source-file writers |
| `pipeline/` | dbt project: `raw_` → `stg_` → `core_` → `mart_`, with tests |
| `spec/` | Table definitions and the scenario, the single source for both |
| `semantic/` | The certified semantic layer for this demo |
| `evals/` | Question sets, the harness, dated reports |
| `tableau/` | Sketches, calculated fields, parity exports, screenshots |
| `deliverables/` | Summary document, ERD, agent guide |
| `docs/` | Architecture, traceability, phases, gates, decisions, process, agent roles |

## How this repo is built

Every task has an issue and a pull request into `dev`; each phase ends with a release into `main` and a tag. Decision records are in `docs/decisions/`, gate reports in `docs/phases/`.
