# P4 gate report

Written by `make gate-p4` (`scripts/gates/gate_p4.py`); do not edit by hand.
Criteria and commands: `docs/phases/P4.md`. Hand checks are listed, not run.

- Run: 2026-12-05 13:04 IST
- Commit: `1a226ef` on `docs/p4-close`
- Result: **PASS**, 20 of 20 automated rows pass

## Summary

```text
T1.1 pass  lint and unit tests pass
T1.2 pass  PR from test/p4-acceptance merged into dev, CI green
T1.3 pass  at least 4 issues in milestone P4
T1.4 pass  no expected-failure marks left in tests/tableau
T1.5 pass  ADR-014 and ADR-015 accepted, their results recorded
T1.6 pass  nothing private or secret tracked
T1.7 pass  no leaks in the full history
T1.8 pass  the acceptance PR shows its first gate run failing
T1.9 pass  no account identifier anywhere public, this report included
T1.10 pass  the reference SQL covers every worksheet, reproduces the glossary on the fixture, renders
T2.1 pass  the workbook spec follows the sketches, the glossary and ADR-014; the guide covers it
T2.2 pass  PR from feat/p4-t2-guide merged into dev, CI green
T3.1 hand  hand check, see G8 (item 1): the dashboard checklist on both dashboards
T3.2 hand  hand check, see G8 (item 2): South, January to March 2025, and the story's clicks
T3.3 hand  hand check, see G8 (item 3): a second account (N5) opens both dashboard links
T3.4 pass  ADR-015: the generated workbook is valid and passes the 14 checks before it is published
T3.5 pass  PR from feat/p4-t3-build merged into dev, CI green
T4.1 pass  the 14 checks, the parity comparison and the sign-in settings, on fakes
T4.2 pass  G8, A2.1-A2.3: the published workbook and extract match the workbook spec, 14 checks
T4.3 pass  G8: every number in every view equals its reference SQL, in three states
T4.4 pass  both dashboards rendered as images
T4.5 pass  N4 recorded as provided
T4.6 pass  PR from feat/p4-t4-checks merged into dev, CI green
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
… 57 lines omitted …
tests/test_load_raw.py ...................                               [ 76%]
tests/test_qa_p2.py .................                                    [ 78%]
tests/test_run_dbt.py .......................                            [ 82%]
tests/test_tab_build.py ................................................ [ 90%]
..............                                                           [ 93%]
tests/test_tab_tools.py ........................................         [100%]

=============================== warnings summary ===============================
tests/test_tab_build.py::test_guard_allows_exactly_the_adr_operations
  ~/dev/solid-hr-demo/.claude/worktrees/p4-lead/.venv/lib/python3.12/site-packages/tableauserverclient/server/request_options.py:381: SyntaxWarning: invalid esc
    ``Rock\, Paper\, Scissors`` matches data value ``Rock, Paper,

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===== 591 passed, 6 deselected, 2 xfailed, 1 warning in 125.76s (0:02:05) ======
```

### T1.2 pass

- Criterion: PR from test/p4-acceptance merged into dev, CI green
- Command: `gh pr view PR(test/p4-acceptance) --json state,baseRefName; gh pr checks PR(test/p4-acceptance)`

