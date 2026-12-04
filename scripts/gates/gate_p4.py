"""Gate G8: runs every automated acceptance row of docs/phases/P4.md and writes the report.

The report is docs/phases/P4-gate.md.

The 19 rows other than T1.9 run in task order. T4.3 and T4.4 rewrite the committed parity export and
screenshots from the live workbook. Each first requires its folder to be clean (so a gate run never
wipes work in progress) and fails without running if it isn't; T4.3 then checks that the export is
reproduced exactly; afterwards both folders are restored as committed, untracked files included, so
the tree is never left dirty. Then the report is written, T1.9 scans everything (that fresh report
included) for account identifiers, the report is rewritten with T1.9's result, and the gate exits 1
if any of the 20 rows failed. Hand checks (G8) are listed, not run.

Usage: make gate-p4
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gatelib import (  # noqa: E402
    REPO,
    Check,
    Row,
    count_at_least,
    exits_zero,
    learn_known,
    pr_merged_and_green,
    pr_number,
    run_check,
    sh,
    write_report,
)
from sfconn import ROOT  # noqa: E402

REPORT = ROOT / "docs" / "phases" / "P4-gate.md"
ADR014 = "docs/decisions/ADR-014-tableau-data-model.md"
ADR015 = "docs/decisions/ADR-015-tableau-built-by-script.md"
EXPORT = "tableau/parity/export"
SCREENSHOTS = "tableau/screenshots"
PNGS = [f"{SCREENSHOTS}/attendance_anomalies.png", f"{SCREENSHOTS}/retention_risk.png"]
PNG_SIGNATURE = "89504e470d0a1a0a"
LONG = 3600  # seconds: the parity check reads 51 views and runs 51 queries


def pytest_passes(files: str, count: int) -> Check:
    """Pass when pytest's last line starts with `<count> passed`."""

    def check() -> tuple[bool, str]:
        r = sh(f"uv run pytest {files} -q | tail -n 1", timeout=LONG)
        last = r.out.strip()
        return bool(re.match(rf"^{count} passed( |,|$)", last)), r.text or f"exit {r.code}"

    return check


def pytest_row(row_id: str, criterion: str, files: str, count: int) -> Row:
    return Row(
        row_id,
        criterion,
        f"uv run pytest {files} -q | tail -n 1  → {count} passed",
        pytest_passes(files, count),
    )


def merged_row(row_id: str, branch: str) -> Row:
    return Row(
        row_id,
        f"PR from {branch} merged into dev, CI green",
        f"gh pr view PR({branch}) --json state,baseRefName; gh pr checks PR({branch})",
        pr_merged_and_green(branch),
    )


def dirty(folder: str) -> str:
    """What `git status` reports for a folder: empty when it is as committed."""
    return sh(f"git status --porcelain -- {folder}").out.strip()


def restore(folder: str) -> str:
    """Put a folder back as committed, untracked files included, and say what was there."""
    untracked = sh(f"git ls-files --others --exclude-standard -- {folder}").out.strip()
    sh(f"git checkout -- {folder}")
    sh(f"git clean -fd -- {folder}")
    return f"restored {folder} as committed; untracked files removed: {untracked or 'none'}"


def run_target(target: str) -> tuple[int, str, str]:
    """`make -s <target>` with input closed: exit code, last non-empty line, evidence."""
    r = sh(f"make -s {target} < /dev/null", timeout=LONG)
    lines = [line for line in r.out.splitlines() if line.strip()]
    last = lines[-1].strip() if lines else ""
    return r.code, last, r.text


def last_line_is(target: str, expected: str) -> Check:
    """`make -s <target>` exits 0 and its last non-empty line is exactly `expected`."""

    def check() -> tuple[bool, str]:
        code, last, text = run_target(target)
        return code == 0 and last == expected, f"exit {code}; last line: {last or '(none)'}\n{text}"

    return check


# --- T1 ---------------------------------------------------------------------------------------


def marks_removed() -> tuple[bool, str]:
    left = sh("grep -rl 'pytest.mark.xfail' tests/tableau | wc -l | tr -d ' '").out.strip()
    return left == "0", f"files still marked xfail in tests/tableau: {left}"


