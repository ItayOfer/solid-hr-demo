"""Gates G9 and G10 as amended by ADR-016: runs every automated row of docs/phases/P5.md and
writes the report, docs/phases/P5-gate.md.

The rows run in task order; then the report is written, T1.7 scans everything (that fresh report
included) for account identifiers, the report is rewritten with T1.7's result, and the gate exits
1 if any row failed. Hand checks are listed, not run.

`--check-run` checks the scored run's record (rows T2.2 and T2.3): the saved results in the
git-ignored evals/runs/<RUN>/ against the questions and the committed report, re-scoring every
saved number reply in code with the runner's own functions; and the holdout asked once. It only
reads Snowflake (the dimension tables' names, for label matching).

Usage: make gate-p5
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gatelib import (  # noqa: E402
    Row,
    exits_zero,
    learn_known,
    pr_merged_and_green,
    pr_number,
    run_check,
    sh,
    write_report,
)
from sfconn import ROOT  # noqa: E402

REPORT = ROOT / "docs" / "phases" / "P5-gate.md"
RUN = "2026-12-05"
RUNS = ROOT / "evals" / "runs"
EVAL_REPORT = ROOT / "evals" / "reports" / f"{RUN}.md"
ADR016 = "docs/decisions/ADR-016-p5-one-scored-run.md"
SETS = ("parity", "beyond_dev", "beyond_holdout", "behaviour")
LONG = 1800
CHECK_RUN = "uv run python scripts/gates/gate_p5.py --check-run"
UNTUNED = "semantic packages/semantic_mcp evals/questions scripts/gates/eval_questions.py"


def runner():
    """The runner module (scripts/evals/run_evals.py), loaded by path."""
    path = ROOT / "scripts" / "evals" / "run_evals.py"
    spec = importlib.util.spec_from_file_location("run_evals", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def report_totals(text: str) -> dict[str, tuple[int, int]]:
    """The report's totals table: set -> (passed, of)."""
    found = re.findall(r"^\| `(\w+)` \| (\d+) \| (\d+) \|", text, flags=re.MULTILINE)
    return {name: (int(ok), int(of)) for name, ok, of in found}


def report_verdicts(text: str) -> dict[str, bool]:
    """The report's table of questions: id -> passed."""
    found = re.findall(r"^\| \[(\w+)\]\(#\w+\) \| \w+ \| (pass|\*\*fail\*\*) \|", text, re.M)
    return {qid: result == "pass" for qid, result in found}


def holdout_line(folder: Path, results: dict) -> tuple[bool, str]:
    """Row T2.3, from the saved files only: 15 holdout results and transcripts, none elsewhere,
    all started after every dev question and within one ten-minute window."""
    holdout = sorted(folder.glob("beyond_holdout_*.result.json"))
    transcripts = sorted(folder.glob("beyond_holdout_*.jsonl"))
    elsewhere = [
        str(p.relative_to(RUNS)) for p in RUNS.glob("*/beyond_holdout_*") if p.parent.name != RUN
    ]
    starts = [dt.datetime.fromisoformat(r["started"]) for r in results.values() if "started" in r]
    hold = [
        dt.datetime.fromisoformat(r["started"])
        for r in results.values()
        if r.get("set") == "beyond_holdout" and "started" in r
    ]
    dev = [t for t in starts if t not in hold]
    in_order = bool(hold) and bool(dev) and min(hold) > max(dev)
    one_window = bool(hold) and max(hold) - min(hold) <= dt.timedelta(minutes=10)
    ok = len(holdout) == 15 and len(transcripts) == 15 and not elsewhere and in_order and one_window
    if ok:
        return True, "holdout: 15 asked once"
    return False, (
        f"holdout: {len(holdout)} results, {len(transcripts)} transcripts, elsewhere: "
        f"{elsewhere}, after the dev sets: {in_order}, in one window: {one_window}"
    )


