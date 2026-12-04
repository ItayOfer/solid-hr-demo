# P3 gate report

Written by `make gate-p3` (`scripts/gates/gate_p3.py`); do not edit by hand.
Criteria and commands: `docs/phases/P3.md`. Hand checks are listed, not run.

- Run: 2026-12-04 15:28 IST
- Commit: `408cda2` on `test/p3-acceptance`
- Result: **FAIL**, 7 of 36 automated rows pass

## Summary

```text
T1.1 pass  lint and unit tests pass
T1.2 fail  PR from test/p3-acceptance merged into dev, CI green
T1.3 pass  at least 9 issues in milestone P3
T1.4 fail  no expected-failure marks left in tests/semantic and tests/evals
T1.5 pass  ADR-013 accepted
T1.6 pass  nothing private or secret tracked
T1.7 pass  no leaks in the full history
T1.8 fail  the acceptance PR shows its first gate run failing
T1.9 pass  no account identifier anywhere public, this report included
T1.10 pass  the gate's own checks pass their unit tests
T2.1 fail  G6: the layer format, its validator and its certification hash
T2.2 fail  G6, G7: the compiler reproduces the worked examples and the oracle; snapshot tests
T2.3 fail  PR from feat/p3-t2-layer-compiler merged into dev, CI green
T3.1 fail  G7: guardrails refuse writes, multiple statements, other schemas, non-mart tables, protected columns and oversized results; the CLI
T3.2 fail  G7: timeouts, row limits, the query tag and session settings on Snowflake
T3.3 fail  PR from feat/p3-t3-guardrails merged into dev, CI green
T4.1 fail  the question set follows the format and the counts, reads only marts, hash committed
T4.2 fail  every reference SQL returns its recorded answer
T4.3 fail  PR from feat/p3-t4-questions merged into dev, CI green
T5.1 fail  G6: the inputs are clean, the build reproducible, the layer valid and complete
T5.2 fail  introspection reproduces the committed inputs
T5.3 fail  G6: every metric compiles to SQL and runs on Snowflake
T5.4 fail  G6: the 21 planted facts, compiled from the layer, equal the truth values
T5.5 fail  PR from feat/p3-t5-builder merged into dev, CI green
T6.1 fail  G6, G7: contract tests over stdio; only certified metrics served
T6.2 fail  G7: the server answers over stdio on Snowflake
T6.3 fail  PR from feat/p3-t6-server merged into dev, CI green
T7.1 fail  the README quickstart and the package README
T7.2 fail  G7: a fresh clone follows the README word for word and gets an answer
T7.3 fail  PR from feat/p3-t7-quickstart merged into dev, CI green
T7.4 hand  hand check, see G7 (item 2): Itay's own Claude, five questions, one salary declined
T8.1 hand  hand check, see G6 (item 1): Itay reviews, corrects and certifies the layer
T8.2 fail  G6: the certified layer equals the oracle; every glossary metric certified
T8.3 fail  G6: every glossary metric certified with a matching hash
T8.4 fail  PR from chore/p3-t8-certify merged into dev, CI green
T9.1 fail  G6: the Tableau input is clean and every calculated field is mapped
T9.2 fail  G6: every mapped calculated field reproduces its views' numbers
T9.3 fail  PR from feat/p3-t9-tableau-input merged into dev, CI green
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
… 33 lines omitted …
tests/semantic/test_p3_server.py xxxxxxxxxx                              [ 60%]
tests/semantic/test_p3_tableau.py xx                                     [ 61%]
tests/spec/test_glossary.py .....                                        [ 62%]
tests/spec/test_scenario.py .......                                      [ 65%]
tests/spec/test_schema_spec.py ..........                                [ 68%]
tests/spec/test_sketches.py .....                                        [ 70%]
tests/test_doctor.py ............                                        [ 75%]
tests/test_gate_evidence.py .....                                        [ 76%]
tests/test_gate_mask.py .....                                            [ 78%]
tests/test_load_raw.py ...................                               [ 85%]
tests/test_qa_p2.py .................                                    [ 91%]
tests/test_run_dbt.py .......................                            [100%]

=========== 222 passed, 6 deselected, 55 xfailed in 84.06s (0:01:24) ===========
```

### T1.2 fail

- Criterion: PR from test/p3-acceptance merged into dev, CI green
- Command: `gh pr view PR(test/p3-acceptance) --json state,baseRefName; gh pr checks PR(test/p3-acceptance)`

```text
no PR found from test/p3-acceptance
```

