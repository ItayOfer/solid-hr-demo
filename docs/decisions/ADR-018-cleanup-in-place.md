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

Option 2, after P5 closes, as task P6-T5: its tests first (`test/p6-t5-acceptance`), then one pull request (`docs/p6-cleanup`). The spec's T5 section is the file-by-file plan.

**Living documents are rewritten to the criteria.** They are:

- `README.md`, `AGENTS.md`, `CHANGELOG.md`, `deliverables/`;
- `docs/process/`, `docs/agents/`, `docs/gates.md`, `docs/traceability.md`, `docs/phases/README.md`, `docs/journal.md`;
- `.claude/`, `.github/` templates and `scripts/hooks/`.

The journal becomes a short dated record per phase. It drops the quotes, clock times and per-PR links, and keeps the model overrides and the reviewer's and auditor's outcomes.

**`docs/process/needs-from-you.md` is removed.** What only Itay can do from here on, sharing the repository and sending the invitations (N7, N8), is tracked at G12 in `docs/gates.md`. AGENTS.md, `docs/process/phase-transition.md`, the phase-transition skill, the agent cards, the issue template and the session hook point there.

**Past records are kept, with this rule:**

| Record | Rule |
| --- | --- |
| Gate reports `docs/phases/P*-gate.md` | Unchanged. They are generated evidence, and the process commits them as they were written. |
| Gate scripts `scripts/gates/gate_p0.py` to `gate_p5.py` | Unchanged. They reproduce those reports. |
| Accepted decision records | Only status lines and personal lines are edited, such as free disk space or a token's expiry on his own user. Each edited record gets one line: "Edited for submission under ADR-018: wording only; the decision is unchanged." |
| Phase specs `P0.md` to `P5.md` | The header rows (dates, schedule) and the handoff notes are cleaned. The task bodies stay as the briefs the agents worked from, and `docs/phases/README.md` says so. |
| Certification records in `semantic/` | Unchanged. A named person certifying each metric is the product's own control. |
| Code, tests, `spec/`, `evals/`, `tableau/`, `packages/` | Only comments and docstrings that quote or date Itay, or name his accounts, are reworded. No behaviour changes. P5's `test_n6_provided`, which reads the needs list, is removed; its record stays in P5's gate report. |
| Generated files (`docs/erd.md`, `semantic/review.md`, `docs/phases/P2-qa/`) | Never edited by hand. |
| `docs/phases/P6.md`, ADR-017, this record | P6's spec records the cleanup and is left as written. ADR-017 and this record change only their status lines. |

Past gate rows that read the needs list (P4's N4 row, P5's N6 row) can't run again after it is removed, like the parity rows after P6-T4. Their results stay in the committed gate reports.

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
