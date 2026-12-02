# Pull requests

Anyone, including a reviewer at Solid, should understand a PR in under two minutes. The template in `.github/pull_request_template.md` enforces the shape.

## Shape

- **Title:** a conventional commit, under 70 characters. It becomes the squash commit.
- **What and why:** 2 or 3 lines a newcomer understands.
- **Task:** `Closes #<issue>`, and the requirement IDs it serves (`R3`, `A2.2`).
- **Changes:** at most 6 bullets, the important ones first.
- **How it was verified:** the commands run and their results; screenshots for Tableau.
- **Decisions:** links to decision records, if any.
- **Follow-ups:** anything deliberately left out, each with its `later` issue.

## Size

One task per PR. If a PR needs more than 6 change bullets or touches more than one module's purpose, split it.

## Review

1. CI must be green before review.
2. The reviewer agent reviews the diff against the issue's acceptance criteria and AGENTS.md, without the builder's reasoning, and comments on the PR.
3. Findings are fixed on the same branch; the reviewer confirms.
4. Itay reads it and says OK; the lead merges.