def decision_record() -> tuple[bool, str]:
    accepted = sh(f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR014}").out.strip()
    pending = sh(f"grep -c '_Filled at G8' {ADR014}").out.strip()
    accepted15 = sh(f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR015}").out.strip()
    pending15 = sh(f"grep -c '_Filled in T3' {ADR015}").out.strip()
    ok = accepted == "1" and pending == "0" and accepted15 == "1" and pending15 == "0"
    return ok, (
        f"ADR-014 accepted lines: {accepted}; result still to fill: {pending}. "
        f"ADR-015 accepted lines: {accepted15}; result still to fill: {pending15}"
    )


def first_run_shown() -> tuple[bool, str]:
    n = pr_number("test/p4-acceptance")
    if not n:
        return False, "no PR found from test/p4-acceptance"
    body = f"gh pr view {n} --repo {REPO} --json body --jq .body"
    fails = sh(f"{body} | grep -cE '^(T2\\.1|T4\\.1) fail'").out.strip()
    exits = sh(f"{body} | grep -c 'exit 1'").out.strip()
    ok = fails == "2" and exits.isdigit() and int(exits) >= 1
    return ok, f"PR #{n}: failing first-run rows shown: {fails}; lines with exit 1: {exits}"


def scan() -> tuple[bool, str]:
    r = sh("make -s scan-identifiers < /dev/null")
    line = "gate report docs/phases/P4-gate.md: 0"
    ok = r.code == 0 and line in r.out.splitlines()
    return ok, f"exit {r.code}\n{r.text}"


# --- T4 ---------------------------------------------------------------------------------------


def parity_and_export() -> tuple[bool, str]:
    """T4.3: every view equals its reference in the three states; the export is reproduced."""
    before = dirty(EXPORT)
    if before:
        return False, f"{EXPORT} has uncommitted changes, so the row did not run:\n{before}"
    code, last, text = run_target("tableau-parity")
    left = sh(f"git status --porcelain -- {EXPORT} | wc -l | tr -d ' '").out.strip()
    note = restore(EXPORT)
    ok = code == 0 and last == "views: 51 ok of 51" and left == "0"
    shown = f"exit {code}; last line: {last or '(none)'}; export files changed or new: {left}"
    return ok, f"{shown}\n{note}\n{text}"


def screenshots() -> tuple[bool, str]:
    """T4.4: both dashboards rendered afresh as PNGs; then the committed images are restored."""
    before = dirty(SCREENSHOTS)
    if before:
        return False, f"{SCREENSHOTS} has uncommitted changes, so the row did not run:\n{before}"
    for name in PNGS:  # only images this run writes can pass; the restore brings them back
        (ROOT / name).unlink(missing_ok=True)
    code, _, text = run_target("tableau-screenshots")
    found = {}
    for name in PNGS:
        exists = (ROOT / name).exists()
        found[name] = exists and sh(f"head -c 8 {name} | xxd -p").out.strip() == PNG_SIGNATURE
    note = restore(SCREENSHOTS)
    shown = ", ".join(
        f"{name}: {'png' if ok else 'missing or not a png'}" for name, ok in found.items()
    )
    return code == 0 and all(found.values()), f"exit {code}; {shown}\n{note}\n{text}"


N4 = "grep -cE '^\\| N4 .*\\| provided \\(2026-' docs/process/needs-from-you.md"


def n4_provided() -> tuple[bool, str]:
    found = sh(N4).out.strip()
    return found == "1", f"N4 provided lines: {found}"


ISSUES = f"gh issue list --repo {REPO} --milestone P4 --state all --json number --jq 'length'"

