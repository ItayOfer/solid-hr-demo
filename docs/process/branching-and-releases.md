# Branching and releases

## Branches

| Branch | Purpose | Who writes to it |
| --- | --- | --- |
| `main` | Released, gate-approved state only | Release PRs from `dev` (or a release branch, see Releases), merged by Itay |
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
2. Itay merges it with a merge commit, so the history shows each release. GitHub's button defaults to squash (every PR into `dev` is squashed), so he picks "Create a merge commit" or runs `gh pr merge <n> --merge`.
3. The lead checks that `main`'s new commit has two parents (if it has one, see below), tags that commit's full SHA `v0.N.0`, and creates a GitHub release with the same notes.

If a release goes in as a squash by mistake, `main`'s release commit is not in `dev`'s history. The next release PR from `dev` may conflict, and even a clean merge can bring back files or lines that `dev` has since removed. So after a squashed release, the next release goes through a release branch. Don't fix it with GitHub's "Resolve conflicts" button: that means picking a side by hand in every file, with no check that the result equals `dev`.

1. Run `git fetch`, then check that `main`'s files equal the squashed release PR's head: `git diff --quiet <head sha> origin/main`, with the head from `gh pr view <n> --json headRefOid`. If they differ, stop and ask Itay: the next step would drop the difference.
2. Make `chore/p<phase>-release-v<version>` (for example `chore/p2-release-v0.3.0`) from `origin/dev`, and merge `main` into it, keeping `dev`'s files: `git merge -s ours origin/main`. Use `-s ours`, not `-X ours`, which still takes `main`'s other changes.
3. Check that the branch holds exactly `dev`'s files (`git diff --quiet origin/dev HEAD`) and that `main` is one of its parents, so it merges with no conflict (`git merge-base --is-ancestor origin/main HEAD`).
4. Open the release PR from that branch and close the one from `dev`.

Once that release is a true merge commit, later releases go from `dev` again. This happened at v0.3.0 ([#70](https://github.com/ItayOfer/solid-hr-demo/pull/70), [#71](https://github.com/ItayOfer/solid-hr-demo/pull/71)).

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
