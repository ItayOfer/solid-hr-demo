"""Gate G0: runs every automated acceptance row of docs/phases/P0.md and writes the report.

The report is docs/phases/P0-gate.md.

Rows T1.1 to T8.2 run first (28 rows), then the report is written, then T9.2 scans everything,
including that fresh report, for account identifiers. The report is rewritten with T9.2's result,
and the gate exits 1 if any of the 29 rows failed. The report is written either way.

Committed output never shows the Snowflake user, role, warehouse or account: they become `<set>`.

Usage: make gate-p0
"""

from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfconn import ROOT, connect  # noqa: E402

REPORT = ROOT / "docs" / "phases" / "P0-gate.md"
MARKER = ROOT / ".private" / ".gate-p0-start"
REPO = "ItayOfer/solid-hr-demo"
SCHEMA = "TEST_SANDBOX.ASSIGNMENT_ITAY"
SHOW_CHECKS = [
    f"SHOW OBJECTS LIKE 'ZZ_PROBE%' IN SCHEMA {SCHEMA}",
    f"SHOW STAGES LIKE 'ZZ_PROBE%' IN SCHEMA {SCHEMA}",
    f"SHOW FILE FORMATS LIKE 'ZZ_PROBE%' IN SCHEMA {SCHEMA}",
]
SECRET_LINE = re.compile(
    r"^(\s*)(user|role|warehouse|account|host|authenticator|password|token)(\s*[:=]\s*).+$",
    re.IGNORECASE | re.M,
)
SNOWFLAKE_HOST = re.compile(r"[A-Za-z0-9_.-]+\.snowflakecomputing\.(com|cn)", re.IGNORECASE)
COLOUR = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
KNOWN: list[str] = []  # the live account identifiers, when sign-in works; masked everywhere


@dataclass
class Run:
    code: int
    out: str  # stdout
    err: str

    @property
    def text(self) -> str:
        return (self.out + ("\n" + self.err if self.err else "")).strip()


@dataclass
class Row:
    id: str
    criterion: str
    command: str
    check: Callable[[], tuple[bool, str]]
    passed: bool = False
    output: str = ""


def sh(cmd: str, timeout: int = 900) -> Run:
    try:
        done = subprocess.run(
            ["bash", "-c", cmd],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return Run(124, "", f"timed out after {timeout}s")
    return Run(done.returncode, done.stdout, done.stderr)


def redact(text: str) -> str:
    """Mask anything that could identify the Snowflake account, and strip terminal colours."""
    text = COLOUR.sub("", text).replace(str(Path.home()), "~")
    text = SECRET_LINE.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}<set>", text)
    text = SNOWFLAKE_HOST.sub(lambda m: f"<set>.snowflakecomputing.{m.group(1)}", text)
    text = re.sub(r"\?[^\s)]*", "?<set>", text)  # URL query strings carry the role and warehouse
    text = re.sub(r"'[^'\n]*'", "'<set>'", text)  # Snowflake quotes role and object names
    for value in sorted(KNOWN, key=len, reverse=True):
        text = re.sub(re.escape(value), "<set>", text, flags=re.IGNORECASE)
    return text


def short(text: str, head: int = 4, tail: int = 14) -> str:
    """The evidence recorded for a row: all of it if it is short, otherwise its first lines (the
    status a check writes first) and its last lines, with a note saying how many were left out."""
    every = [line[:160] for line in redact(text).strip().splitlines()]
    if not every:
        return "(no output)"
    if len(every) <= head + tail:
        return "\n".join(every)
    omitted = len(every) - head - tail
    return "\n".join([*every[:head], f"… {omitted} lines omitted …", *every[-tail:]])


def live_names(conn: Any) -> list[str]:
    """The signed-in user, role and warehouse, so redact() can mask them anywhere."""
    row = conn.cursor().execute("select current_user(), current_role(), current_warehouse()")
    return [str(v) for v in row.fetchone() if v]


def pr_number(branch: str) -> str:
    return sh(
        f"gh pr list --repo {REPO} --state all --head {branch} --json number --jq '.[0].number'"
    ).out.strip()


# Row checks. Each returns (passed, output to record).


def output_is(cmd: str, expected: str) -> Callable[[], tuple[bool, str]]:
    def check() -> tuple[bool, str]:
        r = sh(cmd)
        return r.out.strip() == expected, r.text

    return check


