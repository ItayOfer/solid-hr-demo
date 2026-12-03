# P1 gate report

Written by `make gate-p1` (`scripts/gates/gate_p1.py`); do not edit by hand.
Criteria and commands: `docs/phases/P1.md`. Hand checks are listed, not run.

- Run: 2026-12-03 18:15 IST
- Commit: `019734a` on `docs/p1-close`
- Result: **PASS**, 28 of 28 automated rows pass

## Summary

```text
T1.1 pass  lint and unit tests pass
T1.2 pass  PR from test/p1-acceptance merged into dev, CI green
T1.3 pass  at least 5 issues in milestone P1
T1.4 pass  no expected-failure marks left in tests/spec
T1.5 pass  ADR-011 accepted; ADR-008's P1 amendment approved
T1.6 pass  nothing private or secret tracked
T1.7 pass  no leaks in the full history
T1.8 pass  the acceptance PR shows its first gate run failing
T1.9 pass  no account identifier anywhere public, this report included
T2.1 pass  G1: the scenario validates
T2.2 pass  G1: every planted fact has a target and a tolerance, on mart columns; every beat has one
T2.3 pass  G1: every rate has a benchmark range with its source, and its target lies inside
T2.4 pass  ADR-002 records the name check
T2.5 pass  ADR-002 accepted with the numbers approved at G1
T2.6 pass  PR from feat/p1-t2-story merged into dev, CI green
T2.7 hand  hand check, see G1: Itay approves the story, at T2's PR
T3.1 pass  G2: spec lint: grain, keys, comments, types, names, foreign keys, history, pii, sources
T3.2 pass  G2: the ERD renders from the spec
T3.3 pass  G2: R1 to R5 map to named columns
T3.4 pass  G2: every core table feeds a planned mart
T3.5 pass  PR from feat/p1-t3-spec merged into dev, CI green
T3.6 hand  hand check, see G2: Itay explains each table's grain and history, at T3's PR
T4.1 pass  G3: every metric has formula, grain, filters, unit and worked example
T4.2 pass  G3: each worked example computes on the hand-made fixture
T4.3 pass  G3: planted facts use glossary metrics; two metrics per data area
T4.4 pass  PR from feat/p1-t4-glossary merged into dev, CI green
T4.5 hand  hand check, see G3: each definition is what an HR head means, at T4's PR
T5.1 pass  G4: every KPI tile and chart maps to a G3 metric
T5.2 pass  G4: two dashboards laid out per the checklist, one colour per site
T5.3 pass  G4: a wireframe per dashboard
T5.4 pass  PR from feat/p1-t5-sketches merged into dev, CI green
T5.5 hand  hand check, see G4: the sketches against the dashboard checklist, at T5's PR
```

## Details

### T1.1 pass

- Criterion: lint and unit tests pass
- Command: `make lint test`

```text
exit 0
All checks passed!
23 files already formatted
============================= test session starts ==============================
… 4 lines omitted …
collected 67 items

packages/hr_datagen/tests/test_erd.py ................                   [ 23%]
packages/hr_datagen/tests/test_hr_datagen_smoke.py .                     [ 25%]
packages/semantic_mcp/tests/test_semantic_mcp_smoke.py .                 [ 26%]
tests/spec/test_glossary.py .....                                        [ 34%]
tests/spec/test_scenario.py .......                                      [ 44%]
tests/spec/test_schema_spec.py ..........                                [ 59%]
tests/spec/test_sketches.py .....                                        [ 67%]
tests/test_doctor.py ............                                        [ 85%]
tests/test_gate_evidence.py .....                                        [ 92%]
tests/test_gate_mask.py .....                                            [100%]

============================= 67 passed in 17.18s ==============================
```

### T1.2 pass

- Criterion: PR from test/p1-acceptance merged into dev, CI green
- Command: `gh pr view PR(test/p1-acceptance) --json state,baseRefName; gh pr checks PR(test/p1-acceptance)`

