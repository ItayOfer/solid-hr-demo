# P5 gate report

Written by `make gate-p5` (`scripts/gates/gate_p5.py`); do not edit by hand.
Criteria and commands: `docs/phases/P5.md`. Hand checks are listed, not run.

- Run: 2026-12-05 16:59 IST
- Commit: `b942a5d` on `dev`
- Result: **PASS**, 12 of 12 automated rows pass

## Summary

```text
T1.1 pass  the acceptance tests pass
T1.2 pass  the acceptance PR shows its first gate run failing
T1.3 pass  G9: the holdout is unchanged since its hash was committed
T1.4 pass  G9: every reference SQL still returns its recorded answer
T1.5 pass  nothing tuned: the layer, the server, the questions and the scorer as in v0.5.0
T1.6 pass  ADR-016 accepted; N6 recorded as provided
T1.7 pass  no account identifier anywhere public, this report included
T1.8 pass  G9: the question set's format, counts, tables and independence rule (P3's tests)
T2.1 pass  the runner's unit tests pass
T2.2 pass  G10: the report's verdicts and totals equal the saved results; figures re-score the same
T2.3 pass  G10: the holdout asked exactly once
T2.4 pass  PR from feat/p5-eval-run merged into dev, CI green
T3.1 hand  hand check, see P5.md (item 1): Itay reads the report and its six failures
T3.2 hand  hand check, see P5.md (item 2): the judge's correction; accept the result or send back
T3.3 hand  hand check, see P5.md (item 3): Itay confirms ADR-016 and its amendment
```

## Details

### T1.1 pass

- Criterion: the acceptance tests pass
- Command: `uv run pytest tests/evals/test_p5_acceptance.py -q | tail -n 1  → 6 passed`

```text
6 passed in 0.09s
```

### T1.2 pass

- Criterion: the acceptance PR shows its first gate run failing
- Command: `gh pr view PR(test/p5-acceptance) --json body | grep -cE '^T2\.[1-4] fail'; … 'exit 1'`

```text
PR #131: failing first-run T2 rows shown: 4; lines with exit 1: 1
```

### T1.3 pass

- Criterion: G9: the holdout is unchanged since its hash was committed
- Command: `shasum -a 256 -c evals/questions/holdout.sha256`

```text
exit 0
evals/questions/beyond_holdout.yml: OK
```

### T1.4 pass

- Criterion: G9: every reference SQL still returns its recorded answer
- Command: `make -s eval-questions < /dev/null  → last line: questions: 51 ok of 51`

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

### T1.5 pass

- Criterion: nothing tuned: the layer, the server, the questions and the scorer as in v0.5.0
- Command: `git diff --quiet v0.5.0 -- semantic packages/semantic_mcp evals/questions scripts/gates/eval_questions.py`

```text
exit 0
```

### T1.6 pass

- Criterion: ADR-016 accepted; N6 recorded as provided
- Command: `grep -c 'Status:** Accepted' docs/decisions/ADR-016-p5-one-scored-run.md; grep N6 provided (2026-12-05)`

```text
ADR-016 accepted lines: 1; N6 provided: 1
```

### T1.8 pass

- Criterion: G9: the question set's format, counts, tables and independence rule (P3's tests)
- Command: `uv run pytest tests/evals/test_p3_questions.py -q | tail -n 1  → 5 passed`

```text
5 passed in 0.31s
```

### T2.1 pass

- Criterion: the runner's unit tests pass
- Command: `uv run pytest tests/evals/test_run_evals.py -q | tail -n 1  → 7 passed`

```text
7 passed in 0.03s
```

### T2.2 pass

- Criterion: G10: the report's verdicts and totals equal the saved results; figures re-score the same
- Command: `uv run python scripts/gates/gate_p5.py --check-run  → run: 63 results, 50 of 50 number answers with figures rescored the same, 1 with none, behaviour 10 of 12 (first judge 8), report verdicts and totals match`

```text
exit 0
run: 63 results, 50 of 50 number answers with figures rescored the same, 1 with none, behaviour 10 of 12 (first judge 8), report verdicts and totals match
holdout: 15 asked once
```

### T2.3 pass

- Criterion: G10: the holdout asked exactly once
- Command: `uv run python scripts/gates/gate_p5.py --check-run  → holdout: 15 asked once`

```text
exit 0
run: 63 results, 50 of 50 number answers with figures rescored the same, 1 with none, behaviour 10 of 12 (first judge 8), report verdicts and totals match
holdout: 15 asked once
```

### T2.4 pass

- Criterion: PR from feat/p5-eval-run merged into dev, CI green
- Command: `gh pr view PR(feat/p5-eval-run) --json state,baseRefName; gh pr checks`

```text
PR #128: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.7 pass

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
gate report docs/phases/P5-gate.md: 0
commit messages: 0
pull requests: 0
pull request review comments: 0
issues: 0
no account identifier found
```
