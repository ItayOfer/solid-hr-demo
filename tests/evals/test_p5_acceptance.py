"""P5 acceptance (docs/phases/P5.md, row T1.1): the scored run's committed record. No Snowflake,
Tableau or LLM; the saved replies themselves are checked by `make gate-p5` (rows T2.2, T2.3).

Written after the run (P5.md, "Order of events"). Each test is marked to fail strictly until
PR #128 (T2) lands the report, ADR-016 and the runner; that PR removes the marks."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "evals" / "reports" / "2026-12-05.md"
SETS = ("parity", "beyond_dev", "beyond_holdout", "behaviour")
PENDING = pytest.mark.xfail(strict=True, reason="PR #128 (P5-T2) lands it")


def question_ids() -> dict[str, list[str]]:
    out = {}
    for name in SETS:
        data = yaml.safe_load((ROOT / "evals" / "questions" / f"{name}.yml").read_text())
        out[name] = [q["id"] for q in data["questions"]]
    return out


def question_rows() -> list[tuple[str, str, str]]:
    """(id, set, result) from the report's table of questions."""
    text = REPORT.read_text()
    return re.findall(r"^\| \[(\w+)\]\(#\w+\) \| (\w+) \| (pass|\*\*fail\*\*) \|", text, re.M)


@PENDING
def test_report_lists_every_question_once():
    rows = question_rows()
    ids = [qid for qid, _, _ in rows]
    expected = [qid for ids_ in question_ids().values() for qid in ids_]
    assert sorted(ids) == sorted(expected) and len(ids) == 63


@PENDING
def test_report_totals_add_up():
    text = REPORT.read_text()
    totals = {
        name: (int(ok), int(of))
        for name, ok, of in re.findall(r"^\| `(\w+)` \| (\d+) \| (\d+) \|", text, re.M)
    }
    rows = question_rows()
    ids = question_ids()
    for name in SETS:
        passed = sum(1 for _, s, result in rows if s == name and result == "pass")
        assert totals[name] == (passed, len(ids[name])), name
    all_ok, all_of = re.search(
        r"^\| \*\*All\*\* \| \*\*(\d+)\*\* \| \*\*(\d+)\*\*", text, re.M
    ).groups()
    assert (int(all_ok), int(all_of)) == (sum(t[0] for t in totals.values()), 63)


@PENDING
def test_report_names_the_model_and_both_judge_scores():
    text = REPORT.read_text()
    assert "claude-sonnet-5-5" in text
    assert "First instruction: 8 of 12" in text and "Corrected: 10 of 12" in text
    assert "frozen, at commit `1b6e72c`" in text


@PENDING
def test_adr016_accepted():
    adr = ROOT / "docs" / "decisions" / "ADR-016-p5-one-scored-run.md"
    assert "- **Status:** Accepted" in adr.read_text()


@PENDING
def test_make_eval_runs_the_runner():
    makefile = (ROOT / "Makefile").read_text()
    recipe = makefile.split("\neval:", 1)[1].split("\n\n", 1)[0]
    assert "scripts/evals/run_evals.py" in recipe and "pending" not in recipe


@PENDING
def test_n6_provided():
    needs = (ROOT / "docs" / "process" / "needs-from-you.md").read_text()
    row = next(line for line in needs.splitlines() if line.startswith("| N6 "))
    assert "provided (2026-12-05)" in row