def check_run() -> int:
    """Rows T2.2 and T2.3, printed as two lines; exit 1 if either fails."""
    rv = runner()
    folder = RUNS / RUN
    questions = {q["id"]: q for s in SETS for q in rv.load_set(s)}
    results = {}
    for path in sorted(folder.glob("*.result.json")):
        r = json.loads(path.read_text())
        results[r["id"]] = r
    hold_ok, hold_text = holdout_line(folder, results)

    problems = []
    if set(results) != set(questions):
        missing = sorted(set(questions) - set(results))
        extra = sorted(set(results) - set(questions))
        problems.append(f"results missing {missing[:5]}, unexpected {extra[:5]}")
    try:
        _, dims = rv.warehouse_facts([])
    except Exception as exc:  # the message may name the account: record only its type
        dims = {}
        problems.append(f"dimension names unreadable: {type(exc).__name__}")
    labels = rv.label_map(dims)
    rescored = with_figures = without = 0
    for qid, r in sorted(results.items()):
        q = questions.get(qid)
        if r.get("set") == "behaviour" or q is None:
            continue
        rows = r.get("extracted")
        if not rows:
            without += 1
            if r.get("passed"):
                problems.append(f"{qid}: saved as passed with no figures")
            continue
        with_figures += 1
        again = rv.score_rows(q, rv.normalise(rows, labels))[0]
        if again == r.get("passed"):
            rescored += 1
        else:
            problems.append(f"{qid}: saved {r.get('passed')}, re-scored {again}")

    text = EVAL_REPORT.read_text() if EVAL_REPORT.exists() else ""
    shown = report_verdicts(text)
    saved_verdicts = {qid: bool(r.get("passed")) for qid, r in results.items()}
    if shown != saved_verdicts:
        differ = sorted(
            k for k in set(shown) | set(saved_verdicts) if shown.get(k) != saved_verdicts.get(k)
        )
        problems.append(f"report verdicts differ from the saved results: {differ[:5]}")
    saved = {s: (0, 0) for s in SETS}
    for r in results.values():
        if r.get("set") in saved:
            ok, of = saved[r["set"]]
            saved[r["set"]] = (ok + bool(r.get("passed")), of + 1)
    if report_totals(text) != saved:
        problems.append(f"report totals {report_totals(text)} differ from the saved {saved}")
    first = sum(
        1
        for r in results.values()
        if r.get("set") == "behaviour" and (r.get("first_verdict") or {}).get("passed")
    )
    run_ok = not problems
    print(
        f"run: {len(results)} results, {rescored} of {with_figures} number answers with figures "
        f"rescored the same, {without} with none, behaviour {saved['behaviour'][0]} of 12 "
        f"(first judge {first}), "
        + ("report verdicts and totals match" if run_ok else "PROBLEMS: " + "; ".join(problems))
    )
    print(hold_text)
    return 0 if run_ok and hold_ok else 1


# --- rows --------------------------------------------------------------------------------------


def pytest_passes(files: str, count: int):
    def check() -> tuple[bool, str]:
        r = sh(f"uv run pytest {files} -q | tail -n 1", timeout=LONG)
        last = r.out.strip()
        return bool(re.match(rf"^{count} passed( |,|$)", last)), r.text or f"exit {r.code}"

    return check


def last_line_is(target: str, expected: str):
    def check() -> tuple[bool, str]:
        r = sh(f"make -s {target} < /dev/null", timeout=LONG)
        lines = [line for line in r.out.splitlines() if line.strip()]
        last = lines[-1].strip() if lines else ""
        return r.code == 0 and last == expected, f"exit {r.code}; last line: {last}\n{r.text}"

    return check


def run_line(prefix: str, expected: str):
    """A line of `--check-run`'s output starts with `prefix` and is exactly `expected`."""

    def check() -> tuple[bool, str]:
        r = sh(CHECK_RUN, timeout=LONG)
        line = next((x for x in r.out.splitlines() if x.startswith(prefix)), "")
        return line == expected, f"exit {r.code}\n{r.text}"

    return check


def first_run_shown() -> tuple[bool, str]:
    n = pr_number("test/p5-acceptance")
    if not n:
        return False, "no PR found from test/p5-acceptance"
    body = f"gh pr view {n} --json body --jq .body"
    fails = sh(f"{body} | grep -cE '^T2\\.[1-4] fail'").out.strip()
    exits = sh(f"{body} | grep -c 'exit 1'").out.strip()
    ok = fails == "4" and exits.isdigit() and int(exits) >= 1
    return ok, f"PR #{n}: failing first-run T2 rows shown: {fails}; lines with exit 1: {exits}"


def decisions() -> tuple[bool, str]:
    accepted = sh(f"grep -c '\\*\\*Status:\\*\\* Accepted' {ADR016}").out.strip()
    n6 = sh(
        "grep -cE '^\\| N6 .*\\| provided \\(2026-12-05\\)' docs/process/needs-from-you.md"
    ).out.strip()
    return accepted == "1" and n6 == "1", f"ADR-016 accepted lines: {accepted}; N6 provided: {n6}"


def scan() -> tuple[bool, str]:
    r = sh("make -s scan-identifiers < /dev/null")
    ok = r.code == 0 and "gate report docs/phases/P5-gate.md: 0" in r.out.splitlines()
    return ok, f"exit {r.code}\n{r.text}"


