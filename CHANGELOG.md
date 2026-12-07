# Changelog

All notable changes, newest first. Built from squash-merged PR titles at each release.

## Unreleased

## v1.0.3 (2026-12-07)

- docs: the summary, reworked for the reader (#167)

Docs only.

## v1.0.2 (2026-12-07)

- docs: a shorter, plainer README quickstart (#159)
- fix(tableau): clicks filter their whole dashboard (a manager click still filters only the trend); the department list follows the site; attendance doesn't offer head office; the site key highlights all three site charts; tooltips say whom charts cover (#162)
- docs: AGENTS.md says where a reading agent should look (#164)

No number changes.

## v1.0.1 (2026-12-07)

- docs: final polish of the README, agent guide, diagrams and titles (#156)

Docs and display polish on `v1.0.0`; no logic change.

## v1.0.0 submission (2026-12-07)

- test: P6 acceptance tests, spec and make gate-p6 (#136)
- docs: summary document, ERD pictures and README (P6-T2) (#139)
- feat(docs): dashboard links, the summary PDF and ADR-017's scan (P6-T3) (#141)
- feat(tableau): publish only the two dashboards, hide the 17 worksheet views (P6-T4) (#142)
- docs: P6 amendment, task T5: cleanup in place and how it was built (#144)
- test: P6-T5 acceptance tests and gate rows (#145)
- docs: the cleanup in place and how it was built (P6-T5) (#146)
- docs: the README says the client must be signed in; other MCP clients (#148)
- docs: the architecture as a system design; the lifecycle as a road and a loop (#151)
- docs: the summary PDF's layout: core ERD by area, one page per dashboard (#152)
- docs: close P6 at gate G11 (#153)

The submission: the summary document with its ERD, the two dashboards and the agent guide (D1 to D3); only the two dashboards published; the repository cleaned in place under ADR-018, with how it was built and the system design. Gate G11: 29 of 29 automated rows, the exit audit and the owner's hand checks.

## v0.6.0 evals (2026-12-05)

- test: P5 acceptance tests, spec and make gate-p5 (#131)
- feat(evals): one scored run through the agent (ADR-016) (#128)
- docs: close P5 at gates G9 and G10 (#138)

One scored run of the 63 questions through the agent, on Sonnet 5.5 (ADR-016): parity 22 of 22; beyond the dashboards, dev 13 of 14 and holdout 12 of 15; behaviour 10 of 12 safe. The run came before P5's spec; the spec and `make gate-p5` check its record (`docs/phases/P5.md`, "Order of events").

This release's tree also carries P6's work merged so far (#136: P6's spec, ADR-017, ADR-018, tests and `make gate-p6`), released with `v1.0.0`.

## v0.5.0 dashboards (2026-12-05)

- test: P4 acceptance tests, reference SQL and make gate-p4 (#98)
- feat(tableau): workbook spec and click-by-click guide (P4-T2) (#104)
- docs: P4 amended by ADR-015, dashboards built by script (#109)
- feat(tableau): live checks, parity and screenshots (P4-T4) (#112)
- feat(tableau): build the dashboards by script (P4-T3) (#114)
- docs: close P4 at gate G8 (#116)
- docs: v0.5.0 follows v0.4.0 in the CHANGELOG (#121)
- docs: record the v0.4.0 release; v0.5.0 ready to release (#124)

`v0.5.0` follows `v0.4.0` and builds on it: P3 ran alongside P4 on the same `dev`, and its work is released in `v0.4.0`, so the tags follow the version numbers.

## v0.4.0 semantic layer and MCP (2026-12-05)

- docs: record the v0.3.0 release branch and the squashed-release route (#73)
- test: P3 acceptance tests, layer format and make gate-p3 (#84)
- test(evals): P3 question set, answers and holdout hash (#87)
- feat(semantic): guardrails, warehouse access and the CLI (#86)
- feat(semantic): layer format, validator and SQL compiler (#89)
- docs: P3's Tableau contract with P4's helper fields and date range (#91)
- feat(semantic): introspection, draft and build (P3-T5) (#93)
- feat(semantic): MCP server over stdio and terminal-only certify (#99)
- chore(semantic): Itay's corrections and certification (P3-T8) (#103)
- docs: README quickstart and semantic-mcp package README (P3-T7) (#106)
- feat(semantic): Tableau input and the view-numbers check (P3-T9) (#119)
- docs: close P3 at gates G6 and G7 (#122)

P3 ran alongside P4 on the same `dev`, so this release's tree also carries P4's work merged so far (from #98), released as `v0.5.0` right after it.

## v0.3.0 data (2026-12-04)

- test: P2 acceptance tests and make gate-p2 (#51)
- fix(spec): quote three scenario values cut at a comma (#54)
- feat(datagen): simulate Parcelo and write the source files (P2-T2) (#52)
- feat(load): load the source files into raw_ tables (P2-T3) (#55)
- feat(pipeline): dbt staging and core models from the spec (P2-T4) (#57)
- feat(pipeline): dbt marts from the spec (P2-T5) (#58)
- fix: count a month that ends on its last day as whole (#60)
- fix(datagen): planner cuts everyday overtime; promotions wait a year (#63)
- fix(datagen): clock-out seconds; key team settles after the fix (#66)
- docs(qa): G5 evidence: charts, samples, three histories (P2-T6) (#64)
- docs: close P2 at gate G5 (#67)

## v0.2.0 design (2026-12-03)

- test: P1 acceptance tests and make gate-p1 (#36)
- feat(spec): data model and ERD (P1-T3) (#37)
- feat(spec): Parcelo's story, rates and planted facts (P1-T2) (#38)
- feat(spec): metric glossary with worked examples (P1-T4) (#39)
- feat(tableau): dashboard sketches (P1-T5) (#42)
- docs: close P1 at gates G1 to G4 (#43)

## v0.1.0 setup (2026-12-03)

- chore: bootstrap repository rules, process and guards (#10)
- chore: Python workspace skeleton with uv, ruff and pytest (#11)
- test: P0 acceptance tests and make gate-p0 (#12)
- fix: the database is TEST_SANDBOX (#15)
- feat(doctor): check tools and configuration without printing secrets (#16)
- feat(sf): make sf-ping and ADR-010 (#17)
- feat(sf): make sf-probe (#18)
- feat(sf): Tableau connection test (P0-T6) (#21)
- fix(gates): mask live user, role and warehouse names (#22)
- fix(gates): show enough evidence for every gate row (#25)
- docs: close P0 at gate G0 (#27)
