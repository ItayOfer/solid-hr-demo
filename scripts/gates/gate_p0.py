"""Gate G0: runs every automated acceptance row of docs/phases/P0.md and writes the report.

The report is docs/phases/P0-gate.md.

Rows T1.1 to T8.2 run first (28 rows), then the report is written, then T9.2 scans everything,
including that fresh report, for account identifiers. The report is rewritten with T9.2's result,
and the gate exits 1 if any of the 29 rows failed. The report is written either way.

Committed output never shows the Snowflake user, role, warehouse or account: they become `<set>`.
The shared helpers live in gatelib.py (moved there in P1-T1); the names below that tests use
(KNOWN, redact, short, live_names) are gatelib's own objects.

Usage: make gate-p0
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gatelib import (  # noqa: E402, F401  (KNOWN, redact, short, live_names: used by tests)
    KNOWN,
    REPO,
    Row,
    count_at_least,
    exits_zero,
    learn_known,
    live_names,
    output_is,
    pr_merged_and_green,
    prs_green,
    redact,
    run_check,
    sh,
    short,
)
from gatelib import write_report as write_gate_report  # noqa: E402
from sfconn import ROOT, connect  # noqa: E402

REPORT = ROOT / "docs" / "phases" / "P0-gate.md"
MARKER = ROOT / ".private" / ".gate-p0-start"
SCHEMA = "TEST_SANDBOX.ASSIGNMENT_ITAY"
SHOW_CHECKS = [
    f"SHOW OBJECTS LIKE 'ZZ_PROBE%' IN SCHEMA {SCHEMA}",
    f"SHOW STAGES LIKE 'ZZ_PROBE%' IN SCHEMA {SCHEMA}",
    f"SHOW FILE FORMATS LIKE 'ZZ_PROBE%' IN SCHEMA {SCHEMA}",
]


def sf_ping_twice() -> tuple[bool, str]:
    method = re.compile(r"^method: (programmatic access token|key pair)$", re.M)
    notes, ok = [], True
    for attempt in (1, 2):
        r = sh("make -s sf-ping < /dev/null")
        good = r.code == 0 and bool(method.search(r.out))
        ok = ok and good
        notes.append(f"run {attempt}: exit {r.code}\n{r.text}")
    return ok, "\n".join(notes)


probe = {"passed": False}


def sf_probe() -> tuple[bool, str]:
    r = sh("make -s sf-probe < /dev/null")
    probe["passed"] = r.code == 0
    return r.code == 0, r.text or f"exit {r.code}"


def probe_cleanup() -> tuple[bool, str]:
    if not probe["passed"]:
        return False, "not run: T5.1 did not pass in this run"
    try:
        with connect() as conn:
            cur = conn.cursor()
            counts = [len(cur.execute(sql).fetchall()) for sql in SHOW_CHECKS]
    except Exception as exc:  # the message may contain the account, so record only its type
        return False, f"could not query Snowflake: {type(exc).__name__}"
    lines = [
        f"{sql.split(' LIKE')[0]}: {n} rows" for sql, n in zip(SHOW_CHECKS, counts, strict=True)
    ]
    return all(n == 0 for n in counts), "\n".join(lines)


def grants_written() -> tuple[bool, str]:
    if not probe["passed"]:
        return False, "not run: T5.1 did not pass in this run"
    exists = sh("test -s .private/snowflake-access.md").code == 0
    fresh = sh("find .private/snowflake-access.md -newer .private/.gate-p0-start | grep -c .")
    ok = exists and fresh.out.strip() == "1"
    return ok, f"exists and not empty: {exists}; newer than this run's start: {fresh.out.strip()}"


def adr005_result() -> tuple[bool, str]:
    adr = "docs/decisions/ADR-005-tableau-sign-in-order.md"
    placeholder = sh(f'grep -c "_Filled at G0" {adr}').out.strip()
    method = sh(f"grep -cE '^- \\*\\*Method:\\*\\* (token|OAuth|key pair|own connector)' {adr}")
    ok = placeholder == "0" and method.out.strip() == "1"
    return ok, f"placeholder lines: {placeholder}; method lines: {method.out.strip()}"


def gitleaks() -> tuple[bool, str]:
    version = sh("gitleaks version").out.strip()
    scan = sh("gitleaks git --redact --no-banner .")
    ok = version == "8.30.1" and scan.code == 0
    return ok, f"gitleaks version: {version}\n{scan.text}"


def doctor() -> tuple[bool, str]:
    r = sh("make -s doctor")
    lines = r.out.count("\n")  # what `make -s doctor | wc -l` counts
    return r.code == 0 and lines == 8, f"exit {r.code}, {lines} lines\n{r.text}"


PYTEST_PACKAGES = 'uv run pytest packages -q -m "not snowflake and not tableau and not llm"'
PYTEST_DOCTOR = (
    'uv run pytest tests/test_doctor.py -q -k "all_present or tool_missing or connection_missing"'
)
LIMITS = "^(phase:p[0-6]|type:(feat|fix|test|docs|chore)|later|needs-itay)$"
SESSION = "bash scripts/hooks/session-context.sh"

ROWS = [
    Row(
        "T1.1",
        "main and dev exist on GitHub",
        "git ls-remote --heads origin main dev | wc -l | tr -d ' '",
        output_is("git ls-remote --heads origin main dev | wc -l | tr -d ' '", "2"),
    ),
    Row(
        "T1.2",
        "repo private, default branch dev",
        f"gh api repos/{REPO} --jq '[.private, .default_branch]'",
        output_is(f"gh api repos/{REPO} --jq '[.private, .default_branch]'", '[true,"dev"]'),
    ),
    Row(
        "T1.3",
        "pre-commit hooks enabled",
        "git config core.hooksPath | grep -Eq '(^|/)\\.githooks$'",
        exits_zero(
            "git config core.hooksPath | grep -Eq '(^|/)\\.githooks$'",
            show="git config core.hooksPath",
        ),
    ),
    Row(
        "T1.4",
        "nothing private or secret tracked",
        "make -s check-tracked",
        exits_zero("make -s check-tracked"),
    ),
    Row(
        "T1.5",
        "bootstrap PR merged into dev, CI green",
        "gh pr view PR(chore/p0-t1-bootstrap) --json state,baseRefName "
        "--jq '[.state,.baseRefName]'; gh pr checks PR(chore/p0-t1-bootstrap)",
        pr_merged_and_green("chore/p0-t1-bootstrap"),
    ),
    Row(
        "T1.6",
        "7 milestones",
        f"gh api 'repos/{REPO}/milestones?state=all' --jq 'length'",
        output_is(f"gh api 'repos/{REPO}/milestones?state=all' --jq 'length'", "7"),
    ),
    Row(
        "T1.7",
        "14 labels",
        f"gh label list --repo {REPO} --limit 100 --json name "
        f"--jq '[.[].name | select(test(\"{LIMITS}\"))] | length'",
        output_is(
            f"gh label list --repo {REPO} --limit 100 --json name "
            f"--jq '[.[].name | select(test(\"{LIMITS}\"))] | length'",
            "14",
        ),
    ),
    Row(
        "T1.8",
        "at least 9 issues in milestone P0",
        f"gh issue list --repo {REPO} --milestone P0 --state all --json number --jq 'length'",
        count_at_least(
            f"gh issue list --repo {REPO} --milestone P0 --state all --json number --jq 'length'", 9
        ),
    ),
    Row("T2.1", "lint and unit tests pass", "make lint test", exits_zero("make lint test")),
    Row(
        "T2.2",
        "both smoke tests run",
        f"{PYTEST_PACKAGES} | tail -n 1",
        exits_zero(
            f"{PYTEST_PACKAGES} | tail -n 1 | grep -Eq '^2 passed( |,|$)'",
            show=f"{PYTEST_PACKAGES} | tail -n 1",
        ),
    ),
    Row("T2.3", "lockfile up to date", "uv lock --check", exits_zero("uv lock --check")),
    Row(
        "T2.4",
        "Python 3.12",
        "uv run python --version",
        exits_zero(
            "uv run python --version | grep -Eq '^Python 3\\.12'", show="uv run python --version"
        ),
    ),
    Row(
        "T2.5",
        "CI green on the workspace PR",
        "gh pr checks PR(chore/p0-t2-workspace)",
        prs_green("chore/p0-t2-workspace"),
    ),
    Row(
        "T3.1",
        "no expected-failure marks left in the doctor tests",
        "grep -c xfail tests/test_doctor.py",
        output_is("grep -c xfail tests/test_doctor.py", "0"),
    ),
    Row(
        "T3.2",
        "the three doctor tests pass",
        f"{PYTEST_DOCTOR} | tail -n 1",
        exits_zero(
            f"{PYTEST_DOCTOR} | tail -n 1 | grep -Eq '^3 passed( |,|$)'",
            show=f"{PYTEST_DOCTOR} | tail -n 1",
        ),
    ),
    Row("T3.3", "make doctor exits 0 with 8 lines", "make -s doctor", doctor),
    Row(
        "T4.1",
        "Snowflake sign-in with no prompt, twice",
        "make -s sf-ping < /dev/null (twice)",
        sf_ping_twice,
    ),
    Row(
        "T4.2",
        "ADR-010 accepted",
        "grep -c '\\*\\*Status:\\*\\* Accepted' "
        "docs/decisions/ADR-010-snowflake-sign-in-for-scripts.md",
        output_is(
            "grep -c '\\*\\*Status:\\*\\* Accepted' "
            "docs/decisions/ADR-010-snowflake-sign-in-for-scripts.md",
            "1",
        ),
    ),
    Row(
        "T5.1", "privilege probe: all nine steps allowed", "make -s sf-probe < /dev/null", sf_probe
    ),
    Row(
        "T5.2",
        "probe left nothing behind",
        "; ".join(SHOW_CHECKS),
        probe_cleanup,
    ),
    Row(
        "T5.3",
        "grants saved to .private/ by this run",
        "test -s .private/snowflake-access.md; "
        "find .private/snowflake-access.md -newer .private/.gate-p0-start | grep -c .",
        grants_written,
    ),
    Row(
        "T6.2",
        "ADR-005 records the Tableau method",
        'grep -c "_Filled at G0" docs/decisions/ADR-005-tableau-sign-in-order.md; '
        "grep -cE '^- \\*\\*Method:\\*\\* (token|OAuth|key pair|own connector)' "
        "docs/decisions/ADR-005-tableau-sign-in-order.md",
        adr005_result,
    ),
    Row(
        "T7.1",
        "CI green on the bootstrap and workspace PRs",
        "gh pr checks PR(chore/p0-t1-bootstrap); gh pr checks PR(chore/p0-t2-workspace)",
        prs_green("chore/p0-t1-bootstrap", "chore/p0-t2-workspace"),
    ),
    Row(
        "T7.2",
        "pre-commit hook blocks what it must",
        "bash scripts/guards/test-pre-commit.sh",
        exits_zero("bash scripts/guards/test-pre-commit.sh"),
    ),
    Row(
        "T7.3",
        "Bash guard blocks what it must",
        "bash scripts/guards/test-guard-bash.sh",
        exits_zero("bash scripts/guards/test-guard-bash.sh"),
    ),
    Row(
        "T7.4",
        "gitleaks 8.30.1, no leaks in the full history",
        "gitleaks version; gitleaks git --redact --no-banner .",
        gitleaks,
    ),
    Row(
        "T8.1",
        "session hook prints the north star",
        f'{SESSION} | grep -c "Traceability"',
        count_at_least(f'{SESSION} | grep -c "Traceability"', 1),
    ),
    Row(
        "T8.2",
        "session hook names the current phase",
        f'{SESSION} | grep -q "Current phase: $(cat docs/phases/CURRENT)"',
        exits_zero(
            f'{SESSION} | grep -q "Current phase: $(cat docs/phases/CURRENT)"',
            show=f'{SESSION} | grep "Current phase"',
        ),
    ),
]
SCAN = Row(
    "T9.2",
    "no account identifier anywhere public",
    "make -s scan-identifiers < /dev/null",
    exits_zero("make -s scan-identifiers < /dev/null"),
)
HAND = [
    ("T6.1", "Tableau Cloud shows the 3 probe rows (G0 hand check 1, done during T6)"),
    ("T8.3", "the north star appears after /clear (G0 hand check 2)"),
]


def write_report(rows: list[Row], started: dt.datetime, scan_done: bool) -> None:
    write_gate_report(REPORT, "P0", rows, HAND, started, scan_done)


def main() -> int:
    started = dt.datetime.now().astimezone()
    MARKER.parent.mkdir(exist_ok=True)
    MARKER.touch()
    learn_known()
    rows = list(ROWS)
    for row in rows:
        row.passed, row.output = run_check(row)
        print(f"{row.id} {'pass' if row.passed else 'fail'}  {row.criterion}", flush=True)

    SCAN.passed, SCAN.output = False, "not run yet"
    write_report([*rows, SCAN], started, scan_done=False)
    SCAN.passed, SCAN.output = run_check(SCAN)
    print(f"{SCAN.id} {'pass' if SCAN.passed else 'fail'}  {SCAN.criterion}")
    rows.append(SCAN)
    write_report(rows, started, scan_done=True)

    passed = sum(r.passed for r in rows)
    print(f"\n{passed} of {len(rows)} automated rows pass. Report: docs/phases/P0-gate.md")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
