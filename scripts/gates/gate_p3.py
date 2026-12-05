"""Gates G6 and G7: runs every automated acceptance row of docs/phases/P3.md and writes the report.

The report is docs/phases/P3-gate.md.

The 35 rows other than T1.9 run in task order. T5.2 and T9.2 rewrite committed inputs to show that
introspection reproduces them; the gate then restores all of `semantic/` as committed (untracked
files included, and named in the evidence), so the tree is never left dirty.
Then the report is written, T1.9 scans everything (that fresh report included) for account
identifiers, the report is rewritten with T1.9's result, and the gate exits 1 if any of the 36
rows failed. Hand checks (G6, G7) are listed, not run.

Usage: make gate-p3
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

REPORT = ROOT / "docs" / "phases" / "P3-gate.md"
ADR013 = "docs/decisions/ADR-013-semantic-layer.md"
LONG = 3600  # seconds: live checks run hundreds of queries


def pytest_passes(files: str, count: int, live: bool = False) -> Check:
    """Pass when pytest's last line starts with `<count> passed`."""
    marker = " -m snowflake" if live else ""
    stdin = " < /dev/null" if live else ""

    def check() -> tuple[bool, str]:
        r = sh(f"uv run pytest {files}{marker} -q{stdin} | tail -n 1", timeout=LONG)
        last = r.out.strip()
        return bool(re.match(rf"^{count} passed( |,|$)", last)), r.text or f"exit {r.code}"

    return check


def pytest_row(row_id: str, criterion: str, files: str, count: int, live: bool = False) -> Row:
    marker = " -m snowflake" if live else ""
    stdin = " < /dev/null" if live else ""
    return Row(
        row_id,
        criterion,
        f"uv run pytest {files}{marker} -q{stdin} | tail -n 1  → {count} passed",
        pytest_passes(files, count, live),
    )


def merged_row(row_id: str, branch: str) -> Row:
    return Row(
        row_id,
        f"PR from {branch} merged into dev, CI green",
        f"gh pr view PR({branch}) --json state,baseRefName; gh pr checks PR({branch})",
        pr_merged_and_green(branch),
    )


def last_line_n_of_n(target: str, word: str) -> Check:
    """`make -s <target>` exits 0 and its last line reads `<word>: N ok of N`."""
    pattern = re.compile(rf"^{word}: ([0-9]+) ok of \1$")

    def check() -> tuple[bool, str]:
        r = sh(f"make -s {target} < /dev/null", timeout=LONG)
        lines = [line for line in r.out.splitlines() if line.strip()]
        last = lines[-1] if lines else ""
        ok = r.code == 0 and bool(pattern.match(last))
        return ok, f"exit {r.code}; last line: {last or '(none)'}\n{r.text}"

    return check


# --- T1 ---------------------------------------------------------------------------------------


def marks_removed() -> tuple[bool, str]:
    left = sh(
        "grep -rl 'pytest.mark.xfail' tests/semantic tests/evals | wc -l | tr -d ' '"
    ).out.strip()
    return left == "0", f"files still marked xfail in tests/semantic and tests/evals: {left}"


def decision_record() -> tuple[bool, str]:
    accepted = sh(f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR013}").out.strip()
    return accepted == "1", f"ADR-013 accepted lines: {accepted}"


def first_run_shown() -> tuple[bool, str]:
    n = pr_number("test/p3-acceptance")
    if not n:
        return False, "no PR found from test/p3-acceptance"
    body = f"gh pr view {n} --repo {REPO} --json body --jq .body"
    rows = r"^(T2\.1|T3\.1|T4\.1|T5\.1|T6\.1|T7\.1|T8\.2|T9\.1) fail"
    fails = sh(f"{body} | grep -cE '{rows}'").out.strip()
    exits = sh(f"{body} | grep -c 'exit 1'").out.strip()
    ok = fails == "8" and exits.isdigit() and int(exits) >= 1
    return ok, f"PR #{n}: failing first-run rows shown: {fails}; lines with exit 1: {exits}"


def scan() -> tuple[bool, str]:
    r = sh("make -s scan-identifiers < /dev/null")
    line = "gate report docs/phases/P3-gate.md: 0"
    ok = r.code == 0 and line in r.out.splitlines()
    return ok, f"exit {r.code}\n{r.text}"


# --- T5 ---------------------------------------------------------------------------------------


def restore_semantic() -> str:
    """Put `semantic/` back as committed, untracked files included, and say what was there."""
    untracked = sh("git ls-files --others --exclude-standard -- semantic").out.strip()
    sh("git checkout -- semantic")
    sh("git clean -fd -- semantic")
    return f"untracked files removed from semantic/: {untracked or 'none'}"


