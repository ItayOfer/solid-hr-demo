# ADR-008 Delivery like a real product

- **Status:** Accepted, 2026-12-02; amended 2026-12-02 (the P0 exceptions and the hook scripts' location), 2026-12-03 (P1's hand checks at each task's PR) and 2026-12-05 (P6: one test that came with its code)
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** how every requirement is delivered and shown
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

The reviewers will look at how the work was done, not only the result. Agents build most of the code, so the process must keep them on task and leave a readable trail.

## Decision

- One issue per task, from the phase spec, with acceptance criteria and requirement IDs; one milestone per phase.
- One branch and one PR per task into `dev`, squash-merged after CI, the reviewer agent and Itay's OK.
- One release PR from `dev` into `main` per phase gate, tagged `v0.1.0` … `v1.0.0`.
- Conventional commits; CHANGELOG from PR titles; concise PRs from a template.
- Tests first; phase transitions with a readiness check and an independent exit audit; gate reports committed.
- AGENTS.md is the tool-neutral source of rules; Claude Code configuration lives only in `.claude/`. The hook scripts it calls live in `scripts/hooks/`, as plain shell any tool can reuse.

### P0 exceptions to tests first

P0 builds the process itself, so four tasks come before their tests: T1 (the repository) and T2 (the Python workspace), because the tests need both to run; and T7 (CI and guards) and T8 (session hook), whose code the handoff pack already contains and the bootstrap PR ships. The bootstrap PR also makes three small changes to T7's code that the lead's review found: a pinned gitleaks scan over the full history, `uv sync --locked`, and a guard on the pre-commit hook's escape hatch. Their tests follow in the acceptance PR. T7 and T8 also share PRs instead of having their own: their code ships in the bootstrap PR, and the acceptance PR, which carries their tests, closes their issues. Everything else in P0 follows the rule: `make gate-p0` and the unit tests are merged before T3 to T6.

Two more P0 exceptions:

- The initial commit that creates `main` (only `.gitignore`) is made on `main`, once, after Itay's OK, before the pre-commit hook is enabled.
- G0 hand check 1 (Tableau shows the probe table) is done during P0-T6, before `make gate-p0` runs, because the probe table must be dropped before the gate's cleanup check. The check's result is recorded in ADR-005, the T6 PR and the journal.

### P1: hand checks at each task's PR

_Approved by Itay on 2026-12-03, at the P1 go._

P1 has four gates (G1 to G4), each on one design file made by one task. Itay does each gate's hand check on that task's PR, before it merges, instead of all four after `make gate-p1`: each check then reads one artifact while it is fresh, and the next task builds on an approved one (the glossary on the approved model, the sketches on the approved glossary). The PR records the result in its journal line (G1 also in ADR-002's status). If a later PR changes an approved artifact, that PR asks Itay to re-check the change. At the gate, `make gate-p1` still runs every automated check, and Itay confirms the four records and reads the gate report.

### P6: one test that came with its code

_Accepted with P6's spec, 5 December 2026._ The ERD pictures' script and its test (`tests/spec/test_erd_image.py`) were drafted together, before P6's spec, while the summary's format was being decided. They enter through P6-T2's PR after P6's acceptance tests are on `dev`; every other P6 test is written first.

## Why

It costs minutes per phase, keeps agents from drifting, and the PR history becomes part of what reviewers see.

## At scale

Branch protection and required checks, CODEOWNERS, and deploy environments.
