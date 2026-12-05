# ADR-018 Clean the repository in place before submission

- **Status:** Proposed. Accepted or not at the go of P6-T5's amendment (P5 closed on 5 December 2026).
- **Date:** 2026-12-05
- **Decided by:** Itay
- **Serves:** the submission as a whole (D1 to D3 are read alongside it)

## Context

The repository records how it was built, as it happened. The journal, the phase specs and the process docs were written for the agents and for Itay while the work ran. Before submission, Itay wants the AI-assisted process shown, but trimmed and cleaned by three criteria:

- **(a) His quoted words and approvals.** For example, journal lines that quote his replies, and status lines such as "accepted with Itay's OK".
- **(b) Insider jargon and sprawl.** Docs that are too long, or written for agents rather than for a reviewer.
- **(c) Deadlines and personal notes.** The build schedule by day and hour, the Tableau trial's end date, his accounts and second email, and the list of what only he can provide.

Agent cards, model choices, reviews and audits stay. Itay also wants the whole development lifecycle (phases, gates, issues, milestones, CI, the `make` commands, the agents and the human checkpoints) to stay visible and to read professionally, and the architecture to be a real system design.

Itay's own notes from P1 name five places: the roadmap picture, the phases README, the planning detail in the decision records, the architecture's references to Solid, and the gates' day column.

## Options

1. **A fresh repository with one clean commit.** It hides everything, but the pull requests and the review trail are lost.
2. **Clean in place.** The pull requests, issues and commits stay visible as they are, and the tracked files and release notes are cleaned.
3. **Leave it as it is.** No work, but all three criteria fail.

## Decision

Option 2, after P5 closes, as task P6-T5. There are three pull requests: the amendment (`docs/p6-t5-amendment`), its tests first (`test/p6-t5-acceptance`), and the cleanup (`docs/p6-cleanup`), which starts after P6-T4 merges. The spec's T5 section is the file-by-file plan.

**Living documents are rewritten to the criteria.** They are:

- `README.md`, `AGENTS.md`, `CHANGELOG.md`, `deliverables/`;
- `docs/process/`, `docs/agents/`, `docs/gates.md`, `docs/traceability.md`, `docs/phases/README.md`, `docs/journal.md`;
- `.claude/`, `.github/` templates and `scripts/hooks/`.

The journal becomes one heading per phase, P0 to P6, each holding lines oldest first. Each line reads `- YYYY-MM-DD: <what happened> (#NN)`, with no clock time and no quote. It keeps the model overrides, the reviewer's and auditor's outcomes, and every gate. AGENTS.md's journal rule and the working agreement change to match.

**`docs/process/needs-from-you.md` is removed.** What only Itay can do from here on, sharing the repository and sending the invitations (N7, N8), is tracked at G12 in `docs/gates.md`. AGENTS.md, `docs/process/phase-transition.md`, the phase-transition skill, the agent cards, the issue template and the session hook point there.

**Past records are kept, with this rule:**

| Record | Rule |
| --- | --- |
| Gate reports `docs/phases/P*-gate.md` | Unchanged. They are generated evidence, and the process commits them as they were written. |
| Gate scripts `scripts/gates/gate_p0.py` to `gate_p5.py` | Unchanged. They reproduce those reports. |
| Accepted decision records | Status lines read `Accepted, <YYYY-MM-DD>`. Approval and attribution lines are reworded without the approval ("Approved at the P1 go, 2026-12-03"), except two rules ADR-008 states: who approves a merge, and when the initial commit was made. Personal and planning lines go: free disk space, a token's expiry date, the trial, the schedule, the time left, the owner's Claude usage. Named edits: ADR-001 drops its tier labels and planning context and is renamed `ADR-001-scope.md` (the decision is unchanged: the assignment, plus the evals and a reusable semantic layer system); ADR-016 drops the time left and the usage note and keeps the `**Amended:**` line's prefix, which a test reads; ADR-014 corrects "the worksheets stay published", which P6-T4 made untrue; its note line points to #113 and P6-T4 instead of saying the decision is unchanged. Each edited record gets one line: "Edited for submission under ADR-018: wording only; the decision is unchanged." |
| Phase specs `P0.md` to `P5.md` | The schedule rows, the quotes and dated approvals in the header rows (Needs rows included) and handoff notes, and any line stating time left or a token's expiry are cleaned. Statements that P6-T4 made untrue are corrected. The task bodies otherwise stay as the briefs the agents worked from, and `docs/phases/README.md` says so. |
| Certification records in `semantic/` | Unchanged. A named person certifying each metric is the product's own control. |
| Code, tests, `spec/`, `evals/`, `tableau/`, `packages/`, `.gitignore` | Only comments, docstrings and prose that quote or date Itay, or name his accounts, are reworded; a name used as a role stays. No behaviour changes. P5's `test_n6_provided`, which reads the needs list, is removed; its record stays in P5's gate report. |
| Generated files (`docs/erd.md`, `semantic/review.md`, `docs/phases/P2-qa/`) | Never edited by hand. |
| `docs/phases/P6.md`, ADR-017, this record | P6's spec records the cleanup and is left as written. ADR-017 and this record change only their status lines, to `Accepted, <YYYY-MM-DD>`. |

Past gate rows that read the text this cleanup changes can't run again, like the parity rows after P6-T4. They are P0's labels row T1.7 (the label count), P1's `decision_records` and `G1_STATUS` (they read the old status lines), P4's N4 row and P5's N6 row (they read the needs list). Their results stay in the committed gate reports.

**How it was built, shown professionally:**
- a new page, `docs/how-it-was-built.md`, with:
  - the lifecycle picture (phases, gates, the task loop, the human checkpoints);
  - the agents with their models and efforts;
  - the `make` commands by phase;
  - a key-decisions table linking each part of the system to its decision record;
  - links to milestones, pull requests, CI and releases;
- `docs/architecture.png` redrawn as a system design, from the spec and the generator to the person asking Claude, with the checks across it;
- `docs/architecture.md` rewritten to match it.

Both pictures are drawn by script, like the ERD.

**GitHub:**

- **Release notes** are edited, each on Itay's OK.
- **Pull requests, issues and commits** stay. An edit to a pull request's or an issue's text leaves a visible history, and rewriting git history would break the tags and links.
- **Open issues** are closed or labelled `later`.
- **Labels:** the `needs-itay` label is removed, and `later` stays.

## Why

Itay wants the process to stay visible, and the pull requests and reviews are the strongest part of that record. Option 2 keeps them. The living documents are what a reviewer reads first, and they are fully cleaned. The past records keep their evidence value, because only their wording and personal lines change.

## At scale

A team would write working notes in a tracker, not in the repository, and would keep the repository's documents for readers from the start.

## With more time

Write the journal and the specs for a reader from day one, and keep the agent briefs in a separate folder.
