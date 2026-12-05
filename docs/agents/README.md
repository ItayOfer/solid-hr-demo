# Agent roles

Tool-neutral role cards. Any coding agent can play a role by reading its card and `AGENTS.md`. In Claude Code, each role also has an adapter in `.claude/agents/<role>.md` that sets its model, effort and tools.

## Rules

- Only a lead session (a main session Itay talks to) spawns agents. When two phases run side by side, each has its own lead session. Agents never spawn agents; the adapters deny them the Agent tool.
- Each adapter sets a default model and effort. The lead may override them for one task and logs the override and reason in `docs/journal.md`.
- Builders work in their own git worktree, on the task branch, inside the paths their card allows.
- At most four agents run at once, across all lead sessions.

## Roster

| Role | Phases | Owns | Model | Effort | Access |
| --- | --- | --- | --- | --- | --- |
| Lead (main session) | All | Phase specs, issues, briefs, integration, journal, releases | Opus 5.5 | high; xhigh when planning a phase | Everything |
| [phase-auditor](phase-auditor.md) | All, at entry and exit | Readiness check of each phase spec; exit audit with evidence for every criterion | Opus 5.5 | high | Read-only; runs tests and checks |
| [reviewer](reviewer.md) | All | Every PR against its issue and AGENTS.md, without the builder's reasoning | Opus 5.5 | xhigh | Read-only; runs tests |
| [data-engineer](data-engineer.md) | P1, P2 | Spec, ERD, generator, loader, dbt models and tests | Opus 5.5 | high | `spec/`, `packages/hr_datagen/`, `pipeline/`, `scripts/` |
| [data-qa](data-qa.md) | P2 | Profile report, rates against benchmarks, three full employee histories for G5 | Sonnet 5.5 | medium | Read-only on data; runs queries; writes only its evidence under `docs/phases/`, the script that makes it (`scripts/qa/`), its unit tests (`tests/test_qa_p2.py`), its `make` recipe and the dependencies it needs |
| [semantic-engineer](semantic-engineer.md) | P3 | Introspection (warehouse, dbt, Tableau workbook), drafting, validation, SQL compiler | Opus 5.5 | high | `packages/semantic_mcp/` (core), `semantic/` |
| [mcp-engineer](mcp-engineer.md) | P3 | MCP server, CLI (certify included), guardrails, packaging, README quickstart | Opus 5.5 | high | `packages/semantic_mcp/` (server, CLI, guardrails), `README.md` (the quickstart and the MCP client set-up; no `.mcp.json` at the repo root, ADR-013) |
| [tableau-guide](tableau-guide.md) | P1, P4 | Dashboard sketches, the workbook spec and click-by-click guide, calculated fields from the glossary, the build by script (ADR-015), checks and parity export | Sonnet 5.5 | high | `tableau/` (not `tableau/parity/checks.yml`); in P4 also `scripts/tab/` (not `reference.py`), `tests/test_tab_tools.py`, `tests/fixtures/tab/`, the `tableau-*` recipes in the `Makefile` (two added to `verify`), and `tableauserverclient` and `defusedxml` in `pyproject.toml` and `uv.lock`; under ADR-015 (P4-T3) also `tableau/layout.yml`, `tableau/layout/`, `scripts/tab/build.py`, `scripts/tab/preview.py`, `tests/test_tab_build.py` (not `tableau/xsd/`) and `xmlschema` |
| [eval-author](eval-author.md) | P3 to P5 | Question sets, reference SQL and certified answers, from the story and glossary only | Sonnet 5.5 | high | `evals/`; never reads `semantic/` or `packages/semantic_mcp/` |
| [docs-writer](docs-writer.md) | P6 | Summary doc, agent guide, README polish, interview deck draft | Sonnet 5.5 | medium | `docs/`, `deliverables/`, `README.md` |

Opus goes where a mistake is expensive and subtle; Sonnet where the work is well specified.

## Brief template (what the lead gives an agent)

```
Role: <role> (read docs/agents/<role>.md and AGENTS.md first)
Task: #<issue> <title>  ·  Branch: <branch>  ·  Requirement IDs: <ids>
Read: <files>
You may change: <paths>
Acceptance: <commands and expected results, copied from the issue>
Done means: acceptance passes locally, PR opened from the template, nothing outside your paths changed.
Do not: <anything specific to this task>
```
