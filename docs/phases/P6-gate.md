# P6 gate report

Written by `make gate-p6` (`scripts/gates/gate_p6.py`); do not edit by hand.
Criteria and commands: `docs/phases/P6.md`. Hand checks are listed, not run.

- Run: 2026-12-05 23:05 IST
- Commit: `0ab79a5` on `dev`
- Result: **PASS**, 29 of 29 automated rows pass

## Summary

```text
T1.1 pass  the P6 acceptance tests (the delivered-rows test is proven by the closing PR)
T1.2 pass  G11: every traceability row R1 to A3.3 points at a passing check
T1.3 pass  G11: every open issue is labelled later
T1.4 pass  G11: nothing private or secret is tracked
T1.5 pass  G11: gitleaks finds no secret in the history
T1.6 pass  G11: no account identifier anywhere public but ADR-017's two links, this report included
T1.7 pass  ADR-017 accepted
T1.8 pass  PR from test/p6-acceptance merged into dev, CI green
T2.1 pass  D1: the ERD pictures are drawn from the spec, byte-identical
T2.2 pass  the ERD script and the README quickstart
T2.3 pass  D1-D3: sections, links, sample questions that passed, no schedule or personal words
T2.4 pass  G11: a fresh clone of dev follows the README and gets an answer
T2.5 pass  PR from docs/p6-summary merged into dev, CI green
T3.1 pass  D2: two dashboard links that match Tableau's views; the PDF is current and clean
T3.2 pass  ADR-017: the scan allows the site twice in the summary and in those links in the PDF
T3.3 pass  PR from feat/p6-t3-links-pdf merged into dev, CI green
T4.1 pass  the Tableau build and checks, worksheets unpublished
T4.2 pass  A2.3: the published views are exactly the two dashboards; 14 checks
T4.3 pass  the last parity and semantic-tableau runs are in T4's PR
T4.4 pass  make verify passes with the views hidden
T4.5 pass  tableau-parity and semantic-tableau say the views are hidden since P6-T4
T4.6 pass  PR from feat/p6-t4-hide-views merged into dev, CI green
T5.1 pass  ADR-018: the cleanup's checks, quotes by hash only
T5.2 pass  the How-it-was-built page and the two pictures
T5.3 pass  the architecture and process pictures are drawn by script, byte-identical
T5.4 pass  the release notes hold no name, trial or schedule
T5.5 pass  the needs-itay label is gone
T5.6 pass  ADR-018 accepted
T5.7 pass  PRs from docs/p6-t5-amendment, test/p6-t5-acceptance and docs/p6-cleanup merged, CI green
T6.1 hand  hand check, see G11 (item 1): a demo dry run after T4's republish
T6.2 hand  hand check, see G11 (item 2): a backup recording of that run
T6.3 hand  hand check, see G11 (item 3): the summary on GitHub and as PDF, both links
T6.4 hand  hand check, see G11 (item 4): Itay's own end-to-end review, before G12
```

## Details

### T1.1 pass

- Criterion: the P6 acceptance tests (the delivered-rows test is proven by the closing PR)
- Command: `uv run pytest tests/docs tests/tableau/test_p6_hide_views.py -q --deselect tests/docs/test_p6_traceability.py::test_delivered_rows_point_at_passing_checks  → all pass, none failed, xfailed or skipped`

```text
72 passed, 1 deselected, 1 warning in 9.65s
```

### T1.2 pass

- Criterion: G11: every traceability row R1 to A3.3 points at a passing check
- Command: `uv run pytest tests/docs/test_p6_traceability.py -q -k built  → all pass, none failed, xfailed or skipped`

```text
1 passed, 1 deselected in 0.01s
```

### T1.3 pass

- Criterion: G11: every open issue is labelled later
- Command: `gh issue list --repo ItayOfer/solid-hr-demo --state open --limit 1000 --json number,labels --jq '[.[] | select([.labels[].name] | index("later") | not)] | length'  → 0`

```text
0
```

### T1.4 pass

- Criterion: G11: nothing private or secret is tracked
- Command: `make -s check-tracked  → OK`

```text
OK: nothing private or secret is tracked.
```

### T1.5 pass

- Criterion: G11: gitleaks finds no secret in the history
- Command: `gitleaks git --redact --no-banner .  → exit 0`

