# Phase transition

Every phase starts and ends the same way, so "done" always means the same thing: its tests passed, an auditor that didn't build it checked the evidence, and Itay did his hand checks. In Claude Code, the `/phase-transition` skill walks through these steps.

## 1. Plan from a clean slate

- Start a fresh session (`/clear`) in plan mode.
- The lead reads: `AGENTS.md`, `docs/traceability.md`, `.private/assignment.md`, `docs/phases/README.md`, the previous phase's spec and handoff note, G12's row in `docs/gates.md` (the steps only Itay takes at the end), and `.private/working-plan.md`.
- The lead writes `docs/phases/P<N>.md` (structure of `P0.md`):
  - the goal, and the requirement IDs it serves;
  - inputs from the previous phase (tag, files, decisions);
  - needs from Itay for this phase;
  - every task, with its owner agent, model, effort and module paths;
  - each task's acceptance criteria, written as a command and its expected result;
  - the gate's automated checks and Itay's hand checks;
  - what is out of scope.

## 2. Readiness check

The phase-auditor, in its own fresh context, checks the spec before anything is built, and answers **READY** or lists the gaps:

- [ ] Every task serves a requirement ID in `docs/traceability.md`, or a decision record Itay approved.
- [ ] Every acceptance criterion is a command with an expected result, or a named hand check.
- [ ] The gate's hand checks for Itay are listed.
- [ ] Every task has an owner agent, a model and an effort.
- [ ] The previous phase's tag exists, and the outputs this phase needs are on `dev`.
- [ ] Every needs-from-Itay item for this phase is provided, or the task that needs it is scheduled after Itay can provide it.
- [ ] Nothing in the spec contradicts AGENTS.md, the gates, or an accepted decision record.

Itay reads the spec (about five minutes) and says go.

## 3. Tests first

- The lead commits the phase's acceptance tests on `test/p<N>-acceptance` and merges them into `dev`: `make gate-p<N>` with one row per criterion, plus the unit tests.
- A unit test whose code doesn't exist yet is marked `@pytest.mark.xfail(strict=True)`, so CI stays green while it fails. The task's PR removes the mark.
- The lead opens one issue per task in the phase's milestone, from `.github/ISSUE_TEMPLATE/task.md`.
- A test that passes before its code exists is rewritten. The strict mark makes CI catch it.

## 4. Build

- Each task runs through the task loop in `docs/process/working-agreement.md`.
- Nothing outside the spec gets built. A new idea becomes an issue labelled `later`.
- Progress is visible on the milestone.

## 5. Exit

1. `make gate-p<N>` runs every automated check and writes `docs/phases/P<N>-gate.md`: each criterion, the command, a short output, pass or fail.
2. The phase-auditor checks every criterion against that evidence and the traceability rows, without reading the lead's summary, and answers **PASS** or lists failures.
3. Itay does the hand checks.
4. When all of it is green:
   - the lead opens a closing PR into `dev` (`docs/p<N>-close`) with the gate report, the handoff note at the end of `P<N>.md` (what was built, decisions, known limits, what the next phase needs), the Evidence column of `docs/traceability.md`, the release's section of `CHANGELOG.md` from the merged PR titles, a journal line, and `docs/phases/CURRENT` set to the next phase;
   - after it merges, the release PR from `dev` into `main` (`release: v0.N.0 <phase>`) is merged by Itay, and the lead tags it with release notes, so the release carries its own handoff note;
   - the session is cleared.

## Rules that keep it honest

- Done means every criterion is green, with evidence in the gate report. There is no "mostly done".
- A criterion that can't pass is never quietly dropped: the lead writes a decision record (what failed, the options, a recommendation), and Itay decides at the gate.
- A failed hand check sends the phase back to step 4, with one issue per finding.
- Gate reports and handoff notes are committed, so reviewers can see how each phase was closed.
