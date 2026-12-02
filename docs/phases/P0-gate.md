# P0 gate report

Written by `make gate-p0` (`scripts/gates/gate_p0.py`); do not edit by hand.
Criteria and commands: `docs/phases/P0.md`. Hand checks are listed, not run.

- Run: 2026-12-03 00:08 IST
- Commit: `2710bb7` on `docs/p0-close`
- Result: **PASS**, 29 of 29 automated rows pass

## Summary

```text
T1.1 pass  main and dev exist on GitHub
T1.2 pass  repo private, default branch dev
T1.3 pass  pre-commit hooks enabled
T1.4 pass  nothing private or secret tracked
T1.5 pass  bootstrap PR merged into dev, CI green
T1.6 pass  7 milestones
T1.7 pass  14 labels
T1.8 pass  at least 9 issues in milestone P0
T2.1 pass  lint and unit tests pass
T2.2 pass  both smoke tests run
T2.3 pass  lockfile up to date
T2.4 pass  Python 3.12
T2.5 pass  CI green on the workspace PR
T3.1 pass  no expected-failure marks left in the doctor tests
T3.2 pass  the three doctor tests pass
T3.3 pass  make doctor exits 0 with 8 lines
T4.1 pass  Snowflake sign-in with no prompt, twice
T4.2 pass  ADR-010 accepted
T5.1 pass  privilege probe: all nine steps allowed
T5.2 pass  probe left nothing behind
T5.3 pass  grants saved to .private/ by this run
T6.1 hand  Tableau Cloud shows the 3 probe rows (G0 hand check 1, done during T6)
T6.2 pass  ADR-005 records the Tableau method
T7.1 pass  CI green on the bootstrap and workspace PRs
T7.2 pass  pre-commit hook blocks what it must
T7.3 pass  Bash guard blocks what it must
T7.4 pass  gitleaks 8.30.1, no leaks in the full history
T8.1 pass  session hook prints the north star
T8.2 pass  session hook names the current phase
T8.3 hand  the north star appears after /clear (G0 hand check 2)
T9.2 pass  no account identifier anywhere public
```

## Details

### T1.1 pass

- Criterion: main and dev exist on GitHub
- Command: `git ls-remote --heads origin main dev | wc -l | tr -d ' '`

```text
2
```

### T1.2 pass

- Criterion: repo private, default branch dev
- Command: `gh api repos/ItayOfer/solid-hr-demo --jq '[.private, .default_branch]'`

```text
[true,"dev"]
```

### T1.3 pass

- Criterion: pre-commit hooks enabled
- Command: `git config core.hooksPath | grep -Eq '(^|/)\.githooks$'`

```text
exit 0
~/dev/solid-hr-demo/.githooks
```

### T1.4 pass

- Criterion: nothing private or secret tracked
- Command: `make -s check-tracked`

```text
exit 0
OK: nothing private or secret is tracked.
```

### T1.5 pass

- Criterion: bootstrap PR merged into dev, CI green
- Command: `gh pr view PR(chore/p0-t1-bootstrap) --json state,baseRefName --jq '[.state,.baseRefName]'; gh pr checks PR(chore/p0-t1-bootstrap)`

```text
PR #10: ["MERGED","dev"]; gh pr checks exit 0
```

### T1.6 pass

- Criterion: 7 milestones
- Command: `gh api 'repos/ItayOfer/solid-hr-demo/milestones?state=all' --jq 'length'`

```text
7
```

### T1.7 pass

- Criterion: 14 labels
- Command: `gh label list --repo ItayOfer/solid-hr-demo --limit 100 --json name --jq '[.[].name | select(test("^(phase:p[0-6]|type:(feat|fix|test|docs|chore)|later|needs-itay)$"))] | length'`

```text
14
```

### T1.8 pass

- Criterion: at least 9 issues in milestone P0
- Command: `gh issue list --repo ItayOfer/solid-hr-demo --milestone P0 --state all --json number --jq 'length'`

```text
12
```

