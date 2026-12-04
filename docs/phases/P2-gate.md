# P2 gate report

Written by `make gate-p2` (`scripts/gates/gate_p2.py`); do not edit by hand.
Criteria and commands: `docs/phases/P2.md`. Hand checks are listed, not run.

- Run: 2026-12-04 12:33 IST
- Commit: `b4f9e04` on `docs/p2-close`
- Result: **PASS**, 34 of 34 automated rows pass

## Summary

```text
T1.1 pass  lint and unit tests pass
T1.2 pass  PR from test/p2-acceptance merged into dev, CI green
T1.3 pass  at least 8 issues in milestone P2
T1.4 pass  no expected-failure marks left in tests/data; no disabled dbt test
T1.5 pass  ADR-012 accepted, its result recorded
T1.6 pass  nothing private or secret tracked
T1.7 pass  no leaks in the full history
T1.8 pass  the acceptance PR shows its first gate run failing
T1.9 pass  no account identifier anywhere public, this report included
T1.10 pass  the truth and warehouse checks' own unit tests pass
T1.11 pass  G5 judges rates by their whole-history averages
T2.1 pass  G5: the generator's files follow the contract; its own facts and rates pass
T2.2 pass  G5: the same seed gives identical files
T2.3 pass  the yearly pay review in the spec's comments (#40); ERD and spec tests still pass
T2.4 pass  issues #40 and #41 closed
T2.5 pass  PR from feat/p2-t2-generator merged into dev, CI green
T2.6 hand  hand check: Itay re-checks the salary_adjustment comment change (G2), at T2's PR
T3.1 pass  the loader touches only raw_ tables and refuses another schema
T3.2 pass  every file loaded into its raw_ table, row for row
T3.3 pass  PR from feat/p2-t3-load merged into dev, CI green
T4.1 pass  dbt settings, profile, sources, staging and core models match the spec
T4.2 pass  G5: staging and core build, with every test on them
T4.3 pass  G5: the 14 invariant tests for R1 to R5 pass
T4.4 pass  PR from feat/p2-t4-dbt-core merged into dev, CI green
T5.1 pass  the mart models match the spec
T5.2 pass  G5: dbt build passes with all tests; the 3 consistency tests pass
T5.3 pass  G5: the information schema matches the spec, comments included
T5.4 pass  G5: row counts in their expected ranges
T5.5 pass  G5: every planted fact recomputed from the marts within tolerance
T5.6 pass  G5: every rate's whole-history average inside its G1 range
T5.7 pass  every local check passes
T5.8 pass  PR from feat/p2-t5-dbt-marts merged into dev, CI green
T6.1 pass  the G5 evidence is complete
T6.2 pass  the evidence is reproduced from the warehouse
T6.3 pass  PR from feat/p2-t6-qa merged into dev, CI green
T6.4 hand  hand check, see G5 hand check 1: profile charts per data area
T6.5 hand  hand check, see G5 hand check 2: 20 random rows per core table
T6.6 hand  hand check, see G5 hand check 3: three employee histories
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
… 21 lines omitted …
tests/data/test_p2_truth.py ....                                         [ 47%]
tests/data/test_p2_warehouse_check.py ......                             [ 50%]
tests/spec/test_glossary.py .....                                        [ 52%]
tests/spec/test_scenario.py .......                                      [ 55%]
tests/spec/test_schema_spec.py ..........                                [ 60%]
tests/spec/test_sketches.py .....                                        [ 62%]
tests/test_doctor.py ............                                        [ 68%]
tests/test_gate_evidence.py .....                                        [ 70%]
tests/test_gate_mask.py .....                                            [ 72%]
tests/test_load_raw.py ...................                               [ 81%]
tests/test_qa_p2.py .................                                    [ 89%]
tests/test_run_dbt.py .......................                            [100%]

======================== 218 passed in 82.12s (0:01:22) ========================
```

### T1.2 pass