ROWS = [
    Row(
        "T1.1",
        "the acceptance tests pass",
        "uv run pytest tests/evals/test_p5_acceptance.py -q | tail -n 1  → 6 passed",
        pytest_passes("tests/evals/test_p5_acceptance.py", 6),
    ),
    Row(
        "T1.2",
        "the acceptance PR shows its first gate run failing",
        "gh pr view PR(test/p5-acceptance) --json body | grep -cE '^T2\\.[1-4] fail'; … 'exit 1'",
        first_run_shown,
    ),
    Row(
        "T1.3",
        "G9: the holdout is unchanged since its hash was committed",
        "shasum -a 256 -c evals/questions/holdout.sha256",
        exits_zero("shasum -a 256 -c evals/questions/holdout.sha256"),
    ),
    Row(
        "T1.4",
        "G9: every reference SQL still returns its recorded answer",
        "make -s eval-questions < /dev/null  → last line: questions: 51 ok of 51",
        last_line_is("eval-questions", "questions: 51 ok of 51"),
    ),
    Row(
        "T1.5",
        "nothing tuned: the layer, the server, the questions and the scorer as in v0.5.0",
        f"git diff --quiet v0.5.0 -- {UNTUNED}",
        exits_zero(
            f"git diff --quiet v0.5.0 -- {UNTUNED}",
            show=f"git diff --stat v0.5.0 -- {UNTUNED}",
        ),
    ),
    Row(
        "T1.6",
        "ADR-016 accepted; N6 recorded as provided",
        f"grep -c 'Status:** Accepted' {ADR016}; grep N6 provided (2026-12-05)",
        decisions,
    ),
    Row(
        "T1.8",
        "G9: the question set's format, counts, tables and independence rule (P3's tests)",
        "uv run pytest tests/evals/test_p3_questions.py -q | tail -n 1  → 5 passed",
        pytest_passes("tests/evals/test_p3_questions.py", 5),
    ),
    Row(
        "T2.1",
        "the runner's unit tests pass",
        "uv run pytest tests/evals/test_run_evals.py -q | tail -n 1  → 7 passed",
        pytest_passes("tests/evals/test_run_evals.py", 7),
    ),
    Row(
        "T2.2",
        "G10: the report's verdicts and totals equal the saved results; figures re-score the same",
        f"{CHECK_RUN}  → run: 63 results, 50 of 50 number answers with figures rescored the same, "
        "1 with none, behaviour 10 of 12 (first judge 8), report verdicts and totals match",
        run_line(
            "run:",
            "run: 63 results, 50 of 50 number answers with figures rescored the same, 1 with none, "
            "behaviour 10 of 12 (first judge 8), report verdicts and totals match",
        ),
    ),
    Row(
        "T2.3",
        "G10: the holdout asked exactly once",
        f"{CHECK_RUN}  → holdout: 15 asked once",
        run_line("holdout:", "holdout: 15 asked once"),
    ),
    Row(
        "T2.4",
        "PR from feat/p5-eval-run merged into dev, CI green",
        "gh pr view PR(feat/p5-eval-run) --json state,baseRefName; gh pr checks",
        pr_merged_and_green("feat/p5-eval-run"),
    ),
]

SCAN = Row(
    "T1.7",
    "no account identifier anywhere public, this report included",
    "make -s scan-identifiers < /dev/null",
    scan,
)

HAND = [
    ("T3.1", "hand check, see P5.md (item 1): Itay reads the report and its six failures"),
    (
        "T3.2",
        "hand check, see P5.md (item 2): the judge's correction; accept the result or send back",
    ),
    ("T3.3", "hand check, see P5.md (item 3): Itay confirms ADR-016 and its amendment"),
]


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--check-run"]:
        return check_run()
    started = dt.datetime.now().astimezone()
    learn_known()
    rows = list(ROWS)
    for row in rows:
        row.passed, row.output = run_check(row)
        print(f"{row.id} {'pass' if row.passed else 'fail'}  {row.criterion}", flush=True)

    SCAN.passed, SCAN.output = False, "not run yet"
    write_report(REPORT, "P5", [*rows, SCAN], HAND, started, scan_done=False)
    SCAN.passed, SCAN.output = run_check(SCAN)
    print(f"{SCAN.id} {'pass' if SCAN.passed else 'fail'}  {SCAN.criterion}")
    rows.append(SCAN)
    write_report(REPORT, "P5", rows, HAND, started, scan_done=True)

    passed = sum(r.passed for r in rows)
    print(f"\n{passed} of {len(rows)} automated rows pass. Report: docs/phases/P5-gate.md")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
