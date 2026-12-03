# Journal

Newest first. One line per merged PR, decision, model override and gate: date and time, what happened, link.

- 2026-12-03: Data model and ERD, closes #33: [#37](https://github.com/ItayOfer/solid-hr-demo/pull/37) `feat(spec): data model and ERD (P1-T3)`. `spec/schema.yml` with 14 source files (28 `raw_` and `stg_` tables), 14 core tables and 13 marts; `docs/erd.md` written by `make erd`. G2 hand check: pending (Itay, at this PR).
- 2026-12-03 11:25: P1 acceptance tests PR (tests first), closes #31: [#36](https://github.com/ItayOfer/solid-hr-demo/pull/36) `test: P1 acceptance tests and make gate-p1`. 27 tests for G1 to G4, all strict expected failures; `make gate-p1` with 28 rows. Its first run exits 1 as designed (6 of 28 pass). Issues #31 to #35 opened for P1-T1 to T5 in milestone P1.
- 2026-12-03 10:40: P1 spec READY after three readiness checks by the phase-auditor (first: 6 gaps and 7 minor points; second: 1 gap). Itay gave the go and accepted [ADR-011](decisions/ADR-011-spec-formats.md) (spec formats) and the P1 amendment to [ADR-008](decisions/ADR-008-delivery-process.md) (hand checks at each task's PR). [P1.md](phases/P1.md)
- 2026-12-03 00:15: Gate G0 passed: automated checks (29 of 29), exit audit, and Itay's three hand checks (hand check 1 recorded at T6, hand check 2 accepted, hand check 3: Itay read the gate report). Closing PR [#27](https://github.com/ItayOfer/solid-hr-demo/pull/27) `docs: close P0 at gate G0`; `docs/phases/CURRENT` set to P1.
- 2026-12-03 00:08: Final `make gate-p0` on `docs/p0-close`: PASS, 29 of 29 automated rows; the phase-auditor's exit audit: PASS. [P0 gate report](phases/P0-gate.md)
- 2026-12-02 23:58: Gate report shows enough evidence for every row (found by the P0 exit audit), closes #24: [#25](https://github.com/ItayOfer/solid-hr-demo/pull/25) `fix(gates): show enough evidence for every gate row`.
- 2026-12-02 23:51: First `make gate-p0` on `docs/p0-close`: PASS, 29 of 29 automated rows. The exit audit (phase-auditor) passed it, and found that the report kept too little output for three rows; fixed in #25 before the final run.
- 2026-12-02 23:48: G0 hand check 2 passed: after `/clear` in a fresh session, the session quoted the context header, `Current phase: P0` and the traceability heading. In the desktop app the start-up hook's output reaches the session's context but isn't shown on screen, so it was checked by asking; Itay accepted this method at G0 (2026-12-03).
- 2026-12-02 23:45: Gate report masks the live user, role and warehouse names, closes #19: [#22](https://github.com/ItayOfer/solid-hr-demo/pull/22) `fix(gates): mask live user, role and warehouse names`.
- 2026-12-02 23:35: Tableau connection test PR, ADR-005 result recorded, N3 provided, closes #6: [#21](https://github.com/ItayOfer/solid-hr-demo/pull/21) `feat(sf): Tableau connection test (P0-T6)`.
- 2026-12-02 23:30: G0 hand check 1 passed: Itay saw the probe table's 3 rows in Tableau Cloud, signed in with the token (ADR-005). The probe table was dropped right after.
- 2026-12-02 23:20: Privilege probe: all nine steps allowed in `TEST_SANDBOX.ASSIGNMENT_ITAY`, nothing left behind, closes #5: [#18](https://github.com/ItayOfer/solid-hr-demo/pull/18) `feat(sf): make sf-probe`.
- 2026-12-02 23:10: `make sf-ping` and ADR-010 (Snowflake sign-in by programmatic access token), N1 provided, closes #4: [#17](https://github.com/ItayOfer/solid-hr-demo/pull/17) `feat(sf): make sf-ping and ADR-010`.
- 2026-12-02 23:00: `make doctor` PR, closes #3: [#16](https://github.com/ItayOfer/solid-hr-demo/pull/16) `feat(doctor): check tools and configuration without printing secrets`.
- 2026-12-02 22:55: Database name corrected to `TEST_SANDBOX` (the handoff pack had two letters swapped), confirmed by Itay during N1, closes #14: [#15](https://github.com/ItayOfer/solid-hr-demo/pull/15) `fix: the database is TEST_SANDBOX`.
- 2026-12-02 22:50: N1 sign-in works: programmatic access token, no prompt, `TEST_SANDBOX.ASSIGNMENT_ITAY` (recorded in ADR-010 at T4).
- 2026-12-02 22:15: P0 acceptance tests PR (tests first), closes #7, #8 and #9: [#12](https://github.com/ItayOfer/solid-hr-demo/pull/12) `test: P0 acceptance tests and make gate-p0`. Its first `make gate-p0` run fails as designed.
- 2026-12-02 21:50: Python workspace PR, closes #2: [#11](https://github.com/ItayOfer/solid-hr-demo/pull/11) `chore: Python workspace skeleton with uv, ruff and pytest`.
- 2026-12-02 21:35: Bootstrap PR opened, closes #1: [#10](https://github.com/ItayOfer/solid-hr-demo/pull/10) `chore: bootstrap repository rules, process and guards`.
- 2026-12-02 21:25: `main` and `dev` created (P0-T1 Part A, after Itay's OK); milestones P0 to P6, labels, and issues #1 to #9 for the P0 tasks.
- 2026-12-02 21:20: P0 spec revised after the lead's review and five readiness checks by the phase-auditor (READY). ADR-008 amended (P0 exceptions, where hook scripts live) and AGENTS.md rules added (own-user statements, account identifiers, drafts, probe objects, journal per PR); approved by Itay. [P0.md](phases/P0.md), [ADR-008](decisions/ADR-008-delivery-process.md)
- 2026-12-02: Plan agreed with Itay; handoff pack written (this repository's bootstrap).