```text
PR #36: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.3 pass

- Criterion: at least 5 issues in milestone P1
- Command: `gh issue list --repo ItayOfer/solid-hr-demo --milestone P1 --state all --json number --jq 'length'`

```text
5
```

### T1.4 pass

- Criterion: no expected-failure marks left in tests/spec
- Command: `grep -r xfail tests/spec | wc -l | tr -d ' '`

```text
0
```

### T1.5 pass

- Criterion: ADR-011 accepted; ADR-008's P1 amendment approved
- Command: `grep -c '\*\*Status:\*\* Accepted' docs/decisions/ADR-011-spec-formats.md; grep -c "amended 2026-12-03 with P1.s hand checks at each task.s PR; approved by Itay" docs/decisions/ADR-008-delivery-process.md`

```text
ADR-011 accepted lines: 1; ADR-008 P1 amendment lines: 1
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
6:15PM INF 92 commits scanned.
6:15PM INF scanned ~1517993 bytes (1.52 MB) in 322ms
6:15PM INF no leaks found
```

### T1.8 pass

- Criterion: the acceptance PR shows its first gate run failing
- Command: `gh pr view PR(test/p1-acceptance) --json body --jq .body | grep -cE '^(T2\.1|T3\.1|T4\.1|T5\.1) fail'; … | grep -c 'exit 1'`

```text
PR #36: failing first-run rows shown: 4; lines with exit 1: 2
```

### T2.1 pass

- Criterion: G1: the scenario validates
- Command: `uv run pytest tests/spec/test_scenario.py -q -k "validates or story_events" | tail -n 1  → 2 passed`

```text
2 passed, 5 deselected in 0.08s
```

### T2.2 pass

- Criterion: G1: every planted fact has a target and a tolerance, on mart columns; every beat has one
- Command: `uv run pytest tests/spec/test_scenario.py -q -k "facts_have or facts_cover or fact_filters" | tail -n 1  → 3 passed`

```text
3 passed, 4 deselected in 0.17s
```

### T2.3 pass

- Criterion: G1: every rate has a benchmark range with its source, and its target lies inside
- Command: `uv run pytest tests/spec/test_scenario.py -q -k "rates_have or rate_targets" | tail -n 1  → 2 passed`

```text
2 passed, 5 deselected in 0.10s
```

### T2.4 pass

- Criterion: ADR-002 records the name check
- Command: `grep -cE '^- \*\*Name check:\*\*' docs/decisions/ADR-002-story-parcelo.md`

```text
1
```

### T2.5 pass

- Criterion: ADR-002 accepted with the numbers approved at G1
- Command: `grep -cE '^- \*\*Status:\*\* Accepted \(numbers approved at G1' docs/decisions/ADR-002-story-parcelo.md`

```text
1
```

### T2.6 pass

- Criterion: PR from feat/p1-t2-story merged into dev, CI green
- Command: `gh pr view PR(feat/p1-t2-story) --json state,baseRefName; gh pr checks PR(feat/p1-t2-story)`

```text
PR #38: ["MERGED","dev"]; gh pr checks exit 0
```

### T3.1 pass

- Criterion: G2: spec lint: grain, keys, comments, types, names, foreign keys, history, pii, sources
- Command: `uv run pytest tests/spec/test_schema_spec.py -q -k "grain_key or type_and_comment or foreign_keys or history or contact or sources" | tail -n 1  → 6 passed`

```text
6 passed, 4 deselected in 0.47s
```

### T3.2 pass

- Criterion: G2: the ERD renders from the spec
- Command: `uv run pytest tests/spec/test_schema_spec.py -q -k "erd" | tail -n 1; uv run python -m hr_datagen.erd --check; make -s erd; git status --porcelain -- docs/erd.md | wc -l; grep -c '^erDiagram' docs/erd.md`

```text
pytest -k erd: 2 passed, 8 deselected in 0.51s
hr_datagen.erd --check: exit 0
make -s erd: exit 0; docs/erd.md changed afterwards: 0
erDiagram blocks: 9
```

### T3.3 pass

- Criterion: G2: R1 to R5 map to named columns
- Command: `uv run pytest tests/spec/test_schema_spec.py -q -k "requirements" | tail -n 1  → 1 passed`

```text
1 passed, 9 deselected in 0.12s
```

### T3.4 pass

- Criterion: G2: every core table feeds a planned mart
- Command: `uv run pytest tests/spec/test_schema_spec.py -q -k "feeds_a_mart" | tail -n 1  → 1 passed`

```text
1 passed, 9 deselected in 0.11s
```

### T3.5 pass

- Criterion: PR from feat/p1-t3-spec merged into dev, CI green
- Command: `gh pr view PR(feat/p1-t3-spec) --json state,baseRefName; gh pr checks PR(feat/p1-t3-spec)`

```text
PR #37: ["MERGED","dev"]; gh pr checks exit 0
```

### T4.1 pass

- Criterion: G3: every metric has formula, grain, filters, unit and worked example
- Command: `uv run pytest tests/spec/test_glossary.py -q -k "complete" | tail -n 1  → 1 passed`

```text
1 passed, 4 deselected in 0.12s
```

### T4.2 pass

- Criterion: G3: each worked example computes on the hand-made fixture
- Command: `uv run pytest tests/spec/test_glossary.py -q -k "worked_examples or fixtures_match" | tail -n 1  → 2 passed`

```text
2 passed, 3 deselected in 0.73s
```

### T4.3 pass

- Criterion: G3: planted facts use glossary metrics; two metrics per data area
- Command: `uv run pytest tests/spec/test_glossary.py -q -k "planted_facts or per_area" | tail -n 1  → 2 passed`

```text
2 passed, 3 deselected in 0.09s
```

### T4.4 pass

- Criterion: PR from feat/p1-t4-glossary merged into dev, CI green
- Command: `gh pr view PR(feat/p1-t4-glossary) --json state,baseRefName; gh pr checks PR(feat/p1-t4-glossary)`

```text
PR #39: ["MERGED","dev"]; gh pr checks exit 0
```

### T5.1 pass

- Criterion: G4: every KPI tile and chart maps to a G3 metric
- Command: `uv run pytest tests/spec/test_sketches.py -q -k "maps_to_a_metric" | tail -n 1  → 1 passed`

```text
1 passed, 4 deselected in 0.06s
```

### T5.2 pass

- Criterion: G4: two dashboards laid out per the checklist, one colour per site
- Command: `uv run pytest tests/spec/test_sketches.py -q -k "exactly_two or checklist or colour" | tail -n 1  → 3 passed`

```text
3 passed, 2 deselected in 0.07s
```

### T5.3 pass

- Criterion: G4: a wireframe per dashboard
- Command: `uv run pytest tests/spec/test_sketches.py -q -k "wireframes" | tail -n 1  → 1 passed`

```text
1 passed, 4 deselected in 0.04s
```

### T5.4 pass

- Criterion: PR from feat/p1-t5-sketches merged into dev, CI green
- Command: `gh pr view PR(feat/p1-t5-sketches) --json state,baseRefName; gh pr checks PR(feat/p1-t5-sketches)`

```text
PR #42: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.9 pass

- Criterion: no account identifier anywhere public, this report included
- Command: `make -s scan-identifiers < /dev/null`

```text
exit 0
tracked files: 0
gate report docs/phases/P0-gate.md: 0
gate report docs/phases/P1-gate.md: 0
commit messages: 0
pull requests: 0
pull request review comments: 0
issues: 0
no account identifier found
```