```text
PR #98: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.3 pass

- Criterion: at least 4 issues in milestone P4
- Command: `gh issue list --repo ItayOfer/solid-hr-demo --milestone P4 --state all --json number --jq 'length'`

```text
4
```

### T1.4 pass

- Criterion: no expected-failure marks left in tests/tableau
- Command: `grep -rl 'pytest.mark.xfail' tests/tableau | wc -l`

```text
files still marked xfail in tests/tableau: 0
```

### T1.5 pass

- Criterion: ADR-014 and ADR-015 accepted, their results recorded
- Command: `grep -c '\*\*Status:\*\* Accepted' docs/decisions/ADR-014-tableau-data-model.md docs/decisions/ADR-015-tableau-built-by-script.md; grep -c '_Filled …' (both)`

```text
ADR-014 accepted lines: 1; result still to fill: 0. ADR-015 accepted lines: 1; result still to fill: 0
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
1:06PM INF 301 commits scanned.
1:06PM INF scanned ~9748285 bytes (9.75 MB) in 1.51s
1:06PM INF no leaks found
```

### T1.8 pass

- Criterion: the acceptance PR shows its first gate run failing
- Command: `gh pr view PR(test/p4-acceptance) --json body --jq .body | grep -cE '^(T2\.1|T4\.1) fail'; … | grep -c 'exit 1'`

```text
PR #98: failing first-run rows shown: 2; lines with exit 1: 2
```

### T1.10 pass

- Criterion: the reference SQL covers every worksheet, reproduces the glossary on the fixture, renders
- Command: `uv run pytest tests/tableau/test_p4_reference.py -q | tail -n 1  → 6 passed`

```text
6 passed in 1.29s
```

### T2.1 pass

- Criterion: the workbook spec follows the sketches, the glossary and ADR-014; the guide covers it
- Command: `uv run pytest tests/tableau/test_p4_workbook_spec.py tests/tableau/test_p4_guide.py -q | tail -n 1  → 12 passed`

```text
12 passed in 0.62s
```

### T2.2 pass

- Criterion: PR from feat/p4-t2-guide merged into dev, CI green
- Command: `gh pr view PR(feat/p4-t2-guide) --json state,baseRefName; gh pr checks PR(feat/p4-t2-guide)`

```text
PR #104: ["MERGED","dev"]; gh pr checks exit 0
```

### T3.4 pass

- Criterion: ADR-015: the generated workbook is valid and passes the 14 checks before it is published
- Command: `uv run pytest tests/tableau/test_p4_build.py -q | tail -n 1  → 5 passed`

```text
5 passed in 2.61s
```

### T3.5 pass

- Criterion: PR from feat/p4-t3-build merged into dev, CI green
- Command: `gh pr view PR(feat/p4-t3-build) --json state,baseRefName; gh pr checks PR(feat/p4-t3-build)`

```text
PR #114: ["MERGED","dev"]; gh pr checks exit 0
```

### T4.1 pass

- Criterion: the 14 checks, the parity comparison and the sign-in settings, on fakes
- Command: `uv run pytest tests/tableau/test_p4_tools.py -q | tail -n 1  → 9 passed`

```text
9 passed in 0.23s
```

### T4.2 pass

- Criterion: G8, A2.1-A2.3: the published workbook and extract match the workbook spec, 14 checks
- Command: `make -s tableau-check < /dev/null  → last line: checks: 14 ok of 14`

```text
exit 0; last line: checks: 14 ok of 14
ok project
ok dashboards
ok data-source
ok extract
ok refreshed
ok hidden-fields
ok model
ok parameters
ok calculated-fields
ok worksheets
ok filters
ok actions
ok colours
ok tooltips
checks: 14 ok of 14
```

### T4.3 pass

- Criterion: G8: every number in every view equals its reference SQL, in three states
- Command: `make -s tableau-parity < /dev/null  → last line: views: 51 ok of 51`

```text
exit 0; last line: views: 51 ok of 51
ok overtime_tile all: 1 rows
ok overtime_tile south: 1 rows
ok overtime_tile south_q1_2025: 1 rows
… 35 lines omitted …
ok exits_tile south_q1_2025: 1 rows
ok hires_tile all: 1 rows
ok hires_tile south: 1 rows
ok hires_tile south_q1_2025: 1 rows
ok turnover_by_month_site all: 188 rows
ok turnover_by_month_site south: 47 rows
ok turnover_by_month_site south_q1_2025: 3 rows
ok risk_matrix all: 9 rows
ok risk_matrix south: 9 rows
ok risk_matrix south_q1_2025: 9 rows
ok turnover_by_manager all: 80 rows
ok turnover_by_manager south: 28 rows
ok turnover_by_manager south_q1_2025: 10 rows
views: 51 ok of 51
```

### T4.4 pass

- Criterion: both dashboards rendered as images
- Command: `make -s tableau-screenshots < /dev/null; head -c 8 <png> | xxd -p  → 89504e470d0a1a0a`

```text
exit 0; tableau/screenshots/attendance_anomalies.png: png, tableau/screenshots/retention_risk.png: png
restored tableau/screenshots as committed; untracked files removed: none
wrote tableau/screenshots/attendance_anomalies.png (389 KB)
wrote tableau/screenshots/retention_risk.png (380 KB)
```

### T4.5 pass

- Criterion: N4 recorded as provided
- Command: `grep -cE '^\| N4 .*\| provided \(2026-' docs/process/needs-from-you.md`

```text
N4 provided lines: 1
```

### T4.6 pass

- Criterion: PR from feat/p4-t4-checks merged into dev, CI green
- Command: `gh pr view PR(feat/p4-t4-checks) --json state,baseRefName; gh pr checks PR(feat/p4-t4-checks)`

```text
PR #112: ["MERGED","dev"]; gh pr checks exit 0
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
gate report docs/phases/P4-gate.md: 0
commit messages: 0
pull requests: 0
pull request review comments: 0
issues: 0
no account identifier found
```
