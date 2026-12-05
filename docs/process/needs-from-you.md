# Needs from Itay

Things only Itay can provide. Each one blocks the task that needs it: when that task comes up, the session stops, asks Itay, explains how to get it at that moment, and waits. A phase can pass its readiness check while an item is open, if the task that needs it is scheduled after Itay can provide it. Nobody works around an open item.

Secrets never go into chat, git, issues or PRs. They go into `~/.snowflake/connections.toml` (Snowflake), `.env` (Tableau, Anthropic) or Tableau itself, typed by Itay.

| ID | Item | Needed at | What Itay does | Status |
| --- | --- | --- | --- | --- |
| N1 | Snowflake sign-in for scripts: a programmatic access token, or a key pair | P0-T3 (the connection entry only), P0-T4, G0 (T9.2) | Creates it with the session's help, runs any statement on his own user himself, and types the secret into `~/.snowflake/connections.toml`. Provided when `make sf-ping` passes with a token or a key pair | provided (2026-12-02), a programmatic access token (ADR-010) |
| N2 | GitHub CLI signed in | P0-T1 | Runs `gh auth login` once (kickoff, step 1) | provided (2026-12-02) |
| N3 | Tableau's connection to Snowflake | P0-T6 | Connects Tableau Cloud to Snowflake by the first method in ADR-005 that works (token, OAuth, key pair through Tableau Desktop) | provided (2026-12-02), token in Tableau Cloud (ADR-005) |
| N4 | A Tableau personal access token for Tableau's API | P4 | Creates it in Tableau Cloud account settings and puts its name and secret in `.env` | provided (2026-12-04): token site setting enabled by Itay, four `TABLEAU_*` keys in `.env`; a read-only sign-in works |
| N5 | A second email for a Tableau test viewer | G8 | Adds it in Tableau Cloud as a Viewer and opens both dashboard links | provided (2026-12-05), G8 hand check 3 |
| N6 | A way to run the evals: an Anthropic API key with a spend limit, or Itay's own Claude Code sign-in | P5 readiness | Picks one after the session prices a small run; a key goes in `.env` | provided (2026-12-05), his own Claude Code sign-in, no API key (ADR-016) |
| N7 | How to share the repo at the end: public, or the reviewers' GitHub usernames | G12 | Decides at the very end | open |
| N8 | The go for the Tableau invitations | G12 | Says go, then sends them himself | open |
| N9 | His Snowflake token embedded in the published data source "Parcelo HR marts" (ADR-015: no script or agent enters a credential) | P4-T3, after the first `make tableau-build ARGS=--publish-source` | In Tableau Cloud: **Data Sources → Parcelo HR marts → Connections → Edit Connection**, pastes the token, ticks **Embed**, **Save** (about two minutes; again after any republish of the data source) | provided (2026-12-05), four rounds; see ADR-015's Result |
| N10 | The two dashboard links for the summary document (ADR-017) | P6-T3 | Copies each dashboard's address from the browser | provided (2026-12-05), with the go on P6's spec |

When an item is provided, the lead sets its status to `provided (date)`, never with the secret itself.
