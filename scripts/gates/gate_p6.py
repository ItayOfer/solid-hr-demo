"""Gate G11: runs every automated acceptance row of docs/phases/P6.md and writes the report.

The report is docs/phases/P6-gate.md. The rows run in task order; T2.1 rewrites the ERD pictures
under `deliverables/` and fails if that leaves the folder different from what is committed. Then the
report is written, T1.6 scans everything (that fresh report included) for account identifiers,
with ADR-017's two dashboard links the only allowed matches, the report is rewritten with T1.6's
result, and the gate exits 1 if any row failed. Hand checks (G11) are listed, not run.

Usage: make gate-p6
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gatelib import (  # noqa: E402
    REPO,
    Check,
    Row,
    exits_zero,
    learn_known,
    output_is,
    pr_merged_and_green,
    run_check,
    sh,
    write_report,
)
from sfconn import ROOT  # noqa: E402

REPORT = ROOT / "docs" / "phases" / "P6-gate.md"
LONG = 3600
DELIVERED_TEST = "tests/docs/test_p6_traceability.py::test_delivered_rows_point_at_passing_checks"


def pytest_ok(files: str, extra: str = "") -> Check:
    """Pass when pytest exits 0 and its last line reports passes and no failure or xfail."""

    def check() -> tuple[bool, str]:
        r = sh(f"uv run pytest {files} -q {extra} | tail -n 1; exit ${{PIPESTATUS[0]}}", LONG)
        last = r.out.strip().splitlines()[-1] if r.out.strip() else ""
        bad = any(w in last for w in ("failed", "error", "xfailed", "xpassed", "skipped"))
        return r.code == 0 and "passed" in last and not bad, r.text or f"exit {r.code}"

    return check


def pytest_row(row_id: str, criterion: str, files: str, extra: str = "") -> Row:
    return Row(
        row_id,
        criterion,
        f"uv run pytest {files} -q {extra}".strip()
        + "  → all pass, none failed, xfailed or skipped",
        pytest_ok(files, extra),
    )


def merged_row(row_id: str, branch: str) -> Row:
    return Row(
        row_id,
        f"PR from {branch} merged into dev, CI green",
        f"gh pr view PR({branch}) --json state,baseRefName; gh pr checks PR({branch})",
        pr_merged_and_green(branch),
    )


def last_line(cmd: str, expected: str) -> Check:
    """One run: exit 0 and the last non-empty stdout line is exactly `expected`."""

    def check() -> tuple[bool, str]:
        r = sh(cmd, LONG)
        lines = [line for line in r.out.splitlines() if line.strip()]
        last = lines[-1].strip() if lines else ""
        tail = "\n".join([*lines[-8:], *r.err.strip().splitlines()[-3:]])
        return r.code == 0 and last == expected, f"exit {r.code}; last line: {last}\n{tail}"

    return check


def has_line(cmd: str, expected: str) -> Check:
    """One run: exit 0 and some stdout line is exactly `expected`."""

    def check() -> tuple[bool, str]:
        r = sh(cmd, LONG)
        lines = [line.strip() for line in r.out.splitlines() if line.strip()]
        tail = "\n".join([*lines[-4:], *r.err.strip().splitlines()[-3:]])
        return r.code == 0 and expected in lines, f"exit {r.code}\n{tail}"

    return check


def long_exits_zero(cmd: str) -> Check:
    def check() -> tuple[bool, str]:
        r = sh(cmd, LONG)
        lines = [line for line in r.out.splitlines() if line.strip()]
        err = r.err.strip().splitlines()[-3:]  # make's own error line goes to stderr
        return r.code == 0, f"exit {r.code}\n" + "\n".join([*lines[-6:], *err])

    return check


def unchanged_after(target: str, folder: str) -> Check:
    """`make -s <target>` exits 0 and leaves `folder` exactly as committed."""

    def check() -> tuple[bool, str]:
        r = sh(f"make -s {target} < /dev/null", LONG)
        status = sh(f"git status --porcelain -- {folder}").out.strip()
        return r.code == 0 and not status, f"exit {r.code}; git status: {status or 'clean'}"

    return check


# --- T1 ---------------------------------------------------------------------------------------

OPEN_NOT_LATER = (
    f"gh issue list --repo {REPO} --state open --limit 1000 --json number,labels "
    "--jq '[.[] | select([.labels[].name] | index(\"later\") | not)] | length'"
)


def scan() -> tuple[bool, str]:
    r = sh("make -s scan-identifiers < /dev/null")
    lines = r.out.splitlines()
    ok = r.code == 0 and "gate report docs/phases/P6-gate.md: 0" in lines
    ok = ok and "release notes: 0" in lines
    return ok, f"exit {r.code}\n{r.text}"


# --- T4 ---------------------------------------------------------------------------------------


def hidden_targets() -> tuple[bool, str]:
    """After T4, the targets that read the worksheet views stop without signing in."""
    if not (ROOT / "scripts" / "tab" / "hidden.py").exists():  # before T4: never sign in
        return False, "scripts/tab/hidden.py doesn't exist yet (P6-T4); nothing was run"
    ok, notes = True, []
    for target in ("tableau-parity", "semantic-tableau"):
        r = sh(f"make -s {target} < /dev/null")
        lines = [line for line in r.out.splitlines() if line.strip()]
        last = lines[-1] if lines else ""
        ok = ok and r.code != 0 and "hidden since P6-T4" in last
        notes.append(f"{target}: exit {r.code}; last line: {last}")
    return ok, "\n".join(notes)


LAST_RUNS = (
    f"gh pr view $(gh pr list --repo {REPO} --state all --head feat/p6-t4-hide-views "
    "--json number --jq '.[0].number') --repo " + REPO + " --json body --jq .body"
    " | tr -d '\\r' | grep -E '^views: 51 ok of 51$|^fields: 16 ok of 16$' | sort -u | wc -l"
    " | tr -d ' '"
)


T5_CLEANUP = "tests/docs/test_p6_cleanup.py"
T5_BUILT = "tests/docs/test_p6_built.py"
PICTURE_FILES = "docs/architecture.png docs/process.png"
PICTURES = (
    "make -s architecture-image; make -s process-image;"
    f" git ls-files --error-unmatch {PICTURE_FILES}; git status --porcelain -- {PICTURE_FILES}"
)
NOTES = (
    "for t in v0.1.0 v0.2.0 v0.3.0 v0.4.0 v0.5.0 v0.6.0; do"
    f" b=$(gh release view $t --repo {REPO} --json body --jq .body) || b=MISSING;"
    ' [ -n "$b" ] || b=EMPTY; printf \'%s\\n\' "$b"; done'
    " | grep -c -i -E '^(MISSING|EMPTY)$|\\bitay\\b|\\btrial\\b|go/no-go"
    "|\\b(mon|tue|wed|thu|fri|sat|sun)(day|sday|nesday|rsday|urday)?\\b|\\b[0-9]{1,2}:[0-9]{2}\\b'"
)
LABEL = (
    f"gh label list --repo {REPO} --limit 200 --json name"
    " --jq '[.[] | select(.name == \"needs-itay\")] | length'"
)


def pictures_unchanged() -> tuple[bool, str]:
    """Both targets exit 0, both pictures are tracked, and neither changed when redrawn."""
    ok, notes = True, []
    for target in ("architecture-image", "process-image"):
        r = sh(f"make -s {target} < /dev/null", LONG)
        ok = ok and r.code == 0
        err = r.err.strip().splitlines()[-3:]  # make's own error line goes to stderr
        notes.append("\n".join([f"make {target}: exit {r.code}", *err]))
    known = sh(f"git ls-files --error-unmatch {PICTURE_FILES}")
    status = sh(f"git status --porcelain -- {PICTURE_FILES}").out.strip()
    ok = ok and known.code == 0 and not status
    notes.append(f"tracked: exit {known.code}; git status: {status or 'clean'}")
    return ok, "\n".join(notes)


def all_merged(*branches: str) -> Check:
    def check() -> tuple[bool, str]:
        results = [pr_merged_and_green(b)() for b in branches]
        return all(ok for ok, _ in results), "\n".join(text for _, text in results)

    return check


ROWS: list[Row] = [
    pytest_row(
        "T1.1",
        "the P6 acceptance tests (the delivered-rows test is proven by the closing PR)",
        "tests/docs tests/tableau/test_p6_hide_views.py",
        "--deselect " + DELIVERED_TEST,
    ),
    pytest_row(
        "T1.2",
        "G11: every traceability row R1 to A3.3 points at a passing check",
        "tests/docs/test_p6_traceability.py",
        "-k built",
    ),
    Row(
        "T1.3",
        "G11: every open issue is labelled later",
        OPEN_NOT_LATER + "  → 0",
        output_is(OPEN_NOT_LATER, "0"),
    ),
    Row(
        "T1.4",
        "G11: nothing private or secret is tracked",
        "make -s check-tracked  → OK",
        output_is("make -s check-tracked", "OK: nothing private or secret is tracked."),
    ),
    Row(
        "T1.5",
        "G11: gitleaks finds no secret in the history",
        "gitleaks git --redact --no-banner .  → exit 0",
        exits_zero("gitleaks git --redact --no-banner ."),
    ),
    Row(
        "T1.7",
        "ADR-017 accepted",
        "grep -c '**Status:** Accepted' docs/decisions/ADR-017-*.md  → 1",
        output_is("grep -c '\\*\\*Status:\\*\\* Accepted' docs/decisions/ADR-017-*.md", "1"),
    ),
    merged_row("T1.8", "test/p6-acceptance"),
    Row(
        "T2.1",
        "D1: the ERD pictures are drawn from the spec, byte-identical",
        "make -s erd-image; git status --porcelain deliverables/  → empty",
        unchanged_after("erd-image", "deliverables/"),
    ),
    pytest_row(
        "T2.2",
        "the ERD script and the README quickstart",
        "tests/spec/test_erd_image.py tests/semantic/test_p3_readme.py",
    ),
    pytest_row(
        "T2.3",
        "D1-D3: sections, links, sample questions that passed, no schedule or personal words",
        "tests/docs/test_p6_deliverables.py",
        "-k test_t2",
    ),
    Row(
        "T2.4",
        "G11: a fresh clone of dev follows the README and gets an answer",
        "make fresh-clone BRANCH=dev < /dev/null  → answer: 830",
        has_line("make -s fresh-clone BRANCH=dev < /dev/null", "answer: 830"),
    ),
    merged_row("T2.5", "docs/p6-summary"),
    pytest_row(
        "T3.1",
        "D2: two dashboard links that match Tableau's views; the PDF is current and clean",
        "tests/docs/test_p6_deliverables.py",
        "-k test_t3",
    ),
    pytest_row(
        "T3.2",
        "ADR-017: the scan allows the site twice in the summary and in those links in the PDF",
        "tests/docs/test_p6_scan.py",
    ),
    merged_row("T3.3", "feat/p6-t3-links-pdf"),
    pytest_row(
        "T4.1",
        "the Tableau build and checks, worksheets unpublished",
        "tests/tableau tests/test_tab_tools.py tests/test_tab_build.py",
    ),
    Row(
        "T4.2",
        "A2.3: the published views are exactly the two dashboards; 14 checks",
        "make -s tableau-check < /dev/null  → last line: checks: 14 ok of 14",
        last_line("make -s tableau-check < /dev/null", "checks: 14 ok of 14"),
    ),
    Row(
        "T4.3",
        "the last parity and semantic-tableau runs are in T4's PR",
        LAST_RUNS + "  → 2",
        output_is(LAST_RUNS, "2"),
    ),
    Row(
        "T4.4",
        "make verify passes with the views hidden",
        "make -s verify < /dev/null  → exit 0",
        long_exits_zero("make -s verify < /dev/null"),
    ),
    Row(
        "T4.5",
        "tableau-parity and semantic-tableau say the views are hidden since P6-T4",
        "make -s tableau-parity|semantic-tableau < /dev/null  → exit 1, 'hidden since P6-T4'",
        hidden_targets,
    ),
    merged_row("T4.6", "feat/p6-t4-hide-views"),
    pytest_row("T5.1", "ADR-018: the cleanup's checks, quotes by hash only", T5_CLEANUP),
    pytest_row("T5.2", "the How-it-was-built page and the two pictures", T5_BUILT),
    Row(
        "T5.3",
        "the architecture and process pictures are drawn by script, byte-identical",
        PICTURES + "  → each exit 0, status empty",
        pictures_unchanged,
    ),
    Row(
        "T5.4",
        "the release notes hold no name, trial or schedule",
        NOTES + "  → 0",
        output_is(NOTES, "0"),
    ),
    Row("T5.5", "the needs-itay label is gone", LABEL + "  → 0", output_is(LABEL, "0")),
    Row(
        "T5.6",
        "ADR-018 accepted",
        "grep -c '**Status:** Accepted' docs/decisions/ADR-018-*.md  → 1",
        output_is("grep -c '\\*\\*Status:\\*\\* Accepted' docs/decisions/ADR-018-*.md", "1"),
    ),
    Row(
        "T5.7",
        "PRs from docs/p6-t5-amendment, test/p6-t5-acceptance and docs/p6-cleanup merged, CI green",
        "gh pr view PR(<branch>) --json state,baseRefName; gh pr checks PR(<branch>), for each",
        all_merged("docs/p6-t5-amendment", "test/p6-t5-acceptance", "docs/p6-cleanup"),
    ),
]

SCAN = Row(
    "T1.6",
    "G11: no account identifier anywhere public but ADR-017's two links, this report included",
    "make -s scan-identifiers < /dev/null",
    scan,
)

HAND = [
    ("T6.1", "hand check, see G11 (item 1): a demo dry run after T4's republish"),
    ("T6.2", "hand check, see G11 (item 2): a backup recording of that run"),
    ("T6.3", "hand check, see G11 (item 3): the summary on GitHub and as PDF, both links"),
    ("T6.4", "hand check, see G11 (item 4): Itay's own end-to-end review, before G12"),
]


def main() -> int:
    started = dt.datetime.now().astimezone()
    learn_known()
    rows = list(ROWS)
    for row in rows:
        row.passed, row.output = run_check(row)
        print(f"{row.id} {'pass' if row.passed else 'fail'}  {row.criterion}", flush=True)

    SCAN.passed, SCAN.output = False, "not run yet"
    write_report(REPORT, "P6", [*rows, SCAN], HAND, started, scan_done=False)
    SCAN.passed, SCAN.output = run_check(SCAN)
    print(f"{SCAN.id} {'pass' if SCAN.passed else 'fail'}  {SCAN.criterion}")
    rows.append(SCAN)
    write_report(REPORT, "P6", rows, HAND, started, scan_done=True)

    passed = sum(r.passed for r in rows)
    print(f"\n{passed} of {len(rows)} automated rows pass. Report: docs/phases/P6-gate.md")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
