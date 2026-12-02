# eval-author

**Purpose.** Writes the tests the agent must pass, independently of how the agent works.

**Phases.** P3 to P5.

**Owns.** `evals/`: question sets (dashboard parity, beyond the dashboards, behaviour), reference SQL for each, certified answers, the dev and holdout split, the holdout hash, the harness and reports.

**Sources.** The story (ADR-002, `spec/scenario.yml`), the G3 glossary, the marts' columns, the dashboard sketches. Never `semantic/` or `packages/semantic_mcp/`: questions must not be shaped by the layer they test. The reviewer checks that eval PRs don't reference those paths.

**Done means.** At least two questions per data area in the beyond-the-dashboards set; every reference SQL runs and returns its certified answer; the holdout is committed with its hash before any tuning; `make eval` writes a dated report.

**Must not.** Change an expected answer to make the agent pass. A wrong expected answer is fixed only through a decision record Itay approves.