def exits_zero(cmd: str, show: str | None = None) -> Callable[[], tuple[bool, str]]:
    """Pass on exit 0. `show` is a command whose output is recorded as evidence, for checks
    such as `| grep -q` that print nothing themselves."""

    def check() -> tuple[bool, str]:
        r = sh(cmd)
        evidence = sh(show).text if show else r.text
        return r.code == 0, f"exit {r.code}\n{evidence}".strip()

    return check


def count_at_least(cmd: str, minimum: int) -> Callable[[], tuple[bool, str]]:
    def check() -> tuple[bool, str]:
        r = sh(cmd)
        value = r.out.strip()
        return value.isdigit() and int(value) >= minimum, r.text

    return check


def pr_merged_and_green(branch: str) -> Callable[[], tuple[bool, str]]:
    def check() -> tuple[bool, str]:
        n = pr_number(branch)
        if not n:
            return False, f"no PR found from {branch}"
        state = sh(
            f"gh pr view {n} --repo {REPO} --json state,baseRefName --jq '[.state,.baseRefName]'"
        ).out.strip()
        checks = sh(f"gh pr checks {n} --repo {REPO}")
        ok = state == '["MERGED","dev"]' and checks.code == 0
        return ok, f"PR #{n}: {state}; gh pr checks exit {checks.code}"

    return check


def prs_green(*branches: str) -> Callable[[], tuple[bool, str]]:
    def check() -> tuple[bool, str]:
        notes, ok = [], True
        for branch in branches:
            n = pr_number(branch)
            if not n:
                ok = False
                notes.append(f"{branch}: no PR")
                continue
            code = sh(f"gh pr checks {n} --repo {REPO}").code
            ok = ok and code == 0
            notes.append(f"PR #{n} ({branch}): gh pr checks exit {code}")
        return ok, "\n".join(notes)

    return check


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


def run_check(row: Row) -> tuple[bool, str]:
    """Run one row; an unexpected error fails that row instead of stopping the gate."""
    try:
        return row.check()
    except Exception as exc:  # the message may contain the account, so record only its type
        return False, f"check raised {type(exc).__name__}"


def write_report(rows: list[Row], started: dt.datetime, scan_done: bool) -> None:
    commit = sh("git rev-parse --short HEAD").out.strip()
    branch = sh("git rev-parse --abbrev-ref HEAD").out.strip()
    passed = sum(r.passed for r in rows)
    verdict = "PASS" if scan_done and passed == len(rows) else "FAIL"
    summary = [f"{r.id} {'pass' if r.passed else 'fail'}  {r.criterion}" for r in rows]
    summary += [f"{hid} hand  {text}" for hid, text in HAND]
    summary.sort(key=lambda line: [int(x) for x in line.split()[0][1:].split(".")])
    details = []
    for r in rows:
        details += [
            f"### {r.id} {'pass' if r.passed else 'fail'}",
            "",
            f"- Criterion: {r.criterion}",
            f"- Command: `{r.command}`",
            "",
            "```text",
            short(r.output),
            "```",
            "",
        ]
    REPORT.write_text(
        "\n".join(
            [
                "# P0 gate report",
                "",
                "Written by `make gate-p0` (`scripts/gates/gate_p0.py`); do not edit by hand.",
                "Criteria and commands: `docs/phases/P0.md`. Hand checks are listed, not run.",
                "",
                f"- Run: {started:%Y-%m-%d %H:%M %Z}",
                f"- Commit: `{commit}` on `{branch}`",
                f"- Result: **{verdict}**, {passed} of {len(rows)} automated rows pass",
                "",
                "## Summary",
                "",
                "```text",
                *summary,
                "```",
                "",
                "## Details",
                "",
                *details,
            ]
        )
    )


def main() -> int:
    started = dt.datetime.now().astimezone()
    MARKER.parent.mkdir(exist_ok=True)
    MARKER.touch()
    try:  # learn the live identifiers and names, so every recorded output can mask them
        from scan_identifiers import read_identifiers

        KNOWN.extend(read_identifiers())
        with connect() as conn:
            KNOWN.extend(live_names(conn))
    except Exception:
        pass  # no working connection yet: the pattern-based masking still applies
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
