# How it was built

This repository was built in phases by one lead session and a small team of AI agents, with a person deciding and checking at set points. This page shows the process: the lifecycle, the agents, the `make` commands, the key decisions and where to see it all on GitHub.

## The lifecycle

![The lifecycle: seven phases, thirteen gates, one release per phase](process.png)

Work ran in seven phases. Each phase ends at one or more gates and a tagged release.

| Phase | Gates | Release |
| --- | --- | --- |
| P0 Setup | G0 | `v0.1.0` |
| P1 Design | G1 to G4 | `v0.2.0` |
| P2 Data | G5 | `v0.3.0` |
| P3 Semantic layer and agent | G6, G7 | `v0.4.0` |
| P4 Dashboards | G8 | `v0.5.0` |
| P5 Evals | G9, G10 | `v0.6.0` |
| P6 Deliver | G11 | `v1.0.0` |

G12 comes after G11: the repository is shared and the invitations are sent, by a person. The gates are defined in [gates.md](gates.md).

**Every task follows one loop.**

1. An issue states the task, its acceptance criteria and the requirement it serves ([traceability](traceability.md)).
2. A branch is cut from `dev`. The phase's acceptance tests are already there: its first pull request committed them, failing.
3. A builder agent writes the code in its own worktree.
4. A pull request opens, and CI runs everything that needs no credentials.
5. The reviewer agent checks the diff against the issue and the rules, without the builder's reasoning. Its findings are fixed on the same branch.
6. The owner reads the pull request and gives the OK.
7. The pull request is squash-merged into `dev`. It carries its own line in the [journal](journal.md).

**A person decides at five kinds of checkpoint.**

- The go on each phase's spec, after the phase-auditor's readiness checks.
- Hand checks at each gate, on top of the automated ones.
- The OK on every pull request, after the reviewer agent.
- Certification of the semantic layer. Only a person runs `make certify`.
- An end-to-end review before anything is shared.

