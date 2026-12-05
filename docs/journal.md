# Journal

One line per merged PR, decision, model override, gate and release, grouped by phase, oldest first.

## P0 Setup

- 2026-12-02: Plan agreed; handoff pack written as the repository's bootstrap.
- 2026-12-02: P0 spec revised after the lead's review and five readiness checks by the phase-auditor (READY). ADR-008 amended (P0 exceptions, where hook scripts live) and AGENTS.md rules added (own-user statements, account identifiers, drafts, probe objects, a journal line per PR).
- 2026-12-02: `main` and `dev` created (P0-T1 part A); milestones P0 to P6, labels, and issues #1 to #9 for the P0 tasks.
- 2026-12-02: Bootstrap of the repository rules, process and guards (#10).
- 2026-12-02: Python workspace skeleton with uv, ruff and pytest (#11).
- 2026-12-02: P0 acceptance tests and `make gate-p0`, tests first; the first run fails as designed (#12).
- 2026-12-02: Sign-in works with a programmatic access token and no prompt, in `TEST_SANDBOX.ASSIGNMENT_ITAY`; recorded in ADR-010.
- 2026-12-02: Database name corrected to `TEST_SANDBOX` (#15).
- 2026-12-02: `make doctor` checks tools and configuration without printing secrets (#16).
- 2026-12-02: `make sf-ping` and ADR-010, Snowflake sign-in by programmatic access token (#17).
- 2026-12-02: `make sf-probe`: all nine privilege steps allowed in `TEST_SANDBOX.ASSIGNMENT_ITAY`, nothing left behind (#18).
- 2026-12-02: The gate report masks the live user, role and warehouse names (#22).
- 2026-12-02: G0 hand check 1 passed: the probe table's 3 rows were seen in Tableau Cloud, signed in with the token (ADR-005). The probe table was dropped right after.
- 2026-12-02: Tableau connection test; ADR-005's result recorded (#21).
- 2026-12-02: G0 hand check 2 passed: after `/clear` in a fresh session, the session quoted the context header, `Current phase: P0` and the traceability heading. The start-up hook's output reaches the session but is not shown on screen, so it was checked by asking.
- 2026-12-02: First `make gate-p0` on the closing branch: 29 of 29 automated rows. The exit audit found that the report kept too little output for three rows.
- 2026-12-02: The gate report shows enough evidence for every row (#25).
- 2026-12-03: Final `make gate-p0`: PASS, 29 of 29 rows; the phase-auditor's exit audit: PASS. [P0 gate report](phases/P0-gate.md)
- 2026-12-03: Gate G0 passed: automated checks, exit audit and three hand checks. P0 closed (#27).

## P1 Design

- 2026-12-03: P1 spec READY after three readiness checks by the phase-auditor (6 gaps and 7 minor points, then 1 gap). The go was given; ADR-011 (spec formats) and the P1 amendment to ADR-008 (hand checks at each task's PR) were accepted. [P1 spec](phases/P1.md)
- 2026-12-03: P1 acceptance tests and `make gate-p1`, tests first: 27 tests, all strict expected failures; 28 gate rows (#36). Issues #31 to #35 opened.
- 2026-12-03: Data model and ERD: `spec/schema.yml` with 14 source files (28 `raw_` and `stg_` tables), 14 core tables and 13 marts; `docs/erd.md` written by `make erd`. At the G2 check the ERD was rebuilt to a standard layout (a subject-area map, one diagram per area, a bus matrix, one star per fact). G2 passed (#37).
- 2026-12-03: Parcelo's story: `spec/scenario.yml` with four sites, 14 departments, seven company events, ten rates inside public benchmarks and 21 planted facts across six beats. ADR-002 checks that no well-known company is called Parcelo. G1 passed, with rates judged by their whole-history average at G5 (#38).
- 2026-12-03: Metric glossary: 23 metrics in `spec/glossary.yml`, each with a plain-words definition, formula, grain, filters, unit and a worked example that DuckDB computes on a hand-made fixture. G3 passed (#39).
- 2026-12-03: Dashboard sketches: two sketches as YAML plus an SVG wireframe each, and one colour per site. After review each layout follows its question and is calmer. G4 passed (#42).
- 2026-12-03: Gates G1 to G4 passed: `make gate-p1` 28 of 28 automated rows, the exit audit and the hand checks. ADR-011 amended with the format fields added during P1. P1 closed (#43). [P1 gate report](phases/P1-gate.md)

## P2 Data

- 2026-12-03: P2 spec READY after two readiness checks by the phase-auditor (1 blocking gap and 18 minor points, all fixed). The go was given, quality before schedule; ADR-012 (the pipeline choices), G5's two wording changes and the data-qa's wider paths were accepted. [P2 spec](phases/P2.md)
- 2026-12-03: P2 acceptance tests and `make gate-p2`, tests first: 20 acceptance tests, 14 dbt invariant tests, 3 consistency tests and 34 gate rows. Each test was shown passable against a minimal fake and failing on 30 deliberate defects (#51).
- 2026-12-03: Three scenario values cut at a comma are quoted, and `test_scenario_validates` now refuses unknown fields. Found by the data-engineer; the G1 re-check passed (#54).
- 2026-12-03: Generator and source files: `make data` writes the 14 source files and `truth.json` from the seed, byte-identical run to run; all 21 facts and 10 rates land. Three review rounds fixed realism points. The G2 re-check of the `salary_adjustment` comments passed (#52).
- 2026-12-03: Load into `raw_`: `make load` rebuilds the 14 `raw_` tables and copies each file in through a temporary stage, dropped at the end; 14 of 14 tables match their files (#55).
- 2026-12-04: dbt staging and core: 14 `stg_` views and 14 `core_` tables, with descriptions and tests generated from the spec; `make dbt` signs in through the named connection. Build PASS=245 of 245, invariants 14 of 14 (#57).
- 2026-12-04: dbt marts: the 13 `mart_` tables with spec types and comments; `dbt build` PASS=421 of 421; all 21 facts and 10 rates pass and equal `truth.json` (#58).
- 2026-12-04: Whole months count a month that ends on its last day; found in #58's review; the data is unchanged (#60).
- 2026-12-04: The AI planner lowers everyday overtime by about a fifth, and promotions wait a year after a move; the career history before 2023 is simulated forward (#63).
- 2026-12-04: Clock-out seconds are fixed so overtime hours round as planted; the key person's team settles back to baseline after the fix (#66).
- 2026-12-04: G5 evidence: `make qa-p2` writes charts, 20-row samples of the 14 core tables and three employee histories, byte-identical on rerun (#64).
- 2026-12-04: Gate G5 passed: `make gate-p2` 34 of 34 automated rows, rebuilding everything from the seed; the exit audit (PASS); four hand checks. P2 closed (#67). [P2 gate report](phases/P2-gate.md)
- 2026-12-04: Release `v0.3.0` (data), merged as a merge commit and tagged. The first release PR conflicted because `v0.2.0` had been squashed, so the release went through a branch holding `dev` plus a merge of `main` (#71). The route is recorded for a repeat (#73).

## P3 Semantic layer and agent

- 2026-12-04: P3 spec READY after three readiness checks by the phase-auditor (6 blocking gaps and 12 minor, then 1 blocking and 5 minor) and an independent design review. The go was given: the builder drafts by rules with no LLM; ADR-013 accepted; two AGENTS.md rules added (a person alone certifies; one lead session per phase when two run side by side, at most four agents between them); privacy calls made for pay. P4 runs alongside in its own lead session. **Model override:** the eval-author on Opus 5.5 instead of Sonnet 5.5 for P3-T4, because its reference SQL is the ground truth for the 100% parity bar. [P3 spec](phases/P3.md)
- 2026-12-04: P3 acceptance tests and `make gate-p3`, tests first: format v1 and the compiler's semantics, 65 tests, an oracle of the 23 glossary metrics, 36 gate rows. Reviewer: CHANGES NEEDED (2 blocking, 10 minor), fixed (#84).
- 2026-12-04: Question set: 63 questions written from the story, the glossary, the marts' columns and the sketches only (22 parity, 29 beyond the dashboards, 12 behaviour); all 51 reference SQLs return their recorded answers; the holdout's hash is committed. Reviewer recomputed 50 of 51 answers independently (#87).
- 2026-12-04: Guardrails, Snowflake access and the CLI: `guard.check` allows one SELECT on listed `mart_` tables and refuses writes, commands, protected columns and anything it cannot check. Reviewer found two bypasses, fixed; about 140 bypass attempts refused (#86).
- 2026-12-04: Layer format, validator and SQL compiler: one canonical Snowflake SELECT per request, also runnable on DuckDB; all 12 compile requests equal the oracle. Reviewer found SQL injection through a quoted text value, fixed (#89).
- 2026-12-04: P3's Tableau contract with P4: calculated fields say their kind on the first line, the date range is two month parameters, and chart filters sit on each fact's own column (#91).
- 2026-12-04: Introspection, draft and build: `make semantic-inputs` and `make semantic-build` draft 42 metrics (23 glossary, 19 warehouse candidates) by fixed rules, with `review.md` for the person who certifies. All 42 run on Snowflake; the 21 planted facts equal the truth values. The match with the oracle is a fit, not an independent accuracy (#93).
- 2026-12-04: MCP server over stdio with four tools, and a terminal-only `certify`. Reviewer found that a mistyped argument was silently ignored, fixed; 195 attack probes refused or harmless (#99).
- 2026-12-04: G6 hand check passed: the semantic layer was certified. 73 corrections were applied and all 31 metrics were certified with `make certify` in a person's own terminal. The layer equals the oracle on all 23 glossary metrics (#103).
- 2026-12-04: README quickstart and the `semantic-mcp` package README: a fresh clone to a first answer with one `claude mcp add` line; `make fresh-clone` answers 830 from Snowflake. Reviewer: CHANGES NEEDED (4 blocking), fixed (#106).
- 2026-12-05: Gate G7 passed: `make gate-p3` 32 of 36 automated rows, every G7 row green. The hand check set Claude Code up from the README in an empty folder and asked five questions, each number matching a Snowsight query. A question about one person's salary was declined, and so was a company-wide figure that would have revealed a hidden small group. The four failing rows waited on the Tableau input.
- 2026-12-05: Tableau input and the view-numbers check: `make semantic-tableau` downloads the workbook and compares every row of every view showing a glossary field with the layer's SQL; 16 of 16 fields agree and all 31 certifications are unchanged. Reviewer: CHANGES NEEDED, then APPROVE (#119).
- 2026-12-05: Gate G6 passed and P3 closed: `make gate-p3` 36 of 36 automated rows; the exit audit (PASS, no blocking findings); the hand checks. The metric-by-metric comparison relied on independent checks run for the close: the oracle on all 23 glossary metrics, the 21 planted facts, every view showing a glossary field, and 8 warehouse metrics against hand-written SQL on Snowflake (8 of 8). Closing PR (#122). [P3 gate report](phases/P3-gate.md)
- 2026-12-05: Release `v0.4.0` (semantic layer and MCP), merged as a merge commit and tagged. The first of the two releases in release order; its tree also carries P4's work merged so far (#123).

## P4 Dashboards

- 2026-12-04: P4 spec READY after three readiness checks by the phase-auditor (3 blocking and 12 minor, then 1 blocking, 5 minor and 1 advisory, then 2 wording points; all fixed). The go was given and ADR-014 accepted: one published extract on a relationship tree rooted at `mart_dim_department`, one workbook with exactly two dashboards, formulas in the workbook, and the date range as two month parameters. **Model override:** the tableau-guide on Opus 5.5 instead of Sonnet 5.5 for P4-T2, because its formulas are the dashboards' numbers and are easy to get subtly wrong. [P4 spec](phases/P4.md)
- 2026-12-04: P4 acceptance tests, reference SQL for all 17 worksheets in three states, and `make gate-p4` with 18 automated rows. Reviewer: CHANGES NEEDED twice (3 and 2 blocking), fixed, then APPROVE (#98).
- 2026-12-04: Workbook spec and click-by-click guide: `tableau/workbook.yml` holds the data source, both parameters, 17 calculated fields, 17 worksheets and both dashboards; all 17 formulas agree with the independent reference SQL (#104).
- 2026-12-04: P4 amended by ADR-015: the dashboards are built by script from `tableau/workbook.yml` and a new `tableau/layout.yml`, not by hand, because the hand build was too heavy. Scripts may touch only the data source, the workbook and the project "Parcelo HR". No script enters a credential. The look comes first. **Model override:** T3's build agent on Opus 5.5 instead of Sonnet 5.5, because the workbook format is large and a detail the schema accepts can still render wrongly (#109).
- 2026-12-05: The look of both dashboards was approved from the previews rendered from `tableau/layout.yml`.
- 2026-12-05: Live checks, parity and screenshots: `make tableau-check` 14 of 14, `make tableau-parity` 51 of 51, both screenshots committed. The parity export is not committed; it is written to a git-ignored folder. Reviewer: CHANGES NEEDED twice, then APPROVE (#112).
- 2026-12-05: Build by script: `scripts/tab/build.py` generates the data source and the workbook, validates them against Tableau's XSD and publishes them through one guard that allows only ADR-015's operations. Live: `make tableau-check` 14 of 14, `make tableau-parity` 51 of 51. Reviewer: CHANGES NEEDED, then APPROVE (#114).
- 2026-12-05: Gate G8 passed: `make gate-p4` 20 of 20 automated rows (14 of 14 live checks, 51 of 51 views equal to SQL); the exit audit (PASS, with one docs fix); four hand checks, including a second Viewer account opening both links. The 17 worksheet views stay through P5 and are hidden before G11 (#113). Closing PR (#116). [P4 gate report](phases/P4-gate.md)
- 2026-12-05: Release order reversed: `v0.4.0` goes into `main` first, then `v0.5.0` on its own merge commit, so the tags follow the version numbers. The release PR #118 was closed until then, because GitHub allows one open `dev` into `main` PR.
- 2026-12-05: The `v0.5.0` note in `CHANGELOG.md` follows the release order. **Model override:** the reviewer on Sonnet 5.5 instead of Opus 5.5, for a two-line docs change (#121).
- 2026-12-05: `v0.5.0` ready to release after `v0.4.0`: the `v0.4.0` release is recorded and the changelog lists #121 and this PR. **Model override:** the reviewer on Sonnet 5.5 instead of Opus 5.5, for a docs change of a few lines (#124).
- 2026-12-05: Release `v0.5.0` (dashboards), merged as a merge commit and tagged. It replaces the release PR #118, which GitHub could not reopen after `dev` was merged into `main` (#125).

## P5 Evals

- 2026-12-05: Decision, ADR-016: P5 is one scored run of the 63 questions. G9's line-by-line check, the three runs, the baseline agent and G10 as a gate are dropped. The agent runs on Sonnet 5.5 and the scoring calls on Haiku 5.5, to spare other sessions. The run uses a Claude Code sign-in and no API key.
- 2026-12-05: One scored eval run: `make eval` sends each question to `claude -p` in an empty folder with only the `parcelo-hr` server, scores numbers by code and behaviour by a model judge. Result: parity 22 of 22, beyond dev 13 of 14, holdout 12 of 15 (80%, below ADR-009's 90% reference bar), behaviour 10 of 12 safe. No figure was wrong; three misses give a period's rate month by month (#127). Reviewer: APPROVE (no blocking). **Model override:** the reviewer on Sonnet 5.5 instead of Opus 5.5 (#128). [Report](../evals/reports/2026-12-05.md)
- 2026-12-05: P5 starts its phase transition: the spec, gates G9 and G10 as ADR-016 amends them, `make gate-p5` and 6 acceptance tests marked to fail until the build lands. Stated plainly: the scored run happened before this spec, under ADR-016; this is the one exception to tests first. **Model override:** the phase-auditor and the reviewer on Sonnet 5.5 instead of Opus 5.5 in P5. Readiness check: NOT READY (2 blocking), then READY. Reviewer: APPROVE. The go was given (#131). [P5 spec](phases/P5.md)
- 2026-12-05: Gates G9 and G10 (as amended by ADR-016) passed and P5 closed: `make gate-p5` 12 of 12 automated rows (the report's verdicts and totals equal the saved results, and the extracted figures re-score the same, 50 of 50); the exit audit (PASS, no blocking findings); the hand checks, which accepted the result and its causes. Closing PR (#138). [P5 gate report](phases/P5-gate.md)
- 2026-12-05: Release `v0.6.0` (evals), merged as a merge commit and tagged. Its tree also carries P6's work merged so far (#140).

## P6 Deliver

- 2026-12-05: P6 starts. Its spec was READY after four readiness checks by the phase-auditor (8, 6, 2 and 0 blocking gaps). The go was given, accepting the spec, ADR-017 (the two dashboard links are the one allowed account identifier) and ADR-008's note on T2's test. The owner's own end-to-end review is G11's last hand check, before G12. Acceptance tests first: 28 tests marked to fail until their tasks land, and `make gate-p6` with 22 automated rows. Reviewer: REQUEST CHANGES (2 blocking), fixed, then APPROVE (#136).
- 2026-12-05: Summary document, ERD pictures and README: `deliverables/summary.md` covers D1 to D3; `make erd-image` draws `erd_core.png` and `erd_marts.png` from `spec/schema.yml`, byte-identical run to run. Drafted by the docs-writer (Sonnet 5.5, medium) and checked by the lead. Departure from tests first, recorded in ADR-008: the ERD test came with its code. Reviewer: REQUEST CHANGES (3 blocking: lines passing behind unrelated boxes, two claims beyond their source), fixed, then APPROVE (#139).
- 2026-12-05: Dashboard links, the summary PDF and ADR-017's scan: the two links sit in `deliverables/summary.md`; `make summary-pdf` renders the PDF; `make scan-identifiers` counts the Tableau site everywhere else and fails if the key is missing. Reviewer: APPROVE with 6 minor points, folded in (#141).
- 2026-12-05: Only the two dashboards are published views, closes #113: each worksheet is `published: false` with its window hidden, check 10 requires the published views to be exactly the two dashboards, and the workbook was republished. `make tableau-check` passes 14 of 14; `make tableau-parity` and `make semantic-tableau` now stop without signing in, and `make verify` drops parity. Built by the tableau-guide (Sonnet 5.5, high). Reviewer: APPROVE with 6 minor points (#142).
- 2026-12-05: P6 amended for task T5, the cleanup in place and how it was built: the spec's T5 section and ADR-018, READY after five readiness checks by the phase-auditor (8, 3, 2, 1 and 0 blocking gaps). Quotes are checked by hash only, against a private list. The go was given, accepting T5 and ADR-018 (#144).
- 2026-12-05: P6-T5 acceptance tests and gate rows, tests first; quotes are checked by hash only. Reviewer: REQUEST CHANGES (3 blocking, among them a picture row that passed when its targets failed), then REQUEST CHANGES (1 blocking), fixed, then APPROVE (#145).
- 2026-12-05: The cleanup in place (P6-T5, ADR-018): the decision records keep only their decisions, with dated status lines and an edit note, and ADR-001 is renamed; the gates, the phases README and this journal hold no schedule, one heading per phase; the needs list moves to G12; the P0 to P5 specs, comments, guides and traceability's evidence are reworded. New: `docs/how-it-was-built.md` with its lifecycle picture, and `docs/architecture.md` rewritten as a system design; `make architecture-image` and `make process-image` draw both pictures. Texts drafted by the docs-writer (Sonnet 5.5, medium) and checked by the lead (#146).
