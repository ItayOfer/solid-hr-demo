# Working agreement

## Roles

- **Itay** owns every decision, approves every gate, merges releases into `main`, approves the Tableau dashboards' look (a script builds them, ADR-015), and is the only one who sends anything outward.
- **The lead** is the main Claude Code session: it plans phases, creates issues, spawns and briefs agents, integrates their work, keeps the journal, and opens PRs and releases.
- **Agents** do narrow tasks inside the modules their role card allows (`docs/agents/`). Only a lead session spawns them; when two phases run side by side, each has its own lead session, and together they run at most four agents at once.

## The loop for every task

1. The issue exists, with acceptance criteria copied from the phase spec and the requirement IDs it serves.
2. Its acceptance tests are committed and failing.
3. The lead spawns the owner agent with a brief: the issue, the files to read, the paths it may change, the model and effort. Builders work in their own git worktree on the task branch, so parallel agents never collide.
4. Hooks and CI run lint, unit, spec and consistency checks.
5. The reviewer agent checks the diff against the issue and AGENTS.md without the builder's reasoning; findings are fixed on the same branch.
6. Itay reads the PR and can explain it back in his own words. Anything he can't explain gets simplified or documented.
7. The lead squash-merges into `dev` after Itay's OK and closes the issue. The PR itself carries its journal line (format below), plus a decision record if a real choice was made, since nobody commits on `dev`.

## Models and effort

Each agent file in `.claude/agents/` sets a default model and effort (see `docs/agents/README.md`). The lead may override them for one task, for example a higher effort for a tricky compiler change, and logs the override and the reason in `docs/journal.md`. At most four agents run at once.

## Decision records

Copy `docs/decisions/ADR-000-template.md` to the next number. Write one whenever there were real options: context, options, the choice, why, what changes at scale, and what we would do differently with more time. Status starts as `Proposed`; Itay's OK makes it `Accepted, <YYYY-MM-DD>`.

## Journal

`docs/journal.md`: one heading per phase, oldest first, one line each: `- YYYY-MM-DD: what happened (#NN)`, with a link to an ADR or gate report where it helps. No clock times and no quotes. It feeds the interview notes at the end.

## Credentials and private files

- Snowflake: only through the named connection in `~/.snowflake/connections.toml`. Tableau and Anthropic: only through `.env`. Never print, log or paste a secret.
- `.private/` holds the working plan, the assignment, Solid context and Itay's notes. Agents may read it; nothing in it is ever committed, quoted into a PR, or copied into tracked files.
