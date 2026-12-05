# P3 gate report

Written by `make gate-p3` (`scripts/gates/gate_p3.py`); do not edit by hand.
Criteria and commands: `docs/phases/P3.md`. Hand checks are listed, not run.

- Run: 2026-12-05 14:32 IST
- Commit: `dbe076e` on `dev`
- Result: **PASS**, 36 of 36 automated rows pass

## Summary

```text
T1.1 pass  lint and unit tests pass
T1.2 pass  PR from test/p3-acceptance merged into dev, CI green
T1.3 pass  at least 9 issues in milestone P3
T1.4 pass  no expected-failure marks left in tests/semantic and tests/evals
T1.5 pass  ADR-013 accepted
T1.6 pass  nothing private or secret tracked
T1.7 pass  no leaks in the full history
T1.8 pass  the acceptance PR shows its first gate run failing
T1.9 pass  no account identifier anywhere public, this report included
T1.10 pass  the gate's own checks pass their unit tests
T2.1 pass  G6: the layer format, its validator and its certification hash
T2.2 pass  G6, G7: the compiler reproduces the worked examples and the oracle; snapshot tests
T2.3 pass  PR from feat/p3-t2-layer-compiler merged into dev, CI green
T3.1 pass  G7: guardrails refuse writes, multiple statements, other schemas, non-mart tables, protected columns and oversized results; the CLI
T3.2 pass  G7: timeouts, row limits, the query tag and session settings on Snowflake
T3.3 pass  PR from feat/p3-t3-guardrails merged into dev, CI green
T4.1 pass  the question set follows the format and the counts, reads only marts, hash committed
T4.2 pass  every reference SQL returns its recorded answer
T4.3 pass  PR from feat/p3-t4-questions merged into dev, CI green
T5.1 pass  G6: the inputs are clean, the build reproducible, the layer valid and complete
T5.2 pass  introspection reproduces the committed inputs
T5.3 pass  G6: every metric compiles to SQL and runs on Snowflake
T5.4 pass  G6: the 21 planted facts, compiled from the layer, equal the truth values
T5.5 pass  PR from feat/p3-t5-builder merged into dev, CI green
T6.1 pass  G6, G7: contract tests over stdio; only certified metrics served
T6.2 pass  G7: the server answers over stdio on Snowflake
T6.3 pass  PR from feat/p3-t6-server merged into dev, CI green
T7.1 pass  the README quickstart and the package README
T7.2 pass  G7: a fresh clone follows the README word for word and gets an answer
T7.3 pass  PR from feat/p3-t7-quickstart merged into dev, CI green
T7.4 hand  hand check, see G7 (item 2): Itay's own Claude, five questions, one salary declined
T8.1 hand  hand check, see G6 (item 1): Itay reviews, corrects and certifies the layer
T8.2 pass  G6: the certified layer equals the oracle; every glossary metric certified
T8.3 pass  G6: every glossary metric certified with a matching hash
T8.4 pass  PR from chore/p3-t8-certify merged into dev, CI green
T9.1 pass  G6: the Tableau input is clean and every calculated field is mapped
T9.2 pass  G6: every mapped calculated field reproduces its views' numbers
T9.3 pass  PR from feat/p3-t9-tableau-input merged into dev, CI green
```

## Details

### T1.1 pass

- Criterion: lint and unit tests pass
- Command: `make lint test`

```text
exit 0
uv run ruff check .
All checks passed!
uv run ruff format --check .
… 59 lines omitted …
tests/test_load_raw.py ...................                               [ 77%]
tests/test_qa_p2.py .................                                    [ 80%]
tests/test_run_dbt.py .......................                            [ 83%]
tests/test_tab_build.py ................................................ [ 91%]
..............                                                           [ 93%]
tests/test_tab_tools.py ........................................         [100%]

=============================== warnings summary ===============================
tests/test_tab_build.py::test_guard_allows_exactly_the_adr_operations
  ~/dev/solid-hr-demo/.venv/lib/python3.12/site-packages/tableauserverclient/server/request_options.py:381: SyntaxWarning: invalid escape sequence '<set>'
    ``Rock\, Paper\, Scissors`` matches data value ``Rock, Paper,

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========== 628 passed, 6 deselected, 1 warning in 127.88s (0:02:07) ===========
```

### T1.2 pass

- Criterion: PR from test/p3-acceptance merged into dev, CI green
- Command: `gh pr view PR(test/p3-acceptance) --json state,baseRefName; gh pr checks PR(test/p3-acceptance)`

