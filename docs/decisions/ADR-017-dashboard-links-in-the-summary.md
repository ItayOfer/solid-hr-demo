# ADR-017 The two dashboard links are the one allowed account identifier

- **Status:** Accepted (Itay's go on P6's spec, 5 December 2026)
- **Date:** 2026-12-05
- **Decided by:** Itay
- **Serves:** D2

## Context

D2 asks for links to both dashboards in the summary document. A Tableau Cloud link names the site through its content URL (`TABLEAU_SITE_CONTENT_URL`), and that identifies the account. AGENTS.md keeps account identifiers out of committed files, and P4 kept the site out of the repository for that reason. Itay chose to deliver the summary as Markdown in the repository and as a PDF to attach, with the links in both.

## Options

1. **Links only in the PDF.** The repository stays free of identifiers. But the Markdown summary, which reviewers read on GitHub, would have no working links.
2. **Links in both, as a named and enforced exception.** Both copies work. The site content URL appears in exactly two places, and a check proves it appears nowhere else.
3. **No links.** The reviewers find the dashboards through their Tableau invitation. No identifier appears anywhere, but D2 isn't met as written.

## Decision

Option 2. The site content URL may appear only:

- in `deliverables/summary.md`: exactly twice, each inside one of the two dashboard links (`https://<pod>.online.tableau.com/t/<site>/views/<workbook>/<sheet>`);
- in `deliverables/summary.pdf`: only inside those same two link strings, byte for byte.

It appears nowhere else: no other tracked file, gate report, commit message, pull request, review comment, issue or release note.

`make scan-identifiers` enforces this:

- It reads the value from the main checkout's `.env` and never prints it.
- If the key is missing or empty, the scan fails; it never skips.
- It counts the value whole-word and ignoring case, as it does the Snowflake identifiers.
- Its count of tracked files leaves out exactly `deliverables/summary.md` and `deliverables/summary.pdf`. `git grep` reads the PDF's raw bytes, so both files are checked by the rule above instead.
- It also scans the release notes, for every identifier, and prints a `release notes` line.
- No test or gate row prints the value or a link.

Snowflake's account identifiers stay at zero everywhere, as before. AGENTS.md's hard rule on identifiers, and the reviewer's and docs-writer's cards, point to this record.

## Why

The reviewers are invited to the Tableau site anyway (D4), so the links reveal nothing they won't see. The repository is shared with them only, unless Itay makes it public at G12 (N7). If he does, he decides then whether the Markdown keeps the links or only the PDF carries them. A link that works in both copies is what D2 asks for. An exception that is counted and enforced is safer than a convention. Before this record, a count-only run found the value 0 times in tracked files, and it doesn't clash with the repository owner's name.

## At scale

A client's BI links would live in a portal or a catalogue entry behind single sign-on, not in a repository. The summary would link to that entry.

## With more time

Serve the summary from a page behind the client's sign-in, and keep the repository free of any identifier.