- Criterion: PR from test/p2-acceptance merged into dev, CI green
- Command: `gh pr view PR(test/p2-acceptance) --json state,baseRefName; gh pr checks PR(test/p2-acceptance)`

```text
PR #51: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.3 pass

- Criterion: at least 8 issues in milestone P2
- Command: `gh issue list --repo ItayOfer/solid-hr-demo --milestone P2 --state all --json number --jq 'length'`

```text
12
```

### T1.4 pass

- Criterion: no expected-failure marks left in tests/data; no disabled dbt test
- Command: `grep -rl xfail tests/data | wc -l; grep -rl 'enabled=false' pipeline/tests | wc -l`

```text
files with xfail in tests/data: 0; disabled dbt tests: 0
```

### T1.5 pass

- Criterion: ADR-012 accepted, its result recorded
- Command: `grep -c '\*\*Status:\*\* Accepted' docs/decisions/ADR-012-data-pipeline.md; grep -c '_Filled at P2-T4' docs/decisions/ADR-012-data-pipeline.md`

```text
ADR-012 accepted lines: 1; result still to fill: 0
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
12:34PM INF 158 commits scanned.
12:34PM INF scanned ~4087556 bytes (4.09 MB) in 560ms
12:34PM INF no leaks found
```

### T1.8 pass

- Criterion: the acceptance PR shows its first gate run failing
- Command: `gh pr view PR(test/p2-acceptance) --json body --jq .body | grep -cE '^(T2\.1|T3\.1|T4\.1|T5\.1|T6\.1) fail'; … | grep -c 'exit 1'`

```text
PR #51: failing first-run rows shown: 5; lines with exit 1: 2
```

### T1.10 pass

- Criterion: the truth and warehouse checks' own unit tests pass
- Command: `uv run pytest tests/data/test_p2_truth.py tests/data/test_p2_warehouse_check.py -q | tail -n 1  → 10 passed`

```text
10 passed in 0.89s
```

### T1.11 pass

- Criterion: G5 judges rates by their whole-history averages
- Command: `grep -c 'whole-history average' docs/gates.md; grep -c 'monthly rates inside' docs/gates.md`

```text
'<set>' lines: 1; '<set>' lines: 0
```

### T2.1 pass

- Criterion: G5: the generator's files follow the contract; its own facts and rates pass
- Command: `uv run pytest tests/data/test_p2_generator.py -q | tail -n 1  → 7 passed`

```text
7 passed in 45.90s
```

### T2.2 pass

- Criterion: G5: the same seed gives identical files
- Command: `make -s data; uv run python -m hr_datagen.generate --out $TMP; diff -r data/out $TMP`

```text
make -s data: exit 0
second run into a temporary folder: exit 0
diff -r data/out <that folder>: exit 0
(identical)
```

### T2.3 pass

- Criterion: the yearly pay review in the spec's comments (#40); ERD and spec tests still pass
- Command: `grep -c 'one per person per year, 0% raises included' spec/schema.yml; uv run python -m hr_datagen.erd --check; uv run pytest tests/spec -q | tail -n 1`

```text
salary_adjustment comments with the yearly-review phrase: 3
hr_datagen.erd --check: exit 0
pytest tests/spec: 27 passed in 2.12s
```

### T2.4 pass

- Criterion: issues #40 and #41 closed
- Command: `gh issue view 40 --json state --jq .state; gh issue view 41 --json state --jq .state`

```text
#40: CLOSED; #41: CLOSED
```

### T2.5 pass

- Criterion: PR from feat/p2-t2-generator merged into dev, CI green
- Command: `gh pr view PR(feat/p2-t2-generator) --json state,baseRefName; gh pr checks PR(feat/p2-t2-generator)`

```text
PR #52: ["MERGED","dev"]; gh pr checks exit 0
```

### T3.1 pass

- Criterion: the loader touches only raw_ tables and refuses another schema
- Command: `uv run pytest tests/data/test_p2_loader.py -q | tail -n 1  → 2 passed`

```text
2 passed in 0.41s
```

### T3.2 pass

- Criterion: every file loaded into its raw_ table, row for row
- Command: `make -s load < /dev/null`

```text
exit 0; matching lines: 14
raw_hr_sites: 4 rows loaded, 4 in file
raw_hr_departments: 14 rows loaded, 14 in file
raw_hr_jobs: 43 rows loaded, 43 in file
raw_hr_employees: 2519 rows loaded, 2519 in file
raw_hr_assignments: 5297 rows loaded, 5297 in file
raw_hr_compensation: 7856 rows loaded, 7856 in file
raw_hr_lifecycle_events: 9890 rows loaded, 9890 in file
raw_hr_public_holidays: 158 rows loaded, 158 in file
raw_time_clock_punches: 1396187 rows loaded, 1396187 in file
raw_leave_types: 3 rows loaded, 3 in file
raw_leave_requests: 17764 rows loaded, 17764 in file
raw_finance_department_budgets: 642 rows loaded, 642 in file
raw_operations_shifts: 706545 rows loaded, 706545 in file
raw_operations_company_events: 7 rows loaded, 7 in file
```

### T3.3 pass

- Criterion: PR from feat/p2-t3-load merged into dev, CI green
- Command: `gh pr view PR(feat/p2-t3-load) --json state,baseRefName; gh pr checks PR(feat/p2-t3-load)`

```text
PR #55: ["MERGED","dev"]; gh pr checks exit 0
```

### T4.1 pass

- Criterion: dbt settings, profile, sources, staging and core models match the spec
- Command: `uv run pytest tests/data/test_p2_dbt_core.py -q | tail -n 1  → 5 passed`

```text
5 passed in 0.40s
```

### T4.2 pass

- Criterion: G5: staging and core build, with every test on them
- Command: `make -s dbt ARGS="build --select path:models/staging path:models/core --exclude tag:consistency" < /dev/null`

```text
exit 0; summary {'<set>': 245, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 245}
10:37:20  Running with dbt=1.12.8
10:37:21  Registered adapter: snowflake=1.12.6
10:37:21  Unable to do partial parsing because saved manifest not found. Starting full parse.
… 486 lines omitted …
10:37:59  241 of 245 PASS not_null_core_clock_punches_work_date .......................... [PASS in 0.24s]
10:37:59  244 of 245 START test relationships_core_clock_punches_site_id__site_id__ref_core_sites_  [RUN]
10:37:59  240 of 245 PASS not_null_core_clock_punches_site_id ............................ [PASS in 0.26s]
10:37:59  245 of 245 START test unique_core_clock_punches_punch_id ....................... [RUN]
10:37:59  242 of 245 PASS relationships_core_clock_punches_employee_id__employee_id__ref_core_employees_  [PASS in 0.28s]
10:37:59  245 of 245 PASS unique_core_clock_punches_punch_id ............................. [PASS in 0.31s]
10:37:59  244 of 245 PASS relationships_core_clock_punches_site_id__site_id__ref_core_sites_  [PASS in 0.34s]
10:37:59  243 of 245 PASS relationships_core_clock_punches_shift_id__shift_id__ref_core_scheduled_shifts_  [PASS in 0.52s]
10:38:01  
10:38:01  Finished running 14 table models, 217 data tests, 14 view models in 0 hours 0 minutes and 37.69 seconds (37.69s).
10:38:01  
10:38:01  Completed successfully
10:38:01  
10:38:01  Done. PASS=245 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=245
```

### T4.3 pass

- Criterion: G5: the 14 invariant tests for R1 to R5 pass
- Command: `make -s dbt ARGS="test --select tag:invariant" < /dev/null`

```text
exit 0; summary {'<set>': 14, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 14}
10:38:03  Running with dbt=1.12.8
10:38:04  Registered adapter: snowflake=1.12.6
10:38:04  Found 41 models, 380 data tests, 14 sources, 568 macros
… 23 lines omitted …
10:38:08  10 of 14 PASS assert_no_work_outside_employment ................................ [PASS in 0.26s]
10:38:08  13 of 14 START test assert_rostered_staff_have_shifts .......................... [RUN]
10:38:08  9 of 14 PASS assert_no_punch_on_leave .......................................... [PASS in 0.29s]
10:38:08  14 of 14 START test assert_transfer_changes_department ......................... [RUN]
10:38:08  11 of 14 PASS assert_one_pay_review_per_year ................................... [PASS in 0.38s]
10:38:08  12 of 14 PASS assert_promotion_raises_level_and_pay ............................ [PASS in 0.36s]
10:38:08  14 of 14 PASS assert_transfer_changes_department ............................... [PASS in 0.24s]
10:38:09  13 of 14 PASS assert_rostered_staff_have_shifts ................................ [PASS in 0.63s]
10:38:10  
10:38:10  Finished running 14 data tests in 0 hours 0 minutes and 5.97 seconds (5.97s).
10:38:10  
10:38:10  Completed successfully
10:38:10  
10:38:10  Done. PASS=14 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=14
```

### T4.4 pass

- Criterion: PR from feat/p2-t4-dbt-core merged into dev, CI green
- Command: `gh pr view PR(feat/p2-t4-dbt-core) --json state,baseRefName; gh pr checks PR(feat/p2-t4-dbt-core)`

```text
PR #57: ["MERGED","dev"]; gh pr checks exit 0
```

### T5.1 pass

- Criterion: the mart models match the spec
- Command: `uv run pytest tests/data/test_p2_dbt_marts.py -q | tail -n 1  → 2 passed`

```text
2 passed in 0.20s
```

### T5.2 pass

- Criterion: G5: dbt build passes with all tests; the 3 consistency tests pass
- Command: `make -s dbt-build < /dev/null; make -s dbt ARGS="test --select tag:consistency"`

```text
make -s dbt-build:
exit 0; summary {'<set>': 421, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 0, '<set>': 421}
10:38:16  Running with dbt=1.12.8
10:38:16  Registered adapter: snowflake=1.12.6
… 859 lines omitted …
10:39:21  Concurrency: 4 threads (target='<set>')
10:39:21  
10:39:22  1 of 3 START test assert_department_month_matches_employee_month ............... [RUN]
10:39:22  2 of 3 START test assert_employee_month_matches_days ........................... [RUN]
10:39:22  3 of 3 START test assert_marts_cover_core ...................................... [RUN]
10:39:23  1 of 3 PASS assert_department_month_matches_employee_month ..................... [PASS in 0.33s]
10:39:23  3 of 3 PASS assert_marts_cover_core ............................................ [PASS in 1.08s]
10:39:23  2 of 3 PASS assert_employee_month_matches_days ................................. [PASS in 1.11s]
10:39:25  
10:39:25  Finished running 3 data tests in 0 hours 0 minutes and 3.96 seconds (3.96s).
10:39:25  
10:39:25  Completed successfully
10:39:25  
10:39:25  Done. PASS=3 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=3
```

### T5.3 pass

- Criterion: G5: the information schema matches the spec, comments included
- Command: `make -s check-warehouse < /dev/null  → 55 ok`

```text
exit 0; ok lines: 55
ok raw_hr_sites
ok stg_hr_sites
ok raw_hr_departments
… 39 lines omitted …
ok mart_dim_date
ok mart_dim_month
ok mart_dim_site
ok mart_dim_department
ok mart_dim_job
ok mart_dim_employee
ok mart_dim_leave_type
ok mart_dim_company_event
ok mart_fct_employee_day
ok mart_fct_leave_day
ok mart_fct_employee_month
ok mart_fct_lifecycle_event
ok mart_fct_department_month
55 of 55 objects match; 0 problem line(s)
```

### T5.4 pass

- Criterion: G5: row counts in their expected ranges
- Command: `make -s row-counts < /dev/null  → 55 ok`

```text
exit 0; ok lines: 55
ok raw_hr_sites: 4 rows
ok stg_hr_sites: 4 rows
ok raw_hr_departments: 14 rows
… 39 lines omitted …
ok mart_dim_date: 6178 rows
ok mart_dim_month: 203 rows
ok mart_dim_site: 4 rows
ok mart_dim_department: 14 rows
ok mart_dim_job: 43 rows
ok mart_dim_employee: 2519 rows
ok mart_dim_leave_type: 3 rows
ok mart_dim_company_event: 7 rows
ok mart_fct_employee_day: 747400 rows
ok mart_fct_leave_day: 48251 rows
ok mart_fct_employee_month: 42486 rows
ok mart_fct_lifecycle_event: 9890 rows
ok mart_fct_department_month: 642 rows
55 of 55 objects match; 0 problem line(s)
```

### T5.5 pass

- Criterion: G5: every planted fact recomputed from the marts within tolerance
- Command: `make -s truth < /dev/null | grep -c '^pass fact '  → 21`

```text
pass fact lines: 21 of 21
pass fact headcount_jan_2023: 830.0000 (target 830 ± 15)
pass fact headcount_dec_2023: 860.0000 (target 860 ± 15)
pass fact sick_days_winter_2023_24: 0.3200 (target 0.32 ± 0.06)
… 15 lines omitted …
pass fact south_voluntary_turnover_2026: 0.0250 (target 0.025 ± 0.004)
pass fact south_missing_clock_out_baseline_2024: 0.0080 (target 0.008 ± 0.003)
pass fact south_missing_clock_out_after_replacement: 0.0600 (target 0.06 ± 0.015)
pass rate quits_hourly_monthly: 0.0251 (range 0.022 to 0.03)
pass rate quits_office_monthly: 0.0270 (range 0.023 to 0.033)
pass rate involuntary_exits_hourly_monthly: 0.0140 (range 0.012 to 0.016)
pass rate involuntary_exits_office_monthly: 0.0114 (range 0.011 to 0.012)
pass rate overtime_hours_weekly: 3.7000 (range 3.6 to 3.8)
pass rate absence_rate_weekly: 0.0330 (range 0.032 to 0.034)
pass rate illness_absence_rate_weekly: 0.0240 (range 0.022 to 0.026)
pass rate vacation_days_after_one_year: 11.4732 (range 10 to 14)
pass rate salary_increase_budget: 0.0380 (range 0.037 to 0.039)
pass rate promotion_rate_annual: 0.0798 (range 0.07 to 0.09)
21 of 21 facts pass; 10 of 10 rates pass
```

### T5.6 pass

- Criterion: G5: every rate's whole-history average inside its G1 range
- Command: `make -s truth < /dev/null | grep -c '^pass rate '  → 10, exit 0`

```text
exit 0; pass rate lines: 10 of 10
pass fact headcount_jan_2023: 830.0000 (target 830 ± 15)
pass fact headcount_dec_2023: 860.0000 (target 860 ± 15)
pass fact sick_days_winter_2023_24: 0.3200 (target 0.32 ± 0.06)
… 15 lines omitted …
pass fact south_voluntary_turnover_2026: 0.0250 (target 0.025 ± 0.004)
pass fact south_missing_clock_out_baseline_2024: 0.0080 (target 0.008 ± 0.003)
pass fact south_missing_clock_out_after_replacement: 0.0600 (target 0.06 ± 0.015)
pass rate quits_hourly_monthly: 0.0251 (range 0.022 to 0.03)
pass rate quits_office_monthly: 0.0270 (range 0.023 to 0.033)
pass rate involuntary_exits_hourly_monthly: 0.0140 (range 0.012 to 0.016)
pass rate involuntary_exits_office_monthly: 0.0114 (range 0.011 to 0.012)
pass rate overtime_hours_weekly: 3.7000 (range 3.6 to 3.8)
pass rate absence_rate_weekly: 0.0330 (range 0.032 to 0.034)
pass rate illness_absence_rate_weekly: 0.0240 (range 0.022 to 0.026)
pass rate vacation_days_after_one_year: 11.4732 (range 10 to 14)
pass rate salary_increase_budget: 0.0380 (range 0.037 to 0.039)
pass rate promotion_rate_annual: 0.0798 (range 0.07 to 0.09)
21 of 21 facts pass; 10 of 10 rates pass
```

### T5.7 pass

- Criterion: every local check passes
- Command: `make -s verify < /dev/null`

```text
exit 0
All checks passed!
59 files already formatted
============================= test session starts ==============================
… 934 lines omitted …
pass fact south_voluntary_turnover_2026: 0.0250 (target 0.025 ± 0.004)
pass fact south_missing_clock_out_baseline_2024: 0.0080 (target 0.008 ± 0.003)
pass fact south_missing_clock_out_after_replacement: 0.0600 (target 0.06 ± 0.015)
pass rate quits_hourly_monthly: 0.0251 (range 0.022 to 0.03)
pass rate quits_office_monthly: 0.0270 (range 0.023 to 0.033)
pass rate involuntary_exits_hourly_monthly: 0.0140 (range 0.012 to 0.016)
pass rate involuntary_exits_office_monthly: 0.0114 (range 0.011 to 0.012)
pass rate overtime_hours_weekly: 3.7000 (range 3.6 to 3.8)
pass rate absence_rate_weekly: 0.0330 (range 0.032 to 0.034)
pass rate illness_absence_rate_weekly: 0.0240 (range 0.022 to 0.026)
pass rate vacation_days_after_one_year: 11.4732 (range 10 to 14)
pass rate salary_increase_budget: 0.0380 (range 0.037 to 0.039)
pass rate promotion_rate_annual: 0.0798 (range 0.07 to 0.09)
21 of 21 facts pass; 10 of 10 rates pass
```

### T5.8 pass

- Criterion: PR from feat/p2-t5-dbt-marts merged into dev, CI green
- Command: `gh pr view PR(feat/p2-t5-dbt-marts) --json state,baseRefName; gh pr checks PR(feat/p2-t5-dbt-marts)`

```text
PR #58: ["MERGED","dev"]; gh pr checks exit 0
```

### T6.1 pass

- Criterion: the G5 evidence is complete
- Command: `uv run pytest tests/data/test_p2_qa_evidence.py -q | tail -n 1  → 4 passed`

```text
4 passed in 0.11s
```

### T6.2 pass

- Criterion: the evidence is reproduced from the warehouse
- Command: `make -s qa-p2 < /dev/null; git status --porcelain -- docs/phases/P2-qa | grep -c '\.md$'`

```text
make -s qa-p2: exit 0; changed Markdown files: 0
samples/core_sites.md
samples/core_departments.md
samples/core_jobs.md
… 2 lines omitted …
samples/core_compensation.md
samples/core_lifecycle_events.md
samples/core_scheduled_shifts.md
samples/core_clock_punches.md
samples/core_leave_types.md
samples/core_leave_requests.md
samples/core_public_holidays.md
samples/core_department_budgets.md
samples/core_company_events.md
histories/south_leaver.md
histories/ai_team_move.md
histories/north_planner.md
charts/*.png
README.md
```

### T6.3 pass

- Criterion: PR from feat/p2-t6-qa merged into dev, CI green
- Command: `gh pr view PR(feat/p2-t6-qa) --json state,baseRefName; gh pr checks PR(feat/p2-t6-qa)`

```text
PR #64: ["MERGED","dev"]; gh pr checks exit 0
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
commit messages: 0
pull requests: 0
pull request review comments: 0
issues: 0
no account identifier found
```