```text
exit 0
11:05PM INF 375 commits scanned.
11:05PM INF scanned ~10358466 bytes (10.36 MB) in 1.76s
11:05PM INF no leaks found
```

### T1.7 pass

- Criterion: ADR-017 accepted
- Command: `grep -c '**Status:** Accepted' docs/decisions/ADR-017-*.md  → 1`

```text
1
```

### T1.8 pass

- Criterion: PR from test/p6-acceptance merged into dev, CI green
- Command: `gh pr view PR(test/p6-acceptance) --json state,baseRefName; gh pr checks PR(test/p6-acceptance)`

```text
PR #136: ["MERGED","dev"]; gh pr checks exit 0
```

### T2.1 pass

- Criterion: D1: the ERD pictures are drawn from the spec, byte-identical
- Command: `make -s erd-image; git status --porcelain deliverables/  → empty`

```text
exit 0; git status: clean
```

### T2.2 pass

- Criterion: the ERD script and the README quickstart
- Command: `uv run pytest tests/spec/test_erd_image.py tests/semantic/test_p3_readme.py -q  → all pass, none failed, xfailed or skipped`

```text
9 passed in 3.29s
```

### T2.3 pass

- Criterion: D1-D3: sections, links, sample questions that passed, no schedule or personal words
- Command: `uv run pytest tests/docs/test_p6_deliverables.py -q -k test_t2  → all pass, none failed, xfailed or skipped`

```text
6 passed, 4 deselected in 0.08s
```

### T2.4 pass

- Criterion: G11: a fresh clone of dev follows the README and gets an answer
- Command: `make fresh-clone BRANCH=dev < /dev/null  → answer: 830`

```text
exit 0
ran: uv sync --frozen  (exit 0)
server: uv run --frozen --directory $TMP/solid-hr-demo semantic-mcp serve --connection <connection>
answer: 830
sql: SELECT COALESCE(COUNT(*), 0) AS value FROM mart_fct_employee_month WHERE is_active_at_month_end AND month_start_date = CAST('<set>' AS DATE)
Proxy configuration: using environment variable proxy settings
failed to load region from IMDS err=failed to load IMDS session token: dispatch failure: io error: error sending request for url (http://169.254.169.254/latest/
failed to load region from IMDS err=failed to load IMDS session token: dispatch failure: io error: error sending request for url (http://169.254.169.254/latest/
```

### T2.5 pass

- Criterion: PR from docs/p6-summary merged into dev, CI green
- Command: `gh pr view PR(docs/p6-summary) --json state,baseRefName; gh pr checks PR(docs/p6-summary)`

```text
PR #139: ["MERGED","dev"]; gh pr checks exit 0
```

### T3.1 pass

- Criterion: D2: two dashboard links that match Tableau's views; the PDF is current and clean
- Command: `uv run pytest tests/docs/test_p6_deliverables.py -q -k test_t3  → all pass, none failed, xfailed or skipped`

```text
4 passed, 6 deselected, 1 warning in 1.45s
```

### T3.2 pass

- Criterion: ADR-017: the scan allows the site twice in the summary and in those links in the PDF
- Command: `uv run pytest tests/docs/test_p6_scan.py -q  → all pass, none failed, xfailed or skipped`

```text
11 passed in 0.11s
```

### T3.3 pass

- Criterion: PR from feat/p6-t3-links-pdf merged into dev, CI green
- Command: `gh pr view PR(feat/p6-t3-links-pdf) --json state,baseRefName; gh pr checks PR(feat/p6-t3-links-pdf)`

```text
PR #141: ["MERGED","dev"]; gh pr checks exit 0
```

### T4.1 pass

- Criterion: the Tableau build and checks, worksheets unpublished
- Command: `uv run pytest tests/tableau tests/test_tab_tools.py tests/test_tab_build.py -q  → all pass, none failed, xfailed or skipped`

```text
145 passed, 1 warning in 11.03s
```

### T4.2 pass

- Criterion: A2.3: the published views are exactly the two dashboards; 14 checks
- Command: `make -s tableau-check < /dev/null  → last line: checks: 14 ok of 14`

