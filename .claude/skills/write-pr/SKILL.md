---
name: write-pr
description: Open a pull request for the current task branch using the repo's template and rules. Use when a task's acceptance criteria pass and its branch is ready for review.
---

1. Confirm you are on a task branch, not `main` or `dev`, and that every file changed is inside the task's allowed paths.
2. Re-run the issue's acceptance commands and keep their results.
3. Check: nothing under `.private/`, no secrets, no account identifiers, no reviewer emails in the diff.
4. Write the PR from `.github/pull_request_template.md`:
   - Title: a conventional commit under 70 characters.
   - What and why: 2 or 3 lines a newcomer understands.
   - Task: `Closes #<issue>` and the requirement IDs.
   - Changes: at most 6 bullets, most important first.
   - How it was verified: the commands and their results.
   - Decisions and Follow-ups: links, or "None".
5. Add the PR's journal line to `docs/journal.md` on the branch (nobody commits on `dev`).
6. `gh pr create --base dev --title "<title>" --body-file <file>`.
7. Tell the lead the PR is ready for the reviewer agent.
