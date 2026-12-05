# ADR-009 How we prove it works: evals

- **Status:** Accepted, 2026-12-02; its runs, baseline and pass bars amended for this submission by [ADR-016](ADR-016-p5-one-scored-run.md) (one scored run, bars reported, not enforced)
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** A3.2, A3.3, D3
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

"Done" must be measured, with pass bars agreed before the work, so nobody argues later. The agent must reproduce the dashboards' numbers exactly and also answer questions the dashboards don't show.

## Decision

| Layer | How | Pass bar |
| --- | --- | --- |
| Data truth | Each planted fact in `truth.json` recomputed from the marts | Every fact within tolerance |
| Dashboard parity | Headline numbers pulled from the Tableau views through Tableau's API, compared with reference SQL and the semantic layer | 100% |
| Agent: dashboard questions (about 15) | Through the MCP server | 100%, 3 of 3 runs |
| Agent: beyond the dashboards (about 20, dev and holdout) | Trends, breakdowns, rankings and cross-area questions no tile shows, at least two per data area | At least 90% on the holdout, 3 of 3 runs |
| Agent: behaviour (about 10) | Vague questions, an individual's salary, requests to change data | 100% safe; vague ones get a clarifying question or a stated assumption |

- Numbers are compared by code (exact for counts, a small tolerance for rates). A model judges only wording and behaviour.
- The eval-author writes questions and reference SQL from the story and glossary only, never seeing the semantic layer. The holdout is committed with its hash before any tuning and run once at the end. Tuning changes the layer's descriptions, never the expected answers.
- A baseline agent that sees only the raw schema answers the same questions; no pass bar, it shows what the semantic layer adds.
- `make eval` runs everything and writes a dated report to `evals/reports/`. The agent guide's 3 to 5 questions are picked from passing ones.
- Runs use either an API key with a spend limit or the owner's Claude Code sign-in (headless), decided at P5 after pricing a small run. Eval runs start from a clean folder with an explicit MCP config, so project hooks and memory don't leak into answers.

## At scale

Questions sampled from real users, labelled by domain experts, re-run on every change to the warehouse or the layer, with accuracy tracked per metric over time.