### T1.3 pass

- Criterion: at least 9 issues in milestone P3
- Command: `gh issue list --repo ItayOfer/solid-hr-demo --milestone P3 --state all --json number --jq 'length'`

```text
9
```

### T1.4 fail

- Criterion: no expected-failure marks left in tests/semantic and tests/evals
- Command: `grep -rl 'pytest.mark.xfail' tests/semantic tests/evals | wc -l`

```text
files still marked xfail in tests/semantic and tests/evals: 12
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
3:29PM INF 167 commits scanned.
3:29PM INF scanned ~4429307 bytes (4.43 MB) in 752ms
3:29PM INF no leaks found
```

### T1.8 fail

- Criterion: the acceptance PR shows its first gate run failing
- Command: `gh pr view PR(test/p3-acceptance) --json body --jq .body | grep -cE '^(T2\.1|T3\.1|T4\.1|T5\.1|T6\.1|T7\.1|T8\.2|T9\.1) fail'; … | grep -c 'exit 1'`

```text
no PR found from test/p3-acceptance
```

### T1.10 pass

- Criterion: the gate's own checks pass their unit tests
- Command: `uv run pytest tests/semantic/test_p3_gatetools.py -q | tail -n 1  → 4 passed`

```text
4 passed in 0.30s
```

### T2.1 fail

- Criterion: G6: the layer format, its validator and its certification hash
- Command: `uv run pytest tests/semantic/test_p3_layer.py -q | tail -n 1  → 6 passed`

```text
6 xfailed in 0.13s
```

### T2.2 fail

- Criterion: G6, G7: the compiler reproduces the worked examples and the oracle; snapshot tests
- Command: `uv run pytest tests/semantic/test_p3_compiler.py -q | tail -n 1  → 7 passed`

```text
7 xfailed in 0.48s
```

### T2.3 fail

- Criterion: PR from feat/p3-t2-layer-compiler merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t2-layer-compiler) --json state,baseRefName; gh pr checks PR(feat/p3-t2-layer-compiler)`

```text
no PR found from feat/p3-t2-layer-compiler
```

### T3.1 fail

- Criterion: G7: guardrails refuse writes, multiple statements, other schemas, non-mart tables, protected columns and oversized results; the CLI
- Command: `uv run pytest tests/semantic/test_p3_guard.py tests/semantic/test_p3_cli.py -q | tail -n 1  → 12 passed`

```text
12 xfailed in 0.10s
```

### T3.2 fail

- Criterion: G7: timeouts, row limits, the query tag and session settings on Snowflake
- Command: `uv run pytest tests/semantic/test_p3_warehouse_live.py -m snowflake -q < /dev/null | tail -n 1  → 4 passed`

```text
4 xfailed in 0.02s
```

### T3.3 fail

- Criterion: PR from feat/p3-t3-guardrails merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t3-guardrails) --json state,baseRefName; gh pr checks PR(feat/p3-t3-guardrails)`

```text
no PR found from feat/p3-t3-guardrails
```

### T4.1 fail

- Criterion: the question set follows the format and the counts, reads only marts, hash committed
- Command: `uv run pytest tests/evals/test_p3_questions.py -q | tail -n 1  → 5 passed`

```text
5 xfailed in 0.26s
```

### T4.2 fail

- Criterion: every reference SQL returns its recorded answer
- Command: `make -s eval-questions < /dev/null  → questions: N ok of N`

```text
exit 2; last line: fail: evals/questions/parity.yml does not exist yet (P3-T4)
fail: evals/questions/parity.yml does not exist yet (P3-T4)

make[1]: *** [eval-questions] Error 1
```

### T4.3 fail

- Criterion: PR from feat/p3-t4-questions merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t4-questions) --json state,baseRefName; gh pr checks PR(feat/p3-t4-questions)`

```text
no PR found from feat/p3-t4-questions
```

### T5.1 fail

- Criterion: G6: the inputs are clean, the build reproducible, the layer valid and complete
- Command: `uv run pytest tests/semantic/test_p3_builder.py -q | tail -n 1  → 8 passed`

```text
8 xfailed in 0.11s
```

### T5.2 fail

- Criterion: introspection reproduces the committed inputs
- Command: `make -s semantic-inputs < /dev/null; git status --porcelain semantic/inputs | wc -l`

```text
make -s semantic-inputs: exit 2; changed files: 0