```text
exit 0; last line: checks: 14 ok of 14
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

- Criterion: the last parity and semantic-tableau runs are in T4's PR
- Command: `gh pr view $(gh pr list --repo ItayOfer/solid-hr-demo --state all --head feat/p6-t4-hide-views --json number --jq '.[0].number') --repo ItayOfer/solid-hr-demo --json body --jq .body | tr -d '\r' | grep -E '^views: 51 ok of 51$|^fields: 16 ok of 16$' | sort -u | wc -l | tr -d ' '  → 2`

```text
2
```

### T4.4 pass

- Criterion: make verify passes with the views hidden
- Command: `make -s verify < /dev/null  → exit 0`

```text
exit 0
ok worksheets
ok filters
ok actions
ok colours
ok tooltips
checks: 14 ok of 14
```

### T4.5 pass

- Criterion: tableau-parity and semantic-tableau say the views are hidden since P6-T4
- Command: `make -s tableau-parity|semantic-tableau < /dev/null  → exit 1, 'hidden since P6-T4'`

```text
tableau-parity: exit 2; last line: the 17 worksheet views are hidden since P6-T4 (#113), so this check can't read them. Its last results: P4-gate T4.3 (docs/pha
semantic-tableau: exit 2; last line: the 17 worksheet views are hidden since P6-T4 (#113), so this check can't read them. Its last results: P4-gate T4.3 (docs/p
```

### T4.6 pass

- Criterion: PR from feat/p6-t4-hide-views merged into dev, CI green
- Command: `gh pr view PR(feat/p6-t4-hide-views) --json state,baseRefName; gh pr checks PR(feat/p6-t4-hide-views)`

```text
PR #142: ["MERGED","dev"]; gh pr checks exit 0
```

### T5.1 pass

- Criterion: ADR-018: the cleanup's checks, quotes by hash only
- Command: `uv run pytest tests/docs/test_p6_cleanup.py -q  → all pass, none failed, xfailed or skipped`

```text
31 passed in 2.77s
```

### T5.2 pass

- Criterion: the How-it-was-built page and the two pictures
- Command: `uv run pytest tests/docs/test_p6_built.py -q  → all pass, none failed, xfailed or skipped`

```text
9 passed in 3.64s
```

### T5.3 pass

- Criterion: the architecture and process pictures are drawn by script, byte-identical
- Command: `make -s architecture-image; make -s process-image; git ls-files --error-unmatch docs/architecture.png docs/process.png; git status --porcelain -- docs/architecture.png docs/process.png  → each exit 0, status empty`

```text
make architecture-image: exit 0
make process-image: exit 0
tracked: exit 0; git status: clean
```

### T5.4 pass

- Criterion: the release notes hold no name, trial or schedule
- Command: `for t in v0.1.0 v0.2.0 v0.3.0 v0.4.0 v0.5.0 v0.6.0; do b=$(gh release view $t --repo ItayOfer/solid-hr-demo --json body --jq .body) || b=MISSING; [ -n "$b" ] || b=EMPTY; printf '%s\n' "$b"; done | grep -c -i -E '^(MISSING|EMPTY)$|\bitay\b|\btrial\b|go/no-go|\b(mon|tue|wed|thu|fri|sat|sun)(day|sday|nesday|rsday|urday)?\b|\b[0-9]{1,2}:[0-9]{2}\b'  → 0`

```text
0
```

### T5.5 pass

- Criterion: the needs-itay label is gone
- Command: `gh label list --repo ItayOfer/solid-hr-demo --limit 200 --json name --jq '[.[] | select(.name == "needs-itay")] | length'  → 0`

```text
0
```

### T5.6 pass

- Criterion: ADR-018 accepted
- Command: `grep -c '**Status:** Accepted' docs/decisions/ADR-018-*.md  → 1`

```text
1
```

### T5.7 pass

- Criterion: PRs from docs/p6-t5-amendment, test/p6-t5-acceptance and docs/p6-cleanup merged, CI green
- Command: `gh pr view PR(<branch>) --json state,baseRefName; gh pr checks PR(<branch>), for each`

```text
PR #144: ["MERGED","dev"]; gh pr checks exit 0
PR #145: ["MERGED","dev"]; gh pr checks exit 0
PR #146: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.6 pass

- Criterion: G11: no account identifier anywhere public but ADR-017's two links, this report included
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
gate report docs/phases/P6-gate.md: 0
commit messages: 0
pull requests: 0
pull request review comments: 0
issues: 0
release notes: 0
summary and PDF (ADR-017): the site only inside the two dashboard links
no account identifier found
```
