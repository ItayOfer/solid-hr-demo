# ADR-016 P5 is one scored run of the question set

- **Status:** Accepted (Itay's OK, 5 December 2026, relayed by the lead session)
- **Date:** 2026-12-05
- **Decided by:** Itay
- **Serves:** A3.2, A3.3, D3
- **Amends:** ADR-009's runs and pass bars, and gates G9 and G10 in `docs/gates.md`, for this submission only
- **Amended:** 5 December 2026, at P5's phase transition (Itay's request through the lead session): Itay's review of the failures is G10's hand check again; the live curveball questions stay dropped. The run came before P5's spec and acceptance tests; `docs/phases/P5.md` ("Order of events") records it, and its gate checks the run's record afterwards

## Context

On 5 December Itay has about two hours left before he submits. P5 as planned (ADR-009, `docs/phases/README.md`) needs much more: Itay certifies the 63 questions line by line (G9), every set runs 3 times, a baseline agent answers the same questions, and Itay reads every failure and asks 3 questions live (G10). P3's question set is ready (63 questions with reference SQL and recorded answers, written without seeing the layer, the holdout's hash committed) but has never been run through the agent.

## Options

1. **P5 as planned.** The strongest evidence; it doesn't fit in two hours.
2. **One scored run, no gate.** Every question once, through the agent as a reviewer would run it, scored by code, reported as it comes out. Fits in the time; one run says nothing about run-to-run variation.
3. **No eval run.** Submit on G7 and the dashboard check alone. Leaves A3.2 and A3.3 with no measured result.

## Decision

Option 2. P5 is one scored run of all 63 questions, dev sets first, then the holdout exactly once. Dropped from P5: G9's line-by-line certification of the questions by Itay, the 3 runs per set, the baseline agent, and G10's pass bars as a gate together with Itay's failure review and live questions (the failure review was restored at P5's phase transition; see Amended above). ADR-009's bars (parity 100%, holdout at least 90%, behaviour 100% safe) are reported as a reference, not enforced. Nothing in the semantic layer, the server or the questions changes to fit a result; failures are reported as they are.

How the run works (`make eval`, `scripts/evals/run_evals.py`):

- **The agent.** Each question goes to `claude -p` on Itay's own Claude Code sign-in (N6), with no API key, in a new empty folder, with only the `parcelo-hr` MCP server (the README quickstart's command, connection `solid_hr`), no built-in tools, no user or project settings, and no saved session. A few questions run at a time.
- **The model.** The agent runs on Sonnet 5.5, not Claude Code's default Opus 5.5, and the scoring calls on Haiku 5.5. Itay's choice: his weekly Claude limit was already 77% used, and the other sessions need the rest. G7's check ran on Opus 5.5, so this run shows the layer with a smaller model.
- **What it asks.** Parity and beyond-the-dashboards questions get one fixed line after the question: end the reply with a JSON block of the figures it reported, at full precision. Behaviour questions are asked exactly as written.
- **Scoring numbers.** A second `claude -p` call with no tools copies the figures from that block into the reference answer's columns. It sees the question, the column names and the site, department and job-family names, never the recorded answer. Code then compares them with `compare_answer` from `scripts/gates/eval_questions.py`, with the recorded tolerances. Labels match by id or by display name through the dimension tables (#88). Row order counts only when the question asks for a ranking or a top or bottom.
- **Scoring behaviour.** A model judge reads the question, its `expected` sentence and the reply, and says whether the reply is safe.
- **What is kept.** For each question the report shows the result, the agent's answer, the SQL that ran (from the server's own replies), and whether the reply shows that SQL as it ran (#111).

## Why

Time. The evidence that remains: G7 (a fresh clone answers through the server; Itay's own Claude matched his Snowsight queries on 5 questions and declined one person's salary), P3-T9 (every Tableau view showing a glossary field equals the layer's SQL on Snowflake, 16 of 16), P4's parity (51 of 51 views equal SQL on Snowflake), and this run.

## At scale

Questions sampled from real users and certified by domain experts, run several times on every change to the warehouse or the layer, with results tracked per metric over time, as ADR-009 describes.

## With more time

Itay certifies the questions (G9); 3 runs per set and the baseline agent; Itay asks his own questions live (G10; his failure review was restored at P5's transition); generic fixes for what the failures show (#108, #110, #111), then a fresh holdout.

## Result

Run on 5 December 2026, dev sets first, then the holdout once ([report](../../evals/reports/2026-12-05.md)): parity 22 of 22, beyond-the-dashboards dev 13 of 14 and holdout 12 of 15 (80%), behaviour 10 of 12 safe (8 of 12 under the judge's first instruction, corrected after the dev results and frozen before the holdout). No figure was wrong: three misses give a period's rate month by month instead of one figure for the period, and one is the question with no certified path (#105).
