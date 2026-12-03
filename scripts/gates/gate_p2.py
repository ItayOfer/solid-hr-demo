"""Gate G5: runs every automated acceptance row of docs/phases/P2.md and writes the report.

The report is docs/phases/P2-gate.md.

The 33 rows other than T1.9 run in order, so the gate rebuilds everything from the seed: T2.2
generates the files, T3.2 loads them, T4.2 and T5.2 build with dbt, and the later rows check the
result. Then the report is written, T1.9 scans everything (that fresh report included) for account
identifiers, the report is rewritten with T1.9's result, and the gate exits 1 if any of the 34
rows failed. The report is written either way. Hand checks (G5) are listed, not run.

Usage: make gate-p2
"""

from __future__ import annotations

import datetime as dt
import functools
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gatelib import (  # noqa: E402
    REPO,
    Check,
    Row,
    Run,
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

REPORT = ROOT / "docs" / "phases" / "P2-gate.md"
ADR012 = "docs/decisions/ADR-012-data-pipeline.md"
LONG = 3600  # seconds: generating, loading and dbt builds take minutes, not seconds
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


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


def dbt_summary(output: str) -> dict[str, int]:
    """dbt's closing line, `Done. PASS=… WARN=… ERROR=… SKIP=… … TOTAL=…`, as numbers. dbt may
    put a time before it and colour it."""
    plain = ANSI.sub("", output)
    lines = [line for line in plain.splitlines() if "Done." in line and "PASS=" in line]
    if not lines:
        return {}
    return {key: int(value) for key, value in re.findall(r"([A-Z-]+)=(\d+)", lines[-1])}


def clean(summary: dict[str, int], count: int | None = None) -> bool:
    """WARN=0, ERROR=0, SKIP=0 and PASS equal to TOTAL (and to `count`, when given)."""
    if not summary or "PASS" not in summary or "TOTAL" not in summary:
        return False
    zeros = all(summary.get(k, 0) == 0 for k in ("WARN", "ERROR", "SKIP"))
    total = summary["PASS"] == summary["TOTAL"]
    return zeros and total and (count is None or summary["PASS"] == count)


def exits_zero_long(cmd: str) -> Check:
    """Pass on exit 0, allowing LONG seconds: from T2 on, the tests generate the data twice."""

    def check() -> tuple[bool, str]:
        r = sh(cmd, timeout=LONG)
        return r.code == 0, f"exit {r.code}\n{r.text}".strip()

    return check


def dbt_make(target: str, count: int | None = None) -> Check:
    """A make target that runs dbt: exit 0 and a clean summary."""

    def check() -> tuple[bool, str]:
        r = sh(f"make -s {target} < /dev/null", timeout=LONG)
        summary = dbt_summary(r.out)
        ok = r.code == 0 and clean(summary, count)
        return ok, f"exit {r.code}; summary {summary or 'not found'}\n{r.text}"

    return check


def dbt_check(args: str, count: int | None = None) -> Check:
    def check() -> tuple[bool, str]:
        r = sh(f'make -s dbt ARGS="{args}" < /dev/null', timeout=LONG)
        summary = dbt_summary(r.out)
        ok = r.code == 0 and clean(summary, count)
        return ok, f"exit {r.code}; summary {summary or 'not found'}\n{r.text}"

    return check


# --- T1 ---------------------------------------------------------------------------------------


def decision_record() -> tuple[bool, str]:
    accepted = sh(f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR012}").out.strip()
    pending = sh(f"grep -c '_Filled at P2-T4' {ADR012}").out.strip()
    ok = accepted == "1" and pending == "0"
    return ok, f"ADR-012 accepted lines: {accepted}; result still to fill: {pending}"


def marks_removed() -> tuple[bool, str]:
    xfail = sh("grep -rl xfail tests/data | wc -l | tr -d ' '").out.strip()
    disabled = sh("grep -rl 'enabled=false' pipeline/tests | wc -l | tr -d ' '").out.strip()
    ok = xfail == "0" and disabled == "0"
    return ok, f"files with xfail in tests/data: {xfail}; disabled dbt tests: {disabled}"


def first_run_shown() -> tuple[bool, str]:
    n = pr_number("test/p2-acceptance")
    if not n:
        return False, "no PR found from test/p2-acceptance"
    body = f"gh pr view {n} --repo {REPO} --json body --jq .body"
    fails = sh(f"{body} | grep -cE '^(T2\\.1|T3\\.1|T4\\.1|T5\\.1|T6\\.1) fail'").out.strip()
    exits = sh(f"{body} | grep -c 'exit 1'").out.strip()
    ok = fails == "5" and exits.isdigit() and int(exits) >= 1
    return ok, f"PR #{n}: failing first-run rows shown: {fails}; lines with exit 1: {exits}"


def gates_wording() -> tuple[bool, str]:
    whole = sh("grep -c 'whole-history average' docs/gates.md").out.strip()
    monthly = sh("grep -c 'monthly rates inside' docs/gates.md").out.strip()
    ok = whole.isdigit() and int(whole) >= 1 and monthly == "0"
    return ok, f"'whole-history average' lines: {whole}; 'monthly rates inside' lines: {monthly}"


def scan() -> tuple[bool, str]:
    r = sh("make -s scan-identifiers < /dev/null")
    line = "gate report docs/phases/P2-gate.md: 0"
    ok = r.code == 0 and line in r.out.splitlines()
    return ok, f"exit {r.code}\n{r.text}"


# --- T2 ---------------------------------------------------------------------------------------


def same_seed() -> tuple[bool, str]:
    make = sh("make -s data", timeout=LONG)
    folder = tempfile.mkdtemp(prefix="p2-gate-")
    try:
        again = sh(f"uv run python -m hr_datagen.generate --out {folder}", timeout=LONG)
        diff = sh(f"diff -r data/out {folder}")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    ok = make.code == 0 and again.code == 0 and diff.code == 0 and not diff.out.strip()
    return ok, "\n".join(
        [
            f"make -s data: exit {make.code}",
            f"second run into a temporary folder: exit {again.code}",
            f"diff -r data/out <that folder>: exit {diff.code}",
            (diff.text or "(identical)").replace(folder, "$TMP"),
        ]
    )


def schema_comments() -> tuple[bool, str]:
    phrase = sh("grep -c 'one per person per year, 0% raises included' spec/schema.yml").out.strip()
    erd = sh("uv run python -m hr_datagen.erd --check")
    tests = sh("uv run pytest tests/spec -q | tail -n 1", timeout=LONG)
    ok = phrase == "3" and erd.code == 0 and bool(re.match(r"^27 passed( |,|$)", tests.out.strip()))
    return ok, "\n".join(
        [
            f"salary_adjustment comments with the yearly-review phrase: {phrase}",
            f"hr_datagen.erd --check: exit {erd.code}",
            f"pytest tests/spec: {tests.out.strip() or tests.text}",
        ]
    )


def issues_closed() -> tuple[bool, str]:
    states = {
        n: sh(f"gh issue view {n} --repo {REPO} --json state --jq .state").out.strip()
        for n in (40, 41)
    }
    ok = all(state == "CLOSED" for state in states.values())
    return ok, "; ".join(f"#{n}: {state or 'not found'}" for n, state in states.items())


# --- T3 ---------------------------------------------------------------------------------------

LOADED = re.compile(r"^raw_[a-z_]+: ([0-9]+) rows loaded, \1 in file$", re.MULTILINE)


def loaded() -> tuple[bool, str]:
    r = sh("make -s load < /dev/null", timeout=LONG)
    lines = len(LOADED.findall(r.out))
    return r.code == 0 and lines == 14, f"exit {r.code}; matching lines: {lines}\n{r.text}"


# --- T5 ---------------------------------------------------------------------------------------


def built_with_consistency() -> tuple[bool, str]:
    build_ok, build = dbt_make("dbt-build")()
    consistent_ok, consistent = dbt_check("test --select tag:consistency", 3)()
    return build_ok and consistent_ok, f"make -s dbt-build:\n{build}\n\nconsistency:\n{consistent}"


def ok_lines(target: str) -> Check:
    def check() -> tuple[bool, str]:
        r = sh(f"make -s {target} < /dev/null", timeout=LONG)
        oks = sum(line.startswith("ok ") for line in r.out.splitlines())
        return r.code == 0 and oks == 55, f"exit {r.code}; ok lines: {oks}\n{r.text}"

    return check


@functools.cache
def truth_run() -> Run:
    """One `make truth` run, shared by T5.5 (facts) and T5.6 (rates)."""
    return sh("make -s truth < /dev/null", timeout=LONG)


def facts() -> tuple[bool, str]:
    r = truth_run()
    passed = sum(line.startswith("pass fact ") for line in r.out.splitlines())
    return passed == 21, f"pass fact lines: {passed} of 21\n{r.text}"


def rates() -> tuple[bool, str]:
    r = truth_run()
    passed = sum(line.startswith("pass rate ") for line in r.out.splitlines())
    return passed == 10 and r.code == 0, f"exit {r.code}; pass rate lines: {passed} of 10\n{r.text}"


# --- T6 ---------------------------------------------------------------------------------------


def evidence_reproduced() -> tuple[bool, str]:
    r = sh("make -s qa-p2 < /dev/null", timeout=LONG)
    changed = sh("git status --porcelain -- docs/phases/P2-qa | grep -c '\\.md$'").out.strip()
    # A chart may differ by a byte on another machine: never leave the tree dirty for the close.
    sh("git checkout -- docs/phases/P2-qa")
    sh("git clean -fd -- docs/phases/P2-qa")
    ok = r.code == 0 and changed == "0"
    return ok, f"make -s qa-p2: exit {r.code}; changed Markdown files: {changed}\n{r.text}"


ISSUES = f"gh issue list --repo {REPO} --milestone P2 --state all --json number --jq 'length'"
T1_UNIT = "tests/data/test_p2_truth.py tests/data/test_p2_warehouse_check.py"
CORE_BUILD = "build --select path:models/staging path:models/core --exclude tag:consistency"

ROWS = [
    Row(
        "T1.1",
        "lint and unit tests pass",
        "make lint test",
        exits_zero_long("make lint test"),
    ),
    merged_row("T1.2", "test/p2-acceptance"),
    Row("T1.3", "at least 8 issues in milestone P2", ISSUES, count_at_least(ISSUES, 8)),
    Row(
        "T1.4",
        "no expected-failure marks left in tests/data; no disabled dbt test",
        "grep -rl xfail tests/data | wc -l; grep -rl 'enabled=false' pipeline/tests | wc -l",
        marks_removed,
    ),
    Row(
        "T1.5",
        "ADR-012 accepted, its result recorded",
        f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR012}; grep -c '_Filled at P2-T4' {ADR012}",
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
        "gh pr view PR(test/p2-acceptance) --json body --jq .body "
        "| grep -cE '^(T2\\.1|T3\\.1|T4\\.1|T5\\.1|T6\\.1) fail'; … | grep -c 'exit 1'",
        first_run_shown,
    ),
    pytest_row("T1.10", "the truth and warehouse checks' own unit tests pass", T1_UNIT, 10),
    Row(
        "T1.11",
        "G5 judges rates by their whole-history averages",
        "grep -c 'whole-history average' docs/gates.md; "
        "grep -c 'monthly rates inside' docs/gates.md",
        gates_wording,
    ),
    pytest_row(
        "T2.1",
        "G5: the generator's files follow the contract; its own facts and rates pass",
        "tests/data/test_p2_generator.py",
        7,
    ),
    Row(
        "T2.2",
        "G5: the same seed gives identical files",
        "make -s data; uv run python -m hr_datagen.generate --out $TMP; diff -r data/out $TMP",
        same_seed,
    ),
    Row(
        "T2.3",
        "the yearly pay review in the spec's comments (#40); ERD and spec tests still pass",
        "grep -c 'one per person per year, 0% raises included' spec/schema.yml; "
        "uv run python -m hr_datagen.erd --check; uv run pytest tests/spec -q | tail -n 1",
        schema_comments,
    ),
    Row(
        "T2.4",
        "issues #40 and #41 closed",
        "gh issue view 40 --json state --jq .state; gh issue view 41 --json state --jq .state",
        issues_closed,
    ),
    merged_row("T2.5", "feat/p2-t2-generator"),
    pytest_row(
        "T3.1",
        "the loader touches only raw_ tables and refuses another schema",
        "tests/data/test_p2_loader.py",
        2,
    ),
    Row(
        "T3.2",
        "every file loaded into its raw_ table, row for row",
        "make -s load < /dev/null",
        loaded,
    ),
    merged_row("T3.3", "feat/p2-t3-load"),
    pytest_row(
        "T4.1",
        "dbt settings, profile, sources, staging and core models match the spec",
        "tests/data/test_p2_dbt_core.py",
        5,
    ),
    Row(
        "T4.2",
        "G5: staging and core build, with every test on them",
        f'make -s dbt ARGS="{CORE_BUILD}" < /dev/null',
        dbt_check(CORE_BUILD),
    ),
    Row(
        "T4.3",
        "G5: the 14 invariant tests for R1 to R5 pass",
        'make -s dbt ARGS="test --select tag:invariant" < /dev/null',
        dbt_check("test --select tag:invariant", 14),
    ),
    merged_row("T4.4", "feat/p2-t4-dbt-core"),
    pytest_row("T5.1", "the mart models match the spec", "tests/data/test_p2_dbt_marts.py", 2),
    Row(
        "T5.2",
        "G5: dbt build passes with all tests; the 3 consistency tests pass",
        'make -s dbt-build < /dev/null; make -s dbt ARGS="test --select tag:consistency"',
        built_with_consistency,
    ),
    Row(
        "T5.3",
        "G5: the information schema matches the spec, comments included",
        "make -s check-warehouse < /dev/null  → 55 ok",
        ok_lines("check-warehouse"),
    ),
    Row(
        "T5.4",
        "G5: row counts in their expected ranges",
        "make -s row-counts < /dev/null  → 55 ok",
        ok_lines("row-counts"),
    ),
    Row(
        "T5.5",
        "G5: every planted fact recomputed from the marts within tolerance",
        "make -s truth < /dev/null | grep -c '^pass fact '  → 21",
        facts,
    ),
    Row(
        "T5.6",
        "G5: every rate's whole-history average inside its G1 range",
        "make -s truth < /dev/null | grep -c '^pass rate '  → 10, exit 0",
        rates,
    ),
    Row(
        "T5.7",
        "every local check passes",
        "make -s verify < /dev/null",
        exits_zero_long("make -s verify < /dev/null"),
    ),
    merged_row("T5.8", "feat/p2-t5-dbt-marts"),
    pytest_row(
        "T6.1",
        "the G5 evidence is complete",
        "tests/data/test_p2_qa_evidence.py",
        4,
    ),
    Row(
        "T6.2",
        "the evidence is reproduced from the warehouse",
        "make -s qa-p2 < /dev/null; git status --porcelain -- docs/phases/P2-qa | grep -c '\\.md$'",
        evidence_reproduced,
    ),
    merged_row("T6.3", "feat/p2-t6-qa"),
]
SCAN = Row(
    "T1.9",
    "no account identifier anywhere public, this report included",
    "make -s scan-identifiers < /dev/null",
    scan,
)
HAND = [
    ("T2.6", "hand check: Itay re-checks the salary_adjustment comment change (G2), at T2's PR"),
    ("T6.4", "hand check, see G5 hand check 1: profile charts per data area"),
    ("T6.5", "hand check, see G5 hand check 2: 20 random rows per core table"),
    ("T6.6", "hand check, see G5 hand check 3: three employee histories"),
]


def main() -> int:
    started = dt.datetime.now().astimezone()
    learn_known()
    rows = list(ROWS)
    for row in rows:
        row.passed, row.output = run_check(row)
        print(f"{row.id} {'pass' if row.passed else 'fail'}  {row.criterion}", flush=True)

    SCAN.passed, SCAN.output = False, "not run yet"
    write_report(REPORT, "P2", [*rows, SCAN], HAND, started, scan_done=False)
    SCAN.passed, SCAN.output = run_check(SCAN)
    print(f"{SCAN.id} {'pass' if SCAN.passed else 'fail'}  {SCAN.criterion}")
    rows.append(SCAN)
    write_report(REPORT, "P2", rows, HAND, started, scan_done=True)

    passed = sum(r.passed for r in rows)
    print(f"\n{passed} of {len(rows)} automated rows pass. Report: docs/phases/P2-gate.md")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
