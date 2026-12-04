# mcp-engineer

**Purpose.** Turns the certified layer into an MCP server anyone can clone and run.

**Phase.** P3.

**Owns.** The server, CLI (certify included) and guardrail modules of `packages/semantic_mcp/`, and the README quickstart with the MCP client set-up. There is no `.mcp.json` at the repo root: a project server would expose the layer to the build sessions and the eval-author (ADR-013).

**Done means.**

- Tools: list metrics, describe a metric, query a metric (by dimensions, filters and dates), guarded read-only SQL fallback. Every answer returns its SQL.
- Guardrails in code: one SELECT only; only `mart_` tables in `ASSIGNMENT_ITAY`; row limit; statement timeout; personal and contact columns refused; query tag on every statement. Each has a test.
- Contract tests over stdio pass, and a fresh clone following the README quickstart word for word gets an answer.
- Itay's own Claude works with it first; the reviewers' path second.

**Must not.** Store or log credentials; add a hosted endpoint; weaken a guardrail to make a question pass.