**Each phase has a spec and a handoff note** at its end, which the next phase starts from:
[P0](phases/P0.md#handoff-note), [P1](phases/P1.md#handoff-note), [P2](phases/P2.md#handoff-note), [P3](phases/P3.md#handoff-note), [P4](phases/P4.md#handoff-note), [P5](phases/P5.md#handoff-note), [P6](phases/P6.md#handoff-note).

## Agents

Each agent has a card in `.claude/agents/` that fixes its model and effort, and a page in `docs/agents/` that says what it owns and must not do. The lead's brief names the paths each task may change.

| Agent | Role | Job | Model | Effort |
| --- | --- | --- | --- | --- |
| `data-engineer` | Builder | The spec, the ERD, the data generator, the Snowflake load and the dbt models with tests (P1, P2) | Opus 5.5 | high |
| `data-qa` | Checker | Profiles the generated data and writes the evidence for gate G5 (P2) | Sonnet 5.5 | medium |
| `semantic-engineer` | Builder | The semantic layer builder: introspection, drafting, validation and the SQL compiler (P3) | Opus 5.5 | high |
| `mcp-engineer` | Builder | The MCP server, the CLI, the guardrails and the README quickstart (P3) | Opus 5.5 | high |
| `tableau-guide` | Builder | The two dashboards: sketches, workbook spec, build by script, checks and parity (P1, P4) | Sonnet 5.5 | high |
| `eval-author` | Builder | The question sets, reference SQL and eval harness, written without seeing the semantic layer (P3 to P5) | Sonnet 5.5 | high |
| `docs-writer` | Writer | The summary document, the README and the journal and page texts (P6) | Sonnet 5.5 | medium |
| `reviewer` | Reviewer | Reviews every pull request against its issue and the rules; read-only | Opus 5.5 | xhigh |
| `phase-auditor` | Auditor | The readiness check at the start of a phase and the exit audit at its gate; read-only | Opus 5.5 | high |

The lead, the main session, runs each phase: it writes the spec, opens the issues, briefs the agents, integrates their work and keeps the journal. It logs every model override, with the reason, in the [journal](journal.md).

Agents never spawn agents. Only a lead session does, and at most four agents run at once.

## Make commands

`make` gives each command one name. Run `make help` for the list. CI runs the tests that need no credentials. The `make gate-pN` targets run the live checks against Snowflake and Tableau and write each phase's gate report.

| Command | Phase or area | What it runs | What it proves |
| --- | --- | --- | --- |
| `make help` | All | A listing of the targets | The commands that exist |
| `make hooks` | P0 setup | Git config for the pre-commit guard | The guard runs on every commit |
| `make check-tracked` | P0 setup | `scripts/guards/check-tracked.sh` | Nothing private or secret is tracked |
| `make doctor` | P0 setup | `scripts/doctor.py` | Tools and configuration are present, with no secret printed |
| `make lint` | All | Ruff lint and format check | The code is clean and formatted |
| `make test` | All | pytest without the Snowflake, Tableau and LLM markers | The unit and spec tests pass; this is what CI runs |
| `make sf-ping` | P0 access | `scripts/sf/ping.py` | Sign-in to Snowflake works and names the schema and method |
| `make sf-probe` | P0 access | `scripts/sf/probe.py` | What may be created in `TEST_SANDBOX.ASSIGNMENT_ITAY`, then cleans up |
| `make sf-probe-tableau` | P0 access | `scripts/sf/probe_tableau.py` | Creates or drops the probe table that Tableau's connection test reads |
| `make scan-identifiers` | P0 setup (extended in P6) | `scripts/gates/scan_identifiers.py` | No account identifier appears in public files |
| `make erd` | P1 design | `hr_datagen.erd` | `docs/erd.md` is written from `spec/schema.yml` |
| `make erd-image` | P6 delivery | `scripts/docs/erd_image.py` | The ERD pictures match the spec, byte for byte |
| `make summary-pdf` | P6 delivery | `scripts/docs/summary_pdf.py` | The summary renders to PDF with working links |
| `make architecture-image` | P6 delivery | `scripts/docs/architecture_image.py` | The system design picture is drawn the same way every time |
| `make process-image` | P6 delivery | `scripts/docs/process_image.py` | The lifecycle picture on this page is drawn the same way every time |
| `make data` | P2 data | `hr_datagen.generate` | The same seed gives the same source files |
| `make load` | P2 data | `scripts/sf/load_raw.py` | The files load into the `raw_` tables, row for row |
| `make dbt` | P2 data | dbt through `scripts/sf/run_dbt.py`, with `ARGS` | Any dbt command runs through the named connection |
| `make dbt-build` | P2 data | dbt `build` through `scripts/sf/run_dbt.py` | Every model builds and every dbt test passes |
| `make dbt-yaml` | P2 data | `hr_datagen.dbt_yaml` | dbt's descriptions and tests come from the spec |
| `make pipeline` | P2 data | `make data`, `make load` and `make dbt-build` | The seed becomes the marts in one step |
| `make truth` | P2 data | `scripts/gates/truth.py` | The planted facts and rates come out of the marts |
| `make check-warehouse` | P2 data | `scripts/gates/warehouse.py schema` | Snowflake's tables, columns, types and comments match the spec |
| `make row-counts` | P2 data | `scripts/gates/warehouse.py counts` | Every table's row count fits the phase spec's rules |
| `make qa-p2` | P2 data | `scripts/qa/p2_qa.py` | The gate G5 evidence: charts, samples and three histories |
| `make semantic-inputs` | P3 semantic layer | dbt parse, then the `semantic-mcp` CLI's `introspect` | The warehouse and the dbt manifest are read into clean snapshots |
| `make semantic-build` | P3 semantic layer | The `semantic-mcp` CLI's `build` | The layer is drafted from the inputs, with the recorded corrections and certifications applied |
| `make semantic-live` | P3 semantic layer | The `semantic-mcp` CLI's `validate --live` | Every metric compiles and runs on Snowflake |
| `make certify` | P3 semantic layer | The `semantic-mcp` CLI's `certify` | A person certifies metrics, in their own terminal only |
| `make semantic-tableau` | P3 semantic layer | The `semantic-mcp` CLI's `introspect tableau` and `validate --tableau` | The workbook's fields match the layer; it stops now that the worksheet views are hidden |
| `make layer-facts` | P3 semantic layer | `scripts/gates/layer_facts.py` | The 21 planted facts come out of the certified layer |
| `make eval-questions` | P3 evals | `scripts/gates/eval_questions.py` | Each question's reference SQL returns its recorded answer |
| `make fresh-clone` | P3 agent | `scripts/gates/fresh_clone.py` | A fresh clone following the README gets an answer |
| `make tableau-check` | P4 Tableau | `python -m tab.check` | The published workbook and extract match `tableau/workbook.yml`, in 14 checks |
| `make tableau-parity` | P4 Tableau | `python -m tab.parity` | Every view's numbers equal the reference SQL; it stops now that the views are hidden |
| `make tableau-screenshots` | P4 Tableau | `python -m tab.screenshots` | Both dashboards are captured as images |
| `make tableau-preview` | P4 Tableau | `python -m tab.preview` | The layout previews are drawn from `tableau/layout.yml` |
| `make tableau-build` | P4 Tableau | `python -m tab.build`, with `ARGS` | The data source and the workbook are generated, validated and published by script |
| `make verify` | All | Lint, tests, dbt tests and the warehouse, truth, question, layer and Tableau checks | All local checks pass together |
| `make gate-p0` | Gate G0 | `scripts/gates/gate_p0.py` | Access is ready; writes [the P0 gate report](phases/P0-gate.md) |
| `make gate-p1` | Gates G1 to G4 | `scripts/gates/gate_p1.py` | The design checks pass; writes [the P1 gate report](phases/P1-gate.md) |
| `make gate-p2` | Gate G5 | `scripts/gates/gate_p2.py` | The data is real and rebuilds from the seed; writes [the P2 gate report](phases/P2-gate.md) |
| `make gate-p3` | Gates G6, G7 | `scripts/gates/gate_p3.py` | The layer and the agent are ready; writes [the P3 gate report](phases/P3-gate.md) |
| `make gate-p4` | Gate G8 | `scripts/gates/gate_p4.py` | The dashboards are done; writes [the P4 gate report](phases/P4-gate.md) |
| `make gate-p5` | Gates G9, G10 | `scripts/gates/gate_p5.py` | The eval run is recorded and re-scores the same; writes [the P5 gate report](phases/P5-gate.md) |
| `make gate-p6` | Gate G11 | `scripts/gates/gate_p6.py` | The repository is ready to submit; writes the P6 gate report |
| `make eval` | P5 evals | `scripts/evals/run_evals.py` | One scored run of the questions through the agent, with a dated report |

## Key decisions

Every real choice has a decision record in [decisions](decisions/).

| Part | Decision records | Why |
| --- | --- | --- |
| Data flow and layers | [ADR-002](decisions/ADR-002-story-parcelo.md), [ADR-003](decisions/ADR-003-dbt-basics.md), [ADR-007](decisions/ADR-007-one-schema-layer-prefixes.md), [ADR-012](decisions/ADR-012-data-pipeline.md) | One fictional company, one schema and four layers marked by prefix keep the data easy to follow from file to mart. |
| The spec as the single source | [ADR-001](decisions/ADR-001-scope.md), [ADR-011](decisions/ADR-011-spec-formats.md) | One spec drives the generator, the DDL, the dbt sources and the ERD, so nothing exists that the spec does not define. |
| The gates and `make` | [ADR-008](decisions/ADR-008-delivery-process.md), [ADR-010](decisions/ADR-010-snowflake-sign-in-for-scripts.md) | Tests first, one name per command and a gate per phase make each step checkable, with sign-in handled in one safe place. |
| The semantic layer and certification | [ADR-004](decisions/ADR-004-semantic-layer-and-mcp.md), [ADR-006](decisions/ADR-006-reviewers-run-the-agent.md), [ADR-013](decisions/ADR-013-semantic-layer.md) | The layer is drafted by fixed rules, certified by a person and served by a local MCP server that a reviewer can run from a clone. |
| Tableau | [ADR-005](decisions/ADR-005-tableau-sign-in-order.md), [ADR-014](decisions/ADR-014-tableau-data-model.md), [ADR-015](decisions/ADR-015-tableau-built-by-script.md) | One extract and two dashboards, built by script from a spec, so the build repeats and its numbers can be checked. |
| The evals | [ADR-009](decisions/ADR-009-evals.md), [ADR-016](decisions/ADR-016-p5-one-scored-run.md) | Numbers are compared by code, the holdout is hashed before any tuning, and the scored run is recorded once. |
| Delivery | [ADR-017](decisions/ADR-017-dashboard-links-in-the-summary.md), [ADR-018](decisions/ADR-018-cleanup-in-place.md) | The summary carries the two dashboard links and nothing else that identifies an account; the repository is cleaned in place, so the review trail stays. |

## On GitHub

- [Milestones](https://github.com/ItayOfer/solid-hr-demo/milestones): one per phase, P0 to P6.
- [Pull requests](https://github.com/ItayOfer/solid-hr-demo/pulls?q=is%3Apr): one per task, each with its review.
- [CI runs](https://github.com/ItayOfer/solid-hr-demo/actions): the checks that need no credentials.
- [Releases](https://github.com/ItayOfer/solid-hr-demo/releases): one per phase.
- Gate reports: [P0](phases/P0-gate.md), [P1](phases/P1-gate.md), [P2](phases/P2-gate.md), [P3](phases/P3-gate.md), [P4](phases/P4-gate.md), [P5](phases/P5-gate.md).