ROWS = [
    Row("T1.1", "lint and unit tests pass", "make lint test", exits_zero("make lint test")),
    merged_row("T1.2", "test/p4-acceptance"),
    Row("T1.3", "at least 4 issues in milestone P4", ISSUES, count_at_least(ISSUES, 4)),
    Row(
        "T1.4",
        "no expected-failure marks left in tests/tableau",
        "grep -rl 'pytest.mark.xfail' tests/tableau | wc -l",
        marks_removed,
    ),
    Row(
        "T1.5",
        "ADR-014 and ADR-015 accepted, their results recorded",
        f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR014} {ADR015}; grep -c '_Filled …' (both)",
        decision_record,
    ),
    Row(
        "T1.6",
        "nothing private or secret tracked",
        "make -s check-tracked",
        exits_zero("make -s check-tracked"),
    ),
    Row(
        "T1.7",
        "no leaks in the full history",
        "gitleaks git --redact --no-banner .",
        exits_zero("gitleaks git --redact --no-banner ."),
    ),
    Row(
        "T1.8",
        "the acceptance PR shows its first gate run failing",
        "gh pr view PR(test/p4-acceptance) --json body --jq .body "
        "| grep -cE '^(T2\\.1|T4\\.1) fail'; … | grep -c 'exit 1'",
        first_run_shown,
    ),
    pytest_row(
        "T1.10",
        "the reference SQL covers every worksheet, reproduces the glossary on the fixture, renders",
        "tests/tableau/test_p4_reference.py",
        6,
    ),
    pytest_row(
        "T2.1",
        "the workbook spec follows the sketches, the glossary and ADR-014; the guide covers it",
        "tests/tableau/test_p4_workbook_spec.py tests/tableau/test_p4_guide.py",
        12,
    ),
    merged_row("T2.2", "feat/p4-t2-guide"),
    pytest_row(
        "T3.4",
        "ADR-015: the generated workbook is valid and passes the 14 checks before it is published",
        "tests/tableau/test_p4_build.py",
        5,
    ),
    merged_row("T3.5", "feat/p4-t3-build"),
    pytest_row(
        "T4.1",
        "the 14 checks, the parity comparison and the sign-in settings, on fakes",
        "tests/tableau/test_p4_tools.py",
        9,
    ),
    Row(
        "T4.2",
        "G8, A2.1-A2.3: the published workbook and extract match the workbook spec, 14 checks",
        "make -s tableau-check < /dev/null  → last line: checks: 14 ok of 14",
        last_line_is("tableau-check", "checks: 14 ok of 14"),
    ),
    Row(
        "T4.3",
        "G8: every number in every view equals its reference SQL, in three states",
        "make -s tableau-parity < /dev/null  → last line: views: 51 ok of 51; "
        f"git status --porcelain -- {EXPORT} | wc -l  → 0",
        parity_and_export,
    ),
    Row(
        "T4.4",
        "both dashboards rendered as images",
        "make -s tableau-screenshots < /dev/null; head -c 8 <png> | xxd -p  → 89504e470d0a1a0a",
        screenshots,
    ),
    Row("T4.5", "N4 recorded as provided", N4, n4_provided),
    merged_row("T4.6", "feat/p4-t4-checks"),
]

SCAN = Row(
    "T1.9",
    "no account identifier anywhere public, this report included",
    "make -s scan-identifiers < /dev/null",
    scan,
)

HAND = [
    ("T3.1", "hand check, see G8 (item 1): the dashboard checklist on both dashboards"),
    ("T3.2", "hand check, see G8 (item 2): South, January to March 2025, and the story's clicks"),
    ("T3.3", "hand check, see G8 (item 3): a second account (N5) opens both dashboard links"),
]


def main() -> int:
    started = dt.datetime.now().astimezone()
    learn_known()
    rows = list(ROWS)
    for row in rows:
        row.passed, row.output = run_check(row)
        print(f"{row.id} {'pass' if row.passed else 'fail'}  {row.criterion}", flush=True)

    SCAN.passed, SCAN.output = False, "not run yet"
    write_report(REPORT, "P4", [*rows, SCAN], HAND, started, scan_done=False)
    SCAN.passed, SCAN.output = run_check(SCAN)
    print(f"{SCAN.id} {'pass' if SCAN.passed else 'fail'}  {SCAN.criterion}")
    rows.append(SCAN)
    write_report(REPORT, "P4", rows, HAND, started, scan_done=True)

    passed = sum(r.passed for r in rows)
    print(f"\n{passed} of {len(rows)} automated rows pass. Report: docs/phases/P4-gate.md")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
