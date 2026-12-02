# Branching and releases

## Branches

| Branch | Purpose | Who writes to it |
| --- | --- | --- |
| `main` | Released, gate-approved state only | Release PRs from `dev`, merged by Itay |
| `dev` | Integration; the GitHub default branch | Squash-merged task PRs |
| `feat/…`, `fix/…`, `test/…`, `docs/…`, `chore/…` | One task each, from `dev` | The agent doing the task |

Branch names carry the phase and task: `feat/p2-t3-attendance-sim`, `test/p3-acceptance`, `docs/p6-t1-summary`.

Nobody commits to `main` or `dev` directly. The one exception is the initial commit (only `.gitignore`) that creates `main` in P0-T1 Part A, run once after Itay's OK, before the pre-commit hook is enabled. A private repository on a free GitHub plan can't enforce branch protection, so the rule is enforced by a Claude Code hook that refuses pushes to `main` and `dev`, and by review.

## Pull requests into `dev`

- Squash merge only, with the PR title as the commit message.
- Merge when: CI is green, the reviewer agent has signed off, and Itay has said OK.
- The PR closes its issue (`Closes #12`).

## Releases into `main`

At each phase gate, after G<N> passes:

1. The lead opens `release: v0.N.0 <phase name>` from `dev` into `main`, with the gate report and the CHANGELOG section in the body.
2. Itay merges it (merge commit, so the history shows each release).
3. The lead tags the merge commit `v0.N.0` and creates a GitHub release with the same notes.

| Tag | Phase |
| --- | --- |
| `v0.1.0` | P0 setup |
| `v0.2.0` | P1 design |
| `v0.3.0` | P2 data |
| `v0.4.0` | P3 semantic layer and MCP |
| `v0.5.0` | P4 dashboards |
| `v0.6.0` | P5 evals |
| `v1.0.0` | P6 submission |

## Commit messages

Conventional commits: `type(scope): summary` in the imperative, under 70 characters. Types: `feat`, `fix`, `test`, `docs`, `chore`, `refactor`. Scopes: `datagen`, `pipeline`, `spec`, `semantic`, `mcp`, `tableau`, `evals`, `docs`, `ci`.
