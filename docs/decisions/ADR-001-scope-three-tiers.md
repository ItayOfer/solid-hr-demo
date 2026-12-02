# ADR-001 Scope: all three tiers, with the semantic layer system at the core

- **Status:** Accepted
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** every row of `docs/traceability.md`

## Context

The assignment asks for a data model, two dashboards on one extract, and an agent that answers questions about them. Solid sells an automated semantic layer for enterprise AI, so the strongest submission also shows that the agent's answers are governed and provably right. We have Wednesday evening to Saturday night.

## Options

1. **Tier 1 only:** the assignment as written. Lowest risk, least to talk about.
2. **Tiers 1 and 2:** plus evals that prove the agent matches the dashboards, and a baseline.
3. **Tiers 1 to 3:** plus a semantic layer system that takes a warehouse and produces a semantic layer a human certifies.

## Decision

All three tiers. The semantic layer system is core, not optional. Edge cases beyond what our warehouse needs are out of scope. Query-history signals and a Tableau MCP comparison are stretch work, first on the cut list.

## Why

It mirrors the reviewers' own product, it gives the interview a strong thread (what the semantic layer adds, measured), and the cut list and gates protect Tier 1.

## At scale

The builder would need many more input types, incremental updates, conflict resolution between teams' definitions, and monitoring of definition drift.

## With more time

Query-history signals in the core, and a comparison with other semantic layer approaches on the same question set.