```text
PR #84: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.3 pass

- Criterion: at least 9 issues in milestone P3
- Command: `gh issue list --repo ItayOfer/solid-hr-demo --milestone P3 --state all --json number --jq 'length'`

```text
9
```

### T1.4 pass

- Criterion: no expected-failure marks left in tests/semantic and tests/evals
- Command: `grep -rl 'pytest.mark.xfail' tests/semantic tests/evals | wc -l`

```text
files still marked xfail in tests/semantic and tests/evals: 0
```

### T1.5 pass

- Criterion: ADR-013 accepted
- Command: `grep -c '\*\*Status:\*\* Accepted' docs/decisions/ADR-013-semantic-layer.md`

```text
ADR-013 accepted lines: 1
```

### T1.6 pass

- Criterion: nothing private or secret tracked
- Command: `make -s check-tracked`

```text
exit 0
OK: nothing private or secret is tracked.
```

### T1.7 pass

- Criterion: no leaks in the full history
- Command: `gitleaks git --redact --no-banner .`

```text
exit 0
2:35PM INF 279 commits scanned.
2:35PM INF scanned ~9089151 bytes (9.09 MB) in 1.4s
2:35PM INF no leaks found
```

### T1.8 pass

- Criterion: the acceptance PR shows its first gate run failing
- Command: `gh pr view PR(test/p3-acceptance) --json body --jq .body | grep -cE '^(T2\.1|T3\.1|T4\.1|T5\.1|T6\.1|T7\.1|T8\.2|T9\.1) fail'; … | grep -c 'exit 1'`

```text
PR #84: failing first-run rows shown: 8; lines with exit 1: 2
```

### T1.10 pass

- Criterion: the gate's own checks pass their unit tests
- Command: `uv run pytest tests/semantic/test_p3_gatetools.py -q | tail -n 1  → 4 passed`

```text
4 passed in 0.10s
```

### T2.1 pass

- Criterion: G6: the layer format, its validator and its certification hash
- Command: `uv run pytest tests/semantic/test_p3_layer.py -q | tail -n 1  → 6 passed`

```text
6 passed in 1.95s
```

### T2.2 pass

- Criterion: G6, G7: the compiler reproduces the worked examples and the oracle; snapshot tests
- Command: `uv run pytest tests/semantic/test_p3_compiler.py -q | tail -n 1  → 7 passed`

```text
7 passed in 2.64s
```

### T2.3 pass

- Criterion: PR from feat/p3-t2-layer-compiler merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t2-layer-compiler) --json state,baseRefName; gh pr checks PR(feat/p3-t2-layer-compiler)`

```text
PR #89: ["MERGED","dev"]; gh pr checks exit 0
```

### T3.1 pass

- Criterion: G7: guardrails refuse writes, multiple statements, other schemas, non-mart tables, protected columns and oversized results; the CLI
- Command: `uv run pytest tests/semantic/test_p3_guard.py tests/semantic/test_p3_cli.py -q | tail -n 1  → 12 passed`

```text
12 passed in 0.27s
```

### T3.2 pass

- Criterion: G7: timeouts, row limits, the query tag and session settings on Snowflake
- Command: `uv run pytest tests/semantic/test_p3_warehouse_live.py -m snowflake -q < /dev/null | tail -n 1  → 4 passed`

```text
4 passed in 13.94s
```

### T3.3 pass

- Criterion: PR from feat/p3-t3-guardrails merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t3-guardrails) --json state,baseRefName; gh pr checks PR(feat/p3-t3-guardrails)`

```text
PR #86: ["MERGED","dev"]; gh pr checks exit 0
```

### T4.1 pass

- Criterion: the question set follows the format and the counts, reads only marts, hash committed
- Command: `uv run pytest tests/evals/test_p3_questions.py -q | tail -n 1  → 5 passed`

```text
5 passed in 0.29s
```

### T4.2 pass

- Criterion: every reference SQL returns its recorded answer
- Command: `make -s eval-questions < /dev/null  → questions: N ok of N`

```text
exit 0; last line: questions: 51 ok of 51
ok parity_01
ok parity_02
ok parity_03
… 35 lines omitted …
ok beyond_holdout_03
ok beyond_holdout_04
ok beyond_holdout_05
ok beyond_holdout_06
ok beyond_holdout_07
ok beyond_holdout_08
ok beyond_holdout_09
ok beyond_holdout_10
ok beyond_holdout_11
ok beyond_holdout_12
ok beyond_holdout_13
ok beyond_holdout_14
ok beyond_holdout_15
questions: 51 ok of 51
```

### T4.3 pass

- Criterion: PR from feat/p3-t4-questions merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t4-questions) --json state,baseRefName; gh pr checks PR(feat/p3-t4-questions)`

```text
PR #87: ["MERGED","dev"]; gh pr checks exit 0
```

### T5.1 pass

- Criterion: G6: the inputs are clean, the build reproducible, the layer valid and complete
- Command: `uv run pytest tests/semantic/test_p3_builder.py -q | tail -n 1  → 8 passed`

