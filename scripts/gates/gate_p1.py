"""Gates G1 to G4: runs every automated acceptance row of docs/phases/P1.md and writes the report.

The report is docs/phases/P1-gate.md.

The 27 rows other than T1.9 run first, then the report is written, then T1.9 scans everything,
including that fresh report, for account identifiers. The report is rewritten with T1.9's result,
and the gate exits 1 if any of the 28 rows failed. The report is written either way. Hand checks
(G1 to G4, done at each task's PR: ADR-008) are listed, not run.

Usage: make gate-p1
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
    output_is,
    pr_merged_and_green,
    pr_number,
    run_check,
    sh,
    write_report,
)
from sfconn import ROOT  # noqa: E402

REPORT = ROOT / "docs" / "phases" / "P1-gate.md"
ADR002 = "docs/decisions/ADR-002-story-parcelo.md"
ADR008 = "docs/decisions/ADR-008-delivery-process.md"
ADR011 = "docs/decisions/ADR-011-spec-formats.md"


def pytest_cmd(file: str, keywords: str) -> str:
    return f'uv run pytest tests/spec/{file} -q -k "{keywords}" | tail -n 1'


def pytest_passes(file: str, keywords: str, count: int) -> Check:
    """Pass when pytest's last line starts with `<count> passed`."""

    def check() -> tuple[bool, str]:
        r = sh(pytest_cmd(file, keywords))
        last = r.out.strip()
        return bool(re.match(rf"^{count} passed( |,|$)", last)), r.text or f"exit {r.code}"

    return check


def decision_records() -> tuple[bool, str]:
    adr011 = sh(f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR011}").out.strip()
    adr008 = sh(
        'grep -c "amended 2026-12-03 with P1.s hand checks at each task.s PR; approved by Itay" '
        f"{ADR008}"
    ).out.strip()
    ok = adr011 == "1" and adr008 == "1"
    return ok, f"ADR-011 accepted lines: {adr011}; ADR-008 P1 amendment lines: {adr008}"


def first_run_shown() -> tuple[bool, str]:
    n = pr_number("test/p1-acceptance")
    if not n:
        return False, "no PR found from test/p1-acceptance"
    body = f"gh pr view {n} --repo {REPO} --json body --jq .body"
    fails = sh(f"{body} | grep -cE '^(T2\\.1|T3\\.1|T4\\.1|T5\\.1) fail'").out.strip()
    exits = sh(f"{body} | grep -c 'exit 1'").out.strip()
    ok = fails == "4" and exits.isdigit() and int(exits) >= 1
    return ok, f"PR #{n}: failing first-run rows shown: {fails}; lines with 'exit 1': {exits}"


def erd_rendered() -> tuple[bool, str]:
    tests = sh(pytest_cmd("test_schema_spec.py", "erd"))
    check = sh("uv run python -m hr_datagen.erd --check")
    make = sh("make -s erd")
    changed = sh("git status --porcelain -- docs/erd.md | wc -l | tr -d ' '").out.strip()
    diagrams = sh("grep -c '^erDiagram' docs/erd.md").out.strip()
    ok = (
        bool(re.match(r"^2 passed( |,|$)", tests.out.strip()))
        and check.code == 0
        and make.code == 0
        and changed == "0"
        and diagrams == "2"
    )
    return ok, "\n".join(
        [
            f"pytest -k erd: {tests.out.strip() or tests.text}",
            f"hr_datagen.erd --check: exit {check.code}",
            f"make -s erd: exit {make.code}; docs/erd.md changed afterwards: {changed}",
            f"erDiagram blocks: {diagrams}",
        ]
    )


def scan() -> tuple[bool, str]:
    r = sh("make -s scan-identifiers < /dev/null")
    line = "gate report docs/phases/P1-gate.md: 0"
    ok = r.code == 0 and line in r.out.splitlines()
    return ok, f"exit {r.code}\n{r.text}"


def grep_is_one(pattern: str, path: str) -> Check:
    return output_is(f"grep -cE '{pattern}' {path}", "1")


NAME_CHECK = r"^- \*\*Name check:\*\*"
G1_STATUS = r"^- \*\*Status:\*\* Accepted \(numbers approved at G1"
SCENARIO, SCHEMA_TESTS = "test_scenario.py", "test_schema_spec.py"
GLOSSARY, SKETCHES = "test_glossary.py", "test_sketches.py"


def pytest_row(row_id: str, criterion: str, file: str, keywords: str, count: int) -> Row:
    command = f"{pytest_cmd(file, keywords)}  → {count} passed"
    return Row(row_id, criterion, command, pytest_passes(file, keywords, count))


def merged_row(row_id: str, branch: str) -> Row:
    return Row(
        row_id,
        f"PR from {branch} merged into dev, CI green",
        f"gh pr view PR({branch}) --json state,baseRefName; gh pr checks PR({branch})",
        pr_merged_and_green(branch),
    )


ISSUES = f"gh issue list --repo {REPO} --milestone P1 --state all --json number --jq 'length'"
XFAIL = "grep -r xfail tests/spec | wc -l | tr -d ' '"