def semantic_dirty() -> str:
    """Uncommitted or untracked files in semantic/: a row that rewrites it refuses to run then."""
    return sh("git status --porcelain -- semantic").out.strip()


def inputs_reproduced() -> tuple[bool, str]:
    if dirty := semantic_dirty():
        return False, f"semantic/ has uncommitted work; commit or stash it first:\n{dirty}"
    r = sh("make -s semantic-inputs < /dev/null", timeout=LONG)
    status = sh("git status --porcelain -- semantic/inputs").out.strip()
    changed = len(status.splitlines()) if status else 0
    tidy = restore_semantic()  # never leave the tree dirty for the close
    ok = r.code == 0 and changed == 0
    head = f"make -s semantic-inputs: exit {r.code}; changed files: {changed}"
    return ok, f"{head}\n{status}\n{tidy}\n{r.text}"


def layer_facts() -> tuple[bool, str]:
    r = sh("make -s layer-facts < /dev/null", timeout=LONG)
    passed = sum(line.startswith("pass fact ") for line in r.out.splitlines())
    return r.code == 0 and passed == 21, f"exit {r.code}; pass fact lines: {passed} of 21\n{r.text}"


# --- T7, T8, T9 -------------------------------------------------------------------------------


def fresh_clone() -> tuple[bool, str]:
    r = sh("make -s fresh-clone < /dev/null", timeout=LONG)
    answered = any(line.startswith("answer: ") for line in r.out.splitlines())
    return r.code == 0 and answered, f"exit {r.code}; answer line: {answered}\n{r.text}"


def certified() -> tuple[bool, str]:
    r = sh("uv run semantic-mcp validate --certified", timeout=LONG)
    count = sum(line.startswith("certified ") for line in r.out.splitlines())
    return r.code == 0 and count >= 23, f"exit {r.code}; certified lines: {count}\n{r.text}"


def tableau_reproduced() -> tuple[bool, str]:
    if dirty := semantic_dirty():
        return False, f"semantic/ has uncommitted work; commit or stash it first:\n{dirty}"
    ok, evidence = last_line_n_of_n("semantic-tableau", "fields")()
    status = sh("git status --porcelain -- semantic").out.strip()
    changed = len(status.splitlines()) if status else 0
    tidy = restore_semantic()
    return (
        ok and changed == 0,
        f"{evidence}\nchanged files in semantic/: {changed}\n{status}\n{tidy}",
    )


ISSUES = f"gh issue list --repo {REPO} --milestone P3 --state all --json number --jq 'length'"

