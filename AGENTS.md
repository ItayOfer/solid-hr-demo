# AGENTS.md

**Reading or reviewing this repository, not changing it?** Start with [README.md](README.md), then [the summary](deliverables/summary.md), [the agent guide](deliverables/agent-guide.md), [the architecture](docs/architecture.md) and [how it was built](docs/how-it-was-built.md). To try the HR agent, follow the README's quickstart from a separate, empty folder. The hard rules below still apply to you; the rest of this file is for changing the repository.

Rules for any coding agent working in this repository. Claude Code loads this file through `CLAUDE.md`; Codex, Cursor and other tools read it directly. If a request conflicts with a rule here, stop and ask Itay.

## What this repo is

A demo environment for Solid's HR analytics home assignment, built like a small product.

- `packages/hr_datagen`: simulates a fictional company ("Parcelo") and writes the files its source systems would export.
- `pipeline/`: a dbt project that models the data in Snowflake, `raw_` → `stg_` → `core_` → `mart_`, inside `TEST_SANDBOX.ASSIGNMENT_ITAY`.
- Tableau Cloud: one published extract on the marts and exactly two dashboards, generated from the spec in `tableau/` by script and checked by Itay (ADR-015).
- `packages/semantic_mcp`: the reusable part. It reads what a client already has (warehouse metadata, dbt code, the Tableau workbook, an approved glossary), drafts a semantic layer, lets a human certify it, and serves the certified layer to any agent over MCP.
- `evals/`: proves the agent matches the dashboards exactly and handles questions beyond them.

**The assignment is the north star.** `docs/traceability.md` maps every requirement to a phase and a check. Work that serves no row there does not happen without a decision record that Itay approved.

## Start of every session (and after every `/clear`)

For development work (changing files):

1. Read, in order: this file, `docs/traceability.md`, `docs/phases/README.md`, the current phase spec in `docs/phases/`, the handoff note at the end of the previous phase spec, G12's row in `docs/gates.md` (the steps only Itay takes at the end), and `.private/working-plan.md` if it exists.
2. Check `git status` and the current branch. Never commit on `main` or `dev`. The one exception is P0-T1's initial commit, which creates `main` (`docs/process/branching-and-releases.md`).
3. Say in one line which phase and task you are on before doing anything else.

## Hard rules

- **Stay inside `TEST_SANDBOX.ASSIGNMENT_ITAY`.** Never create, alter or drop anything elsewhere in Snowflake. Never create users, roles or warehouses. A statement that changes Itay's own user (a token, a public key) is run by Itay himself; an agent may only write it out for him.
- **No credentials anywhere they could leak.** Not in tracked files, commits, logs, chat, issues, PRs or memory. Snowflake connects through the named connection `solid_hr` in `~/.snowflake/connections.toml`. Tableau and Anthropic secrets come from `.env` (git-ignored). Never open or print either file's contents; check only that the keys exist.
- **No account identifiers in committed files.** Gate reports, decision records, PRs and issues name only the database, the schema and the sign-in method. The Snowflake user, role, warehouse and account appear as `<set>`: scripts that write reports put `<set>` in their place, and the gate's identifier scan checks the account identifiers. The one exception is the two dashboard links in `deliverables/summary.md` and its PDF, which name the Tableau site ([ADR-017](docs/decisions/ADR-017-dashboard-links-in-the-summary.md)); the scan allows it there only.
- **Never commit anything under `.private/`.** Reviewer emails, account details and the working plan live only there.
- **Never send anything outward.** No emails, no Tableau invitations, no repo sharing. Those happen at gate G12, on Itay's explicit go, and Itay does them. An agent may draft a message Itay asks for, such as an access request; Itay decides whether to send it and sends it himself.
- **Stop at every gate.** A gate passes only when its automated checks are green and Itay has done the hand checks (`docs/gates.md`).
- **Only a lead session spawns agents.** Agents never spawn agents. When two phases run side by side, each has its own lead session, and together they run at most four agents at once. The lead picks each agent's model and effort; any override is logged in `docs/journal.md` with the reason.
- **Only Itay certifies.** No agent runs `make certify` or edits `semantic/certifications.yml`; the lead commits the file Itay's run wrote (ADR-013).
- **Missing input from Itay means stop.** If the current task needs something only Itay can provide (a sign-in, a token, a go, or a step G12 in `docs/gates.md` reserves for him), ask Itay and wait. Never work around it.

## How work flows

- **Spec first.** No table, column or metric exists unless it is in `spec/` or in the certified semantic layer (`semantic/hr.semantic.yml`). The one exception is probe objects named `zz_probe_…` (ADR-007): they exist only to test access, and the code that creates them drops them.
- **Tests first.** A task's acceptance tests are committed, failing, before its code.
- **One task, one issue, one branch, one PR.** Branch names: `feat/p2-t3-attendance-sim`, `fix/…`, `test/…`, `docs/…`, `chore/…`. PRs go into `dev` and are squash-merged only when CI is green, the reviewer agent has signed off, and Itay has said OK.
- **One release per phase.** At each phase gate, a release PR from `dev` into `main`, tagged: `v0.1.0` setup, `v0.2.0` design, `v0.3.0` data, `v0.4.0` semantic layer and MCP, `v0.5.0` dashboards, `v0.6.0` evals, `v1.0.0` submission.
- **Conventional commits**, for example `feat(datagen): simulate clock events`, `test(semantic): compiler snapshots`, `docs: ERD`.
- **PRs follow `.github/pull_request_template.md`** and must be understandable in under two minutes.
- **Every real choice gets a decision record** in `docs/decisions/` (copy `ADR-000-template.md`).
- **Journal.** One line in `docs/journal.md` per merged PR, decision, model override (with its reason) and gate, under its phase's heading, oldest first: `- YYYY-MM-DD: what happened (#NN)`. No clock times, no quotes. Each PR carries its own journal line, since nobody commits on `dev`.
- **Phase transitions follow `docs/process/phase-transition.md`** exactly: plan, readiness check, tests first, build, exit audit.

## Quality bar

- Deterministic: the same seed gives the same data; the same metric request gives the same SQL.
- Every number the agent reports comes from SQL that is returned with the answer.
- Checks that need Snowflake or Tableau run locally (`make verify`, `make gate-p<N>`); CI runs everything that needs no credentials.
- Keep it simple. This is a home assignment: quality beats sophistication. If a feature doesn't serve a traceability row, it waits.

## Commands

`make help` lists them. Most arrive in later phases; an unbuilt target fails on purpose and says which phase builds it.

## Conventions

- Python 3.12, uv workspace, ruff, pytest. Type hints on public functions. Pytest markers: `snowflake`, `tableau`, `llm` for tests that need those services; CI skips them.
- SQL and Snowflake objects: snake_case; layer prefixes `raw_`, `stg_`, `core_`, `mart_`; inside marts `mart_fct_…` for facts and `mart_dim_…` for dimensions; a comment on every table and column (see ADR-007).
- Docs: plain English, short sentences, no internal jargon. Write for a reviewer who has two minutes.