Not built yet: arrives in P3-T5. See docs/phases/.
make[1]: *** [semantic-inputs] Error 1
```

### T5.3 fail

- Criterion: G6: every metric compiles to SQL and runs on Snowflake
- Command: `make -s semantic-live < /dev/null  → metrics: N ok of N`

```text
exit 2; last line: (none)
Not built yet: arrives in P3-T5. See docs/phases/.
make[1]: *** [semantic-live] Error 1
```

### T5.4 fail

- Criterion: G6: the 21 planted facts, compiled from the layer, equal the truth values
- Command: `make -s layer-facts < /dev/null | grep -c '^pass fact '  → 21`

```text
exit 2; pass fact lines: 0 of 21
fail: semantic/hr.semantic.yml does not exist yet (P3-T5)

make[1]: *** [layer-facts] Error 1
```

### T5.5 fail

- Criterion: PR from feat/p3-t5-builder merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t5-builder) --json state,baseRefName; gh pr checks PR(feat/p3-t5-builder)`

```text
no PR found from feat/p3-t5-builder
```

### T6.1 fail

- Criterion: G6, G7: contract tests over stdio; only certified metrics served
- Command: `uv run pytest tests/semantic/test_p3_server.py -q | tail -n 1  → 10 passed`

```text
10 xfailed in 0.17s
```

### T6.2 fail

- Criterion: G7: the server answers over stdio on Snowflake
- Command: `uv run pytest tests/semantic/test_p3_server_live.py -m snowflake -q < /dev/null | tail -n 1  → 2 passed`

```text
2 xfailed in 5.49s
```

### T6.3 fail

- Criterion: PR from feat/p3-t6-server merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t6-server) --json state,baseRefName; gh pr checks PR(feat/p3-t6-server)`

```text
no PR found from feat/p3-t6-server
```

### T7.1 fail

- Criterion: the README quickstart and the package README
- Command: `uv run pytest tests/semantic/test_p3_readme.py -q | tail -n 1  → 3 passed`

```text
3 xfailed in 0.05s
```

### T7.2 fail

- Criterion: G7: a fresh clone follows the README word for word and gets an answer
- Command: `make -s fresh-clone < /dev/null`

```text
exit 2; answer line: False
cloned dev into $TMP/solid-hr-demo
fail: the README has no quickstart markers

make[1]: *** [fresh-clone] Error 1
```

### T7.3 fail

- Criterion: PR from feat/p3-t7-quickstart merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t7-quickstart) --json state,baseRefName; gh pr checks PR(feat/p3-t7-quickstart)`

```text
no PR found from feat/p3-t7-quickstart
```

### T8.2 fail

- Criterion: G6: the certified layer equals the oracle; every glossary metric certified
- Command: `uv run pytest tests/semantic/test_p3_certified.py -q | tail -n 1  → 2 passed`

```text
2 xfailed in 0.05s
```

### T8.3 fail

- Criterion: G6: every glossary metric certified with a matching hash
- Command: `uv run semantic-mcp validate --certified | grep -c '^certified '  → at least 23`

```text
exit 2; certified lines: 0
error: Failed to spawn: `semantic-mcp`
  Caused by: No such file or directory (os error 2)
```

### T8.4 fail

- Criterion: PR from chore/p3-t8-certify merged into dev, CI green
- Command: `gh pr view PR(chore/p3-t8-certify) --json state,baseRefName; gh pr checks PR(chore/p3-t8-certify)`

```text
no PR found from chore/p3-t8-certify
```

### T9.1 fail

- Criterion: G6: the Tableau input is clean and every calculated field is mapped
- Command: `uv run pytest tests/semantic/test_p3_tableau.py -q | tail -n 1  → 2 passed`

```text
2 xfailed in 0.05s
```

### T9.2 fail

- Criterion: G6: every mapped calculated field reproduces its views' numbers
- Command: `make -s semantic-tableau < /dev/null  → fields: N ok of N; tableau.json unchanged`

```text
exit 2; last line: (none)
Not built yet: arrives in P3-T9. See docs/phases/.
make[1]: *** [semantic-tableau] Error 1
tableau.json changed: 0
```

### T9.3 fail

- Criterion: PR from feat/p3-t9-tableau-input merged into dev, CI green
- Command: `gh pr view PR(feat/p3-t9-tableau-input) --json state,baseRefName; gh pr checks PR(feat/p3-t9-tableau-input)`

```text
no PR found from feat/p3-t9-tableau-input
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
commit messages: 0
pull requests: 0
pull request review comments: 0
issues: 0
no account identifier found
```
