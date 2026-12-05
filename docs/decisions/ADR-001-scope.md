# ADR-001 Scope: the assignment, its evals, and a reusable semantic layer

- **Status:** Accepted, 2026-12-02
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** every row of `docs/traceability.md`
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

The assignment asks for a data model, two dashboards on one extract, and an agent that answers questions about them. An agent's numbers are only useful if they are governed and provably right, so the scope question is how much beyond the assignment to build to show that.

## Options

1. **The assignment as written:** the data, the dashboards and an agent. Lowest risk, least to show.
2. **Plus evals:** a question set with certified answers that proves the agent matches the dashboards, and a baseline.
3. **Plus a reusable semantic layer system:** a builder that reads a warehouse and produces a semantic layer a person certifies, which the agent then serves.

## Decision

Option 3. The semantic layer system is core, not optional. Edge cases beyond what this warehouse needs are out of scope. Query-history signals and a comparison with Tableau's own agent tools are optional extras, first to drop if time is short.

## Why

It answers the real question behind the assignment, whether the agent can be trusted, with something measured. It gives the walkthrough a strong thread (what the semantic layer adds, and how it is checked), and the gates protect the assignment's own requirements first.

## At scale

The builder would need many more input types, incremental updates, conflict resolution between teams' definitions, and monitoring of definition drift.

## With more time

Query-history signals in the core, and a comparison with other semantic layer approaches on the same question set.
