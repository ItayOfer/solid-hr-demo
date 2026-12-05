# ADR-006 Reviewers run the agent themselves, locally

- **Status:** Accepted, 2026-12-02
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** A3.1, D3
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

Reviewers should be able to test the agent on their own, not only through Itay's demo. Itay's own demo working comes first.

## Options

1. **Demo only.** Simplest; reviewers can't try their own questions.
2. **A hosted MCP endpoint.** One link for reviewers, but it needs hosting and a stored credential to the assignment's Snowflake account.
3. **Local stdio MCP server from a clone:** reviewers install with uv, connect their own MCP client (Claude, Cursor and others) and their own Snowflake sign-in.

## Decision

Option 3, with a README quickstart of about three commands, tested from a fresh clone at G7 and again at G11. Screenshots of a real session in the agent guide are the fallback.

## Why

No credential to the assignment's account is stored anywhere, the reviewers already have Snowflake, and it shows the package is a product someone can clone and use.

## At scale

A hosted server inside the client's VPC with SSO and per-user permissions.

## With more time

A one-line installer and a short screen recording of setup.