```text
8 passed in 4.41s
```

### T5.2 pass

- Criterion: introspection reproduces the committed inputs
- Command: `make -s semantic-inputs < /dev/null; git status --porcelain semantic/inputs | wc -l`

```text
make -s semantic-inputs: exit 0; changed files: 0

untracked files removed from semantic/: none
12:36:00  Running with dbt=1.12.8
12:36:00  Registered adapter: snowflake=1.12.6
12:36:00  Performance info: pipeline/target/perf_info.json
introspect dbt: 41 models -> semantic/inputs/dbt.json
introspect warehouse: 55 objects -> semantic/inputs/warehouse.json
```

### T5.3 pass

- Criterion: G6: every metric compiles to SQL and runs on Snowflake
- Command: `make -s semantic-live < /dev/null  → metrics: N ok of N`

```text
exit 0; last line: metrics: 31 ok of 31
ok absence_rate_weekly
ok avg_pay_change_pct
ok avg_span_of_control
… 15 lines omitted …
ok promotions
ok sick_days_per_employee_month
ok sum_budget_usd
ok sum_budget_variance_usd
ok sum_scheduled_hours_employee_month
ok sum_sick_leave_days
ok sum_unpaid_leave_days
ok sum_vacation_leave_days
ok transfers
ok turnover_rate
ok vacation_days_per_employee_year
ok voluntary_turnover_rate
ok worked_hours
metrics: 31 ok of 31
```

### T5.4 pass

- Criterion: G6: the 21 planted facts, compiled from the layer, equal the truth values
- Command: `make -s layer-facts < /dev/null | grep -c '^pass fact '  → 21`

```text
exit 0; pass fact lines: 21 of 21
pass fact headcount_jan_2023: 830.0000 (truth 830.0000)
pass fact headcount_dec_2023: 860.0000 (truth 860.0000)
pass fact sick_days_winter_2023_24: 0.3200 (truth 0.3200)
… 6 lines omitted …
pass fact north_peak_overtime_2024: 4.5000 (truth 4.5000)
pass fact south_peak_overtime_2024: 9.4422 (truth 9.4422)
pass fact south_voluntary_turnover_2024: 0.0248 (truth 0.0248)
pass fact south_voluntary_turnover_jan_feb_2025: 0.0757 (truth 0.0757)
pass fact north_voluntary_turnover_jan_feb_2025: 0.0260 (truth 0.0260)
pass fact manager_teams_voluntary_turnover_q1_2025: 0.1368 (truth 0.1368)
pass fact south_voluntary_turnover_q1_2025: 0.0601 (truth 0.0601)
pass fact streak_no_promotion_voluntary_turnover_jan_feb_2025: 0.1494 (truth 0.1494)
pass fact south_peak_overtime_2025: 4.8000 (truth 4.8000)
pass fact south_voluntary_turnover_2026: 0.0250 (truth 0.0250)
pass fact south_missing_clock_out_baseline_2024: 0.0080 (truth 0.0080)
pass fact south_missing_clock_out_after_replacement: 0.0600 (truth 0.0600)

21 of 21 facts match from the layer.
```

### T5.5 pass

- Criterion: PR from feat/p3-t5-builder merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t5-builder) --json state,baseRefName; gh pr checks PR(feat/p3-t5-builder)`

```text
PR #93: ["MERGED","dev"]; gh pr checks exit 0
```

### T6.1 pass

- Criterion: G6, G7: contract tests over stdio; only certified metrics served
- Command: `uv run pytest tests/semantic/test_p3_server.py -q | tail -n 1  → 10 passed`

```text
10 passed in 6.03s
```

### T6.2 pass

- Criterion: G7: the server answers over stdio on Snowflake
- Command: `uv run pytest tests/semantic/test_p3_server_live.py -m snowflake -q < /dev/null | tail -n 1  → 2 passed`

```text
2 passed in 5.60s
```

### T6.3 pass

- Criterion: PR from feat/p3-t6-server merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t6-server) --json state,baseRefName; gh pr checks PR(feat/p3-t6-server)`

```text
PR #99: ["MERGED","dev"]; gh pr checks exit 0
```

### T7.1 pass

- Criterion: the README quickstart and the package README
- Command: `uv run pytest tests/semantic/test_p3_readme.py -q | tail -n 1  → 3 passed`

```text
3 passed in 0.02s
```

### T7.2 pass

- Criterion: G7: a fresh clone follows the README word for word and gets an answer
- Command: `make -s fresh-clone < /dev/null`