### T2.1 pass

- Criterion: lint and unit tests pass
- Command: `make lint test`

```text
exit 0
uv run ruff check .
All checks passed!
uv run ruff format --check .
… 2 lines omitted …
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-9.2.0, pluggy-1.7.0
rootdir: ~/dev/solid-hr-demo
configfile: pyproject.toml
testpaths: packages, tests
collected 24 items

packages/hr_datagen/tests/test_hr_datagen_smoke.py .                     [  4%]
packages/semantic_mcp/tests/test_semantic_mcp_smoke.py .                 [  8%]
tests/test_doctor.py ............                                        [ 58%]
tests/test_gate_evidence.py .....                                        [ 79%]
tests/test_gate_mask.py .....                                            [100%]

============================= 24 passed in 15.03s ==============================
```

### T2.2 pass

- Criterion: both smoke tests run
- Command: `uv run pytest packages -q -m "not snowflake and not tableau and not llm" | tail -n 1`

```text
exit 0
2 passed in 0.01s
```

### T2.3 pass

- Criterion: lockfile up to date
- Command: `uv lock --check`

```text
exit 0
Resolved 17 packages in 4ms
```

### T2.4 pass

- Criterion: Python 3.12
- Command: `uv run python --version`

```text
exit 0
Python 3.12.13
```

### T2.5 pass

- Criterion: CI green on the workspace PR
- Command: `gh pr checks PR(chore/p0-t2-workspace)`

```text
PR #11 (chore/p0-t2-workspace): gh pr checks exit 0
```

### T3.1 pass

- Criterion: no expected-failure marks left in the doctor tests
- Command: `grep -c xfail tests/test_doctor.py`

```text
0
```

### T3.2 pass

- Criterion: the three doctor tests pass
- Command: `uv run pytest tests/test_doctor.py -q -k "all_present or tool_missing or connection_missing" | tail -n 1`

```text
exit 0
3 passed, 9 deselected in 3.66s
```

### T3.3 pass

- Criterion: make doctor exits 0 with 8 lines
- Command: `make -s doctor`

```text
exit 0, 8 lines
ok   git: version 2.39.5
ok   gh: signed in
ok   uv: version 0.11.28
ok   python 3.12: available to uv
ok   node: version 25.2.1
ok   gitleaks: version 8.30.1
ok   .env: has every key in .env.example (values not checked)
ok   snowflake connection: the one named by SNOWFLAKE_CONNECTION_NAME is set up (sign-in: sf-ping)
```

### T4.1 pass

- Criterion: Snowflake sign-in with no prompt, twice
- Command: `make -s sf-ping < /dev/null (twice)`

```text
run 1: exit 0
user: <set>
role: <set>
warehouse: <set>
database: TEST_SANDBOX
schema: ASSIGNMENT_ITAY
method: programmatic access token
run 2: exit 0
user: <set>
role: <set>
warehouse: <set>
database: TEST_SANDBOX
schema: ASSIGNMENT_ITAY
method: programmatic access token
```

### T4.2 pass

- Criterion: ADR-010 accepted
- Command: `grep -c '\*\*Status:\*\* Accepted' docs/decisions/ADR-010-snowflake-sign-in-for-scripts.md`

```text
1
```

### T5.1 pass

- Criterion: privilege probe: all nine steps allowed
- Command: `make -s sf-probe < /dev/null`

```text
create stage: allowed
create file format: allowed
put: allowed
create table: allowed
copy into: allowed
create view: allowed
comment: allowed
select: allowed (3 rows through the view)
drop: allowed
grants and warehouse recorded in .private/snowflake-access.md
all nine steps allowed
```

### T5.2 pass

- Criterion: probe left nothing behind
- Command: `SHOW OBJECTS LIKE 'ZZ_PROBE%' IN SCHEMA TEST_SANDBOX.ASSIGNMENT_ITAY; SHOW STAGES LIKE 'ZZ_PROBE%' IN SCHEMA TEST_SANDBOX.ASSIGNMENT_ITAY; SHOW FILE FORMATS LIKE 'ZZ_PROBE%' IN SCHEMA TEST_SANDBOX.ASSIGNMENT_ITAY`

