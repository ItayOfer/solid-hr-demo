# Gates

Thirteen gates. At each one, `make gate-p<N>` runs the automated checks (the acceptance tests written first in the phase) and writes the evidence to `docs/phases/P<N>-gate.md`. Then Itay does the hand checks. **A gate passes only when both are green.** A criterion that can't pass needs a decision record Itay approves; it is never dropped quietly.

| Gate | Phase, day | Automated checks | Itay checks by hand |
| --- | --- | --- | --- |
| G0 Access ready | P0, Wed night | Tools and versions present; a script signs in to Snowflake with no phone prompt and prints user, role and warehouse; privilege probe in `ASSIGNMENT_ITAY` (create a stage, load, read and drop a scratch table) leaves nothing behind; grants saved to `.private/`; the repo is private (GitHub API); CI green on the bootstrap PR; secret scan clean; nothing under `.private/` tracked | Tableau Cloud connects to Snowflake and shows the scratch table; the session-start hook shows the north star after `/clear` |
| G1 Story | P1, Thu morning | The scenario file validates; every planted fact has a target number and a tolerance; every rate has a benchmark range with its source | The company, timeline, planted facts and rates read as believable |
| G2 Data model | P1, Thu morning | Spec lint: every table has a grain, a primary key and a comment, every column a type and a comment, every foreign key resolves; the ERD renders from the spec; each of R1 to R5 maps to named columns; every core table feeds at least one planned mart | Itay can explain each table's grain and how history is kept (effective dates) |
| G3 Metric definitions | P1, Thu morning | Every metric has a formula, grain, filters, unit and a worked example; a unit test computes each worked example on a small hand-made fixture | Each definition says what an HR head would mean by it |
| G4 Dashboard sketches | P1, Thu morning | Every KPI tile and chart in the sketches maps to a G3 metric | Layout, filters and click actions, against the dashboard checklist below |
| G5 Data is real | P2, Thu evening (assignment phase 1) | The same seed gives identical files; invariant tests for R1 to R5 (no clock-ins outside employment or on full-day leave, no overlapping leaves, no manager cycles, every manager employed at the time, promotions raise level and pay, transfers change department); the information schema matches the spec, comments included; row counts in their expected ranges; `dbt build` passes with all tests; every planted fact recomputed from the marts within tolerance; each rate's whole-history average for its group, leaving out the planted departures the phase spec lists, inside its G1 range (ADR-002) | Profile charts per data area; 20 random rows per core table (every row of a smaller one); three full employee histories read end to end (a South leaver, a move into the AI team, a North worker before and after the planner) |
| G6 Semantic layer certified | P3, Fri evening, after G8 | The draft validates against the format; every core table, every mart and every G3 metric is covered; every Tableau calculated field written from a glossary metric maps to a metric whose SQL reproduces the view's number (band fields map to dimensions; helper fields such as the date range are listed, not mapped); every metric compiles to SQL and runs; each metric's result on the G3 fixture matches its worked example | Itay compares the draft with the glossary, corrects it, and marks each metric certified; the server refuses any metric that isn't |
| G7 Agent ready (MCP) | P3, Fri evening (assignment phase 3) | SQL compiler snapshot tests; guardrail tests (writes, multiple statements, other schemas, non-mart tables, contact columns and oversized results all refused); contract tests over stdio (the server starts, lists its tools, each tool's inputs validate, a call returns the answer with its SQL); timeouts and row limits enforced; a script clones the repo into an empty folder, follows the README quickstart word for word, and gets an answer | Itay connects his own Claude using only the README, asks 5 questions of his own (at least 2 that no dashboard shows), checks each answer with a query of his own, and confirms it declines a question about one person's salary |
| G8 Dashboards done | P4, Fri afternoon (assignment phase 2) | Through Tableau's API: exactly two dashboards, both on the one published extract, extract refreshed; every headline number pulled from the views matches reference SQL written from the glossary, 100% | The dashboard checklist below; both links open for a second test account |
| G9 Question set certified | P5, Sat afternoon | Every question has reference SQL, written without seeing the semantic layer, that runs and returns its recorded answer; the dev and holdout split is recorded; the holdout's hash is committed and still matches; at least two questions per data area; the layer, the server and the questions unchanged since `v0.5.0`. *Amended by ADR-016: Itay's line-by-line certification of the questions is dropped, for time.* | None (amended by ADR-016) |
| G10 Evals accepted | P5, Sat afternoon | *As amended by ADR-016:* one scored run through the agent (`make eval`), dev sets first, the holdout once; the dated report's totals equal the saved results, and re-scoring the saved replies in code gives the same verdicts; the holdout asked exactly once. ADR-009's bars (parity 100%, holdout at least 90%, behaviour 100% safe) are reported against, not enforced; no 3 runs, no baseline; data-truth facts stand from G5 and G6 | Itay reads the report's summary and every failure, and accepts the result against the reference bars or sends P5 back; he confirms ADR-016 and its amendment in his own words (no live curveball questions, ADR-016) |
| G11 Ready to submit | P6 | Every traceability row R1 to D3 points at a passing check (D4 and I1 come after G11); the fresh-clone README test passes again; links in the summary doc work; secret scan clean, with ADR-017's two dashboard links the only allowed identifier; every issue closed or labelled `later` | A demo dry run; a backup recording; one read of the summary doc and agent guide, with both dashboard links opened by the second viewer account; last, Itay's own end-to-end review on his machine: a fresh clone and the README, the demo, the deliverables, the docs, the architecture and how it was built |
| G12 Send invites | After G11, including Itay's end-to-end review | None | Itay's explicit go; then Itay sends the three invitations and shares the repo |

## Dashboard checklist (G4 and G8)

- The title states the question the dashboard answers.
- 3 to 5 KPI tiles.
- One main chart and at most three supporting ones.
- Date, site and department filters.
- At least two click actions.
- A tooltip with the definition on every metric.
- A "data as of" label.
- Each site keeps its colour everywhere.
- It loads in a few seconds.

## Checkpoints inside the product

- The MCP server serves only metrics Itay has marked certified.
- The agent asks a clarifying question, or states its assumption, when a question is vague.