```text
exit 0; answer line: True
cloned dev into $TMP/solid-hr-demo
ran: uv sync --frozen  (exit 0)
server: uv run --frozen --directory $TMP/solid-hr-demo semantic-mcp serve --connection <connection>
answer: 830
sql: SELECT COALESCE(COUNT(*), 0) AS value FROM mart_fct_employee_month WHERE is_active_at_month_end AND month_start_date = CAST('<set>' AS DATE)

warning: `VIRTUAL_ENV=~/dev/solid-hr-demo/.venv` does not match the project environment path `.venv` and will be ignored; use `--active` to target the active en
semantic-mcp serve: 31 certified metrics from parcelo_hr
Proxy configuration: using environment variable proxy settings
failed to load region from IMDS err=failed to load IMDS session token: dispatch failure: io error: error sending request for url (http://169.254.169.254/latest/
failed to load region from IMDS err=failed to load IMDS session token: dispatch failure: io error: error sending request for url (http://169.254.169.254/latest/
```

### T7.3 pass

- Criterion: PR from feat/p3-t7-quickstart merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t7-quickstart) --json state,baseRefName; gh pr checks PR(feat/p3-t7-quickstart)`

```text
PR #106: ["MERGED","dev"]; gh pr checks exit 0
```

### T8.2 pass

- Criterion: G6: the certified layer equals the oracle; every glossary metric certified
- Command: `uv run pytest tests/semantic/test_p3_certified.py -q | tail -n 1  → 2 passed`

```text
2 passed in 1.97s
```

### T8.3 pass

- Criterion: G6: every glossary metric certified with a matching hash
- Command: `uv run semantic-mcp validate --certified | grep -c '^certified '  → at least 23`

```text
exit 0; certified lines: 31
certified absence_rate_weekly
certified avg_pay_change_pct
certified avg_span_of_control
… 14 lines omitted …
certified promotion_rate
certified promotions
certified sick_days_per_employee_month
certified sum_budget_usd
certified sum_budget_variance_usd
certified sum_scheduled_hours_employee_month
certified sum_sick_leave_days
certified sum_unpaid_leave_days
certified sum_vacation_leave_days
certified transfers
certified turnover_rate
certified vacation_days_per_employee_year
certified voluntary_turnover_rate
certified worked_hours
```

### T8.4 pass

- Criterion: PR from chore/p3-t8-certify merged into dev, CI green
- Command: `gh pr view PR(chore/p3-t8-certify) --json state,baseRefName; gh pr checks PR(chore/p3-t8-certify)`

```text
PR #103: ["MERGED","dev"]; gh pr checks exit 0
```

### T9.1 pass

- Criterion: G6: the Tableau input is clean and every calculated field is mapped
- Command: `uv run pytest tests/semantic/test_p3_tableau.py -q | tail -n 1  → 2 passed`

```text
2 passed in 0.15s
```

### T9.2 pass

- Criterion: G6: every mapped calculated field reproduces its views' numbers
- Command: `make -s semantic-tableau < /dev/null  → fields: N ok of N; semantic/ unchanged`

```text
exit 0; last line: fields: 16 ok of 16
introspect tableau: wrote semantic/inputs/tableau.json: 2 dashboards, 17 worksheets, 17 calculated fields (2 band, 9 glossary, 6 helper)
ok Absence rate (weekly) absence_sparkline: 218 rows
ok Absence rate (weekly) absence_tile: 2 rows
… 4 lines omitted …
ok Headcount headcount_tile: 2 rows
ok Hires hires_tile: 2 rows
ok Late-arrival rate late_tile: 2 rows
ok Leavers exits_tile: 2 rows
ok Missing clock-out rate missing_clock_outs_by_week_site: 659 rows
ok Missing clock-out rate missing_tile: 2 rows
ok Voluntary turnover rate (monthly) risk_matrix: 18 rows
ok Voluntary turnover rate (monthly) turnover_by_manager: 112 rows
ok Voluntary turnover rate (monthly) turnover_by_month_site: 200 rows
ok Voluntary turnover rate (monthly) turnover_tile: 2 rows
fields: 16 ok of 16
changed files in semantic/: 0

untracked files removed from semantic/: none
```

### T9.3 pass

- Criterion: PR from feat/p3-t9-tableau-input merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t9-tableau-input) --json state,baseRefName; gh pr checks PR(feat/p3-t9-tableau-input)`

```text
PR #119: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.9 pass

- Criterion: no account identifier anywhere public, this report included
- Command: `make -s scan-identifiers < /dev/null`

```text
exit 0
tracked files: 0
gate report docs/phases/P0-gate.md: 0
gate report docs/phases/P1-gate.md: 0
gate report docs/phases/P2-gate.md: 0
gate report docs/phases/P3-gate.md: 0
gate report docs/phases/P4-gate.md: 0
commit messages: 0
pull requests: 0
pull request review comments: 0
issues: 0
no account identifier found
```