ROWS = [
    Row("T1.1", "lint and unit tests pass", "make lint test", exits_zero("make lint test")),
    merged_row("T1.2", "test/p1-acceptance"),
    Row("T1.3", "at least 5 issues in milestone P1", ISSUES, count_at_least(ISSUES, 5)),
    Row("T1.4", "no expected-failure marks left in tests/spec", XFAIL, output_is(XFAIL, "0")),
    Row(
        "T1.5",
        "ADR-011 accepted; ADR-008's P1 amendment approved",
        f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR011}; "
        f'grep -c "amended 2026-12-03 with P1.s hand checks at each task.s PR; '
        f'approved by Itay" {ADR008}',
        decision_records,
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
        "gh pr view PR(test/p1-acceptance) --json body --jq .body "
        "| grep -cE '^(T2\\.1|T3\\.1|T4\\.1|T5\\.1) fail'; … | grep -c 'exit 1'",
        first_run_shown,
    ),
    pytest_row("T2.1", "G1: the scenario validates", SCENARIO, "validates or story_events", 2),
    pytest_row(
        "T2.2",
        "G1: every planted fact has a target and a tolerance, on mart columns; every beat has one",
        SCENARIO,
        "facts_have or facts_cover or fact_filters",
        3,
    ),
    pytest_row(
        "T2.3",
        "G1: every rate has a benchmark range with its source, and its target lies inside",
        SCENARIO,
        "rates_have or rate_targets",
        2,
    ),
    Row(
        "T2.4",
        "ADR-002 records the name check",
        f"grep -cE '{NAME_CHECK}' {ADR002}",
        grep_is_one(NAME_CHECK, ADR002),
    ),
    Row(
        "T2.5",
        "ADR-002 accepted with the numbers approved at G1",
        f"grep -cE '{G1_STATUS}' {ADR002}",
        grep_is_one(G1_STATUS, ADR002),
    ),
    merged_row("T2.6", "feat/p1-t2-story"),
    pytest_row(
        "T3.1",
        "G2: spec lint: grain, keys, comments, types, names, foreign keys, history, pii, sources",
        SCHEMA_TESTS,
        "grain_key or type_and_comment or foreign_keys or history or contact or sources",
        6,
    ),
    Row(
        "T3.2",
        "G2: the ERD renders from the spec",
        f"{pytest_cmd(SCHEMA_TESTS, 'erd')}; uv run python -m hr_datagen.erd --check; "
        "make -s erd; git status --porcelain -- docs/erd.md | wc -l; "
        "grep -c '^erDiagram' docs/erd.md",
        erd_rendered,
    ),
    pytest_row("T3.3", "G2: R1 to R5 map to named columns", SCHEMA_TESTS, "requirements", 1),
    pytest_row(
        "T3.4", "G2: every core table feeds a planned mart", SCHEMA_TESTS, "feeds_a_mart", 1
    ),
    merged_row("T3.5", "feat/p1-t3-spec"),
    pytest_row(
        "T4.1",
        "G3: every metric has formula, grain, filters, unit and worked example",
        GLOSSARY,
        "complete",
        1,
    ),
    pytest_row(
        "T4.2",
        "G3: each worked example computes on the hand-made fixture",
        GLOSSARY,
        "worked_examples or fixtures_match",
        2,
    ),
    pytest_row(
        "T4.3",
        "G3: planted facts use glossary metrics; two metrics per data area",
        GLOSSARY,
        "planted_facts or per_area",
        2,
    ),
    merged_row("T4.4", "feat/p1-t4-glossary"),
    pytest_row(
        "T5.1",
        "G4: every KPI tile and chart maps to a G3 metric",
        SKETCHES,
        "maps_to_a_metric",
        1,
    ),
    pytest_row(
        "T5.2",
        "G4: two dashboards laid out per the checklist, one colour per site",
        SKETCHES,
        "exactly_two or checklist or colour",
        3,
    ),
    pytest_row("T5.3", "G4: a wireframe per dashboard", SKETCHES, "wireframes", 1),
    merged_row("T5.4", "feat/p1-t5-sketches"),
]
SCAN = Row(
    "T1.9",
    "no account identifier anywhere public, this report included",
    "make -s scan-identifiers < /dev/null",
    scan,
)
HAND = [
    ("T2.7", "hand check, see G1: Itay approves the story, at T2's PR"),
    ("T3.6", "hand check, see G2: Itay explains each table's grain and history, at T3's PR"),
    ("T4.5", "hand check, see G3: each definition is what an HR head means, at T4's PR"),
    ("T5.5", "hand check, see G4: the sketches against the dashboard checklist, at T5's PR"),
]


def main() -> int:
    started = dt.datetime.now().astimezone()
    learn_known()
    rows = list(ROWS)
    for row in rows:
        row.passed, row.output = run_check(row)
        print(f"{row.id} {'pass' if row.passed else 'fail'}  {row.criterion}", flush=True)

    SCAN.passed, SCAN.output = False, "not run yet"
    write_report(REPORT, "P1", [*rows, SCAN], HAND, started, scan_done=False)
    SCAN.passed, SCAN.output = run_check(SCAN)
    print(f"{SCAN.id} {'pass' if SCAN.passed else 'fail'}  {SCAN.criterion}")
    rows.append(SCAN)
    write_report(REPORT, "P1", rows, HAND, started, scan_done=True)

    passed = sum(r.passed for r in rows)
    print(f"\n{passed} of {len(rows)} automated rows pass. Report: docs/phases/P1-gate.md")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