```text
SHOW OBJECTS: 0 rows
SHOW STAGES: 0 rows
SHOW FILE FORMATS: 0 rows
```

### T5.3 pass

- Criterion: grants saved to .private/ by this run
- Command: `test -s .private/snowflake-access.md; find .private/snowflake-access.md -newer .private/.gate-p0-start | grep -c .`

```text
exists and not empty: True; newer than this run's start: 1
```

### T6.2 pass

- Criterion: ADR-005 records the Tableau method
- Command: `grep -c "_Filled at G0" docs/decisions/ADR-005-tableau-sign-in-order.md; grep -cE '^- \*\*Method:\*\* (token|OAuth|key pair|own connector)' docs/decisions/ADR-005-tableau-sign-in-order.md`

```text
placeholder lines: 0; method lines: 1
```

### T7.1 pass

- Criterion: CI green on the bootstrap and workspace PRs
- Command: `gh pr checks PR(chore/p0-t1-bootstrap); gh pr checks PR(chore/p0-t2-workspace)`

```text
PR #10 (chore/p0-t1-bootstrap): gh pr checks exit 0
PR #11 (chore/p0-t2-workspace): gh pr checks exit 0
```

### T7.2 pass

- Criterion: pre-commit hook blocks what it must
- Command: `bash scripts/guards/test-pre-commit.sh`

```text
exit 0
ok   blocked  commit on main
ok   blocked  commit on dev
ok   blocked  .private/x staged
ok   blocked  .env staged
ok   blocked  key.p8 staged
ok   allowed  normal file on a task branch
ok   allowed  git rm --cached .env (deletion)

All pre-commit checks passed.
```

### T7.3 pass

- Criterion: Bash guard blocks what it must
- Command: `bash scripts/guards/test-guard-bash.sh`

```text
exit 0
ok   2  ALLOW_PROTECTED_COMMIT=1 git commit -m x
ok   2  export ALLOW_PROTECTED_COMMIT=1
ok   2  env ALLOW_PROTECTED_COMMIT=1 git commit -m x
… 43 lines omitted …
ok   0  git config core.hooksPath 2>/dev/null
ok   0  git check-ignore -q .env
ok   0  git commit -m "handle the -name flag"
ok   0  git status --short
ok   0  grep ALLOW_PROTECTED_COMMIT .githooks/pre-commit
ok   0  git push -u origin feat/p0-t3-doctor
ok   0  git push --force-with-lease origin feat/p0-t3-doctor
ok   0  git push -u origin docs/p0-close
ok   0  cat .env.example
ok   0  git add .env.example
ok   0  git commit -m "feat(doctor): check tools"
ok   0  ls -la

All guard checks passed.
```

### T7.4 pass

- Criterion: gitleaks 8.30.1, no leaks in the full history
- Command: `gitleaks version; gitleaks git --redact --no-banner .`

```text
gitleaks version: 8.30.1
12:09AM INF 52 commits scanned.
12:09AM INF scanned ~522062 bytes (522.06 KB) in 177ms
12:09AM INF no leaks found
```

### T8.1 pass

- Criterion: session hook prints the north star
- Command: `bash scripts/hooks/session-context.sh | grep -c "Traceability"`

```text
1
```

### T8.2 pass

- Criterion: session hook names the current phase
- Command: `bash scripts/hooks/session-context.sh | grep -q "Current phase: $(cat docs/phases/CURRENT)"`

```text
exit 0
Current phase: P0 (spec: docs/phases/P0.md) | branch: docs/p0-close
```

### T9.2 pass

- Criterion: no account identifier anywhere public
- Command: `make -s scan-identifiers < /dev/null`

```text
exit 0
tracked files: 0
gate report: 0
commit messages: 0
pull requests: 0
pull request review comments: 0
issues: 0
no account identifier found
```