ROWS = [
    Row(
        "T1.1",
        "lint and unit tests pass",
        "make lint test",
        exits_zero("make lint test"),
    ),
    merged_row("T1.2", "test/p3-acceptance"),
    Row("T1.3", "at least 9 issues in milestone P3", ISSUES, count_at_least(ISSUES, 9)),
    Row(
        "T1.4",
        "no expected-failure marks left in tests/semantic and tests/evals",
        "grep -rl 'pytest.mark.xfail' tests/semantic tests/evals | wc -l",
        marks_removed,
    ),
    Row(
        "T1.5",
        "ADR-013 accepted",
        f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR013}",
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
        "gh pr view PR(test/p3-acceptance) --json body --jq .body "
        "| grep -cE '^(T2\\.1|T3\\.1|T4\\.1|T5\\.1|T6\\.1|T7\\.1|T8\\.2|T9\\.1) fail'; "
        "… | grep -c 'exit 1'",
        first_run_shown,
    ),
    pytest_row(
        "T1.10",
        "the gate's own checks pass their unit tests",
        "tests/semantic/test_p3_gatetools.py",
        4,
    ),
    pytest_row(
        "T2.1",
        "G6: the layer format, its validator and its certification hash",
        "tests/semantic/test_p3_layer.py",
        6,
    ),
    pytest_row(
        "T2.2",
        "G6, G7: the compiler reproduces the worked examples and the oracle; snapshot tests",
        "tests/semantic/test_p3_compiler.py",
        7,
    ),
    merged_row("T2.3", "feat/p3-t2-layer-compiler"),
    pytest_row(
        "T3.1",
        "G7: guardrails refuse writes, multiple statements, other schemas, non-mart tables, "
        "protected columns and oversized results; the CLI",
        "tests/semantic/test_p3_guard.py tests/semantic/test_p3_cli.py",
        12,
    ),
    pytest_row(
        "T3.2",
        "G7: timeouts, row limits, the query tag and session settings on Snowflake",
        "tests/semantic/test_p3_warehouse_live.py",
        4,
        live=True,
    ),
    merged_row("T3.3", "feat/p3-t3-guardrails"),
    pytest_row(
        "T4.1",
        "the question set follows the format and the counts, reads only marts, hash committed",
        "tests/evals/test_p3_questions.py",
        5,
    ),
    Row(
        "T4.2",
        "every reference SQL returns its recorded answer",
        "make -s eval-questions < /dev/null  → questions: N ok of N",
        last_line_n_of_n("eval-questions", "questions"),
    ),
    merged_row("T4.3", "feat/p3-t4-questions"),
    pytest_row(
        "T5.1",
        "G6: the inputs are clean, the build reproducible, the layer valid and complete",
        "tests/semantic/test_p3_builder.py",
        8,
    ),
    Row(
        "T5.2",
        "introspection reproduces the committed inputs",
        "make -s semantic-inputs < /dev/null; git status --porcelain semantic/inputs | wc -l",
        inputs_reproduced,
    ),
    Row(
        "T5.3",
        "G6: every metric compiles to SQL and runs on Snowflake",
        "make -s semantic-live < /dev/null  → metrics: N ok of N",
        last_line_n_of_n("semantic-live", "metrics"),
    ),
    Row(
        "T5.4",
        "G6: the 21 planted facts, compiled from the layer, equal the truth values",
        "make -s layer-facts < /dev/null | grep -c '^pass fact '  → 21",
        layer_facts,
    ),
    merged_row("T5.5", "feat/p3-t5-builder"),
    pytest_row(
        "T6.1",
        "G6, G7: contract tests over stdio; only certified metrics served",
        "tests/semantic/test_p3_server.py",
        10,
    ),
    pytest_row(
        "T6.2",
        "G7: the server answers over stdio on Snowflake",
        "tests/semantic/test_p3_server_live.py",
        2,
        live=True,
    ),
    merged_row("T6.3", "feat/p3-t6-server"),
    pytest_row(
        "T7.1",
        "the README quickstart and the package README",
        "tests/semantic/test_p3_readme.py",
        3,
    ),
    Row(
        "T7.2",
        "G7: a fresh clone follows the README word for word and gets an answer",
        "make -s fresh-clone < /dev/null",
        fresh_clone,
    ),
    merged_row("T7.3", "feat/p3-t7-quickstart"),
    pytest_row(
        "T8.2",
        "G6: the certified layer equals the oracle; every glossary metric certified",
        "tests/semantic/test_p3_certified.py",
        2,
    ),
    Row(
        "T8.3",
        "G6: every glossary metric certified with a matching hash",
        "uv run semantic-mcp validate --certified | grep -c '^certified '  → at least 23",
        certified,
    ),
    merged_row("T8.4", "chore/p3-t8-certify"),
    pytest_row(
        "T9.1",
        "G6: the Tableau input is clean and every calculated field is mapped",
        "tests/semantic/test_p3_tableau.py",
        2,
    ),
    Row(
        "T9.2",
        "G6: every mapped calculated field reproduces its views' numbers",
        "make -s semantic-tableau < /dev/null  → fields: N ok of N; semantic/ unchanged",
        tableau_reproduced,
    ),
    merged_row("T9.3", "feat/p3-t9-tableau-input"),
]
SCAN = Row(
    "T1.9",
    "no account identifier anywhere public, this report included",
    "make -s scan-identifiers < /dev/null",
    scan,
)
HAND = [
    ("T7.4", "hand check, see G7 (item 2): Itay's own Claude, five questions, one salary declined"),
    ("T8.1", "hand check, see G6 (item 1): Itay reviews, corrects and certifies the layer"),
]


def main() -> int:
    started = dt.datetime.now().astimezone()
    learn_known()
    rows = list(ROWS)
    for row in rows:
        row.passed, row.output = run_check(row)
        print(f"{row.id} {'pass' if row.passed else 'fail'}  {row.criterion}", flush=True)

    SCAN.passed, SCAN.output = False, "not run yet"
    write_report(REPORT, "P3", [*rows, SCAN], HAND, started, scan_done=False)
    SCAN.passed, SCAN.output = run_check(SCAN)
    print(f"{SCAN.id} {'pass' if SCAN.passed else 'fail'}  {SCAN.criterion}")
    rows.append(SCAN)
    write_report(REPORT, "P3", rows, HAND, started, scan_done=True)

    passed = sum(r.passed for r in rows)
    print(f"\n{passed} of {len(rows)} automated rows pass. Report: docs/phases/P3-gate.md")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
