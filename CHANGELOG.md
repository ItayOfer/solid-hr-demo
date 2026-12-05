# Changelog

All notable changes, newest first. Built from squash-merged PR titles at each release.

## Unreleased

## v0.5.0 dashboards (2026-12-05)

- test: P4 acceptance tests, reference SQL and make gate-p4 (#98)
- feat(tableau): workbook spec and click-by-click guide (P4-T2) (#104)
- docs: P4 amended by ADR-015, dashboards built by script (#109)
- feat(tableau): live checks, parity and screenshots (P4-T4) (#112)
- feat(tableau): build the dashboards by script (P4-T3) (#114)
- docs: close P4 at gate G8 (#116)

P3 ran alongside P4 on the same `dev`, so this release also carries P3's work merged so far (#84 to #106, including #91) and #73. They are listed with `v0.4.0`, at P3's close.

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
