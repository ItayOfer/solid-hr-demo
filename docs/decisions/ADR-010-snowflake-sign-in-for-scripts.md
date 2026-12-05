# ADR-010 Snowflake sign-in for scripts: a programmatic access token

- **Status:** Accepted, 2026-12-02
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** A1.1, A3.1 (scripts, dbt and the agent reach the data); N1
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

Itay's Snowflake user requires MFA through an authenticator app. Scripts, dbt, the gate checks and the MCP server can't answer a phone prompt, and some of them run many times a day. P0-T4 listed three options, to be tried in order until one worked; the first one did. AGENTS.md lets only Itay change his own user, and keeps every secret out of the repository and the chat.

## Options

1. **A programmatic access token** on Itay's own user. No privilege is needed to create one, but by default Snowflake accepts it only from a user covered by a network policy, unless the account relaxes that rule.
2. **A key pair**: a private key on Itay's Mac and the public key set on his user, if his role may set it. No expiry and no network policy needed; but a key file to guard and a statement on his user that Itay must run himself.
3. **An MFA passcode once per run**: works anywhere, but every command needs Itay at his phone, which breaks unattended checks, dbt runs and the evals.

## Decision

Option 1. Itay created a programmatic access token in Snowsight, limited to his assignment role, with a 30-day expiry. He typed it into `~/.snowflake/connections.toml` himself (mode 600), under the connection named `solid_hr` with `authenticator = "PROGRAMMATIC_ACCESS_TOKEN"`. The session never saw the token. Every script connects through that name, and nothing in the repository holds a credential.

## Result

- `make sf-ping` with input closed succeeded twice in a row, with no prompt: database `TEST_SANDBOX`, schema `ASSIGNMENT_ITAY`, a warehouse set, method `programmatic access token`. The user, role and warehouse names are shown only in the terminal.
- No network-policy refusal: options 2 and 3 were not needed, and no note to the reviewers was drafted.
- The same test found that the database is `TEST_SANDBOX`; the handoff pack had two letters swapped (fixed in #15).

## Why

It is the simplest option that works unattended: no key files to manage, nothing new on Itay's user except the token, and it can be revoked in Snowsight at any time. The same kind of token may also serve Tableau Cloud's Snowflake connection (P0-T6, ADR-005).

## Known limits

- The token has a limited lifetime. To renew it, the owner creates a new one in Snowsight and replaces the `token` line, and also updates the password saved in Tableau Cloud's Snowflake connection, which uses the same token (ADR-005).
- It signs in as Itay, with his assignment role. The agent's read-only rules are enforced by our MCP server, not by Snowflake (`docs/architecture.md`; tested at gate G7).

## At scale

A service user (`TYPE = SERVICE`) owned by the client's data team, signing in with a key pair, behind a network policy, with a read-only role for the agent and keys rotated on a schedule.

## With more time

A key pair, to remove the 30-day expiry and match the at-scale setup.
