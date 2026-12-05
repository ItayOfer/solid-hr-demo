"""G11: every traceability row points at a passing check (docs/phases/P6.md, T1.2).

For rows R1 to A3.3, and for D1 to D3 once P6's closing PR fills them:
- the Evidence cell links at least one gate or eval report, and every linked report exists;
- every row ID it cites (`T4.3`, `T9.2`, …) is `pass` or `hand` in the summary of a gate report
  the cell links.
D4 (G12) and I1 (after G11) are outside G11 on purpose. No Snowflake, Tableau or LLM.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TRACE = ROOT / "docs" / "traceability.md"
BUILT = (
    *("R1", "R2", "R3", "R4", "R5"),
    *("A1.1", "A1.2", "A2.1", "A2.2", "A2.3", "A3.1", "A3.2", "A3.3"),
)
DELIVERED = ("D1", "D2", "D3")
LINK = re.compile(r"\]\(([^)\s#]+\.md)(?:#[^)]*)?\)")
REPORT = re.compile(r"(phases/P\d-gate\.md|evals/reports/[\w.-]+\.md)$")
ROW_ID = re.compile(r"\bT\d+\.\d+\b")


def rows() -> dict[str, str]:
    """Requirement ID → its Evidence cell (the last column)."""
    found = {}
    for line in TRACE.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and re.fullmatch(r"[RAD]\d(\.\d)?|I1", cells[0]):
            found[cells[0]] = cells[-1]
    return found


def summary_results(report: Path) -> dict[str, str]:
    """Row ID → `pass`, `fail` or `hand`, from the report's Summary block."""
    text = report.read_text().split("## Summary", 1)[-1]
    return dict(re.findall(r"^(T\d+\.\d+) (pass|fail|hand)\b", text, re.M))


def problems(rid: str, cell: str) -> list[str]:
    targets = [t for t in LINK.findall(cell) if REPORT.search(t)]
    if not targets:
        return [f"{rid}: no link to a gate or eval report"]
    found, results = [], {}
    for target in targets:
        path = (TRACE.parent / target).resolve()
        if not path.exists():
            found.append(f"{rid}: {target} does not exist")
        elif "-gate.md" in target:
            for row, result in summary_results(path).items():
                if result in ("pass", "hand"):
                    results.setdefault(row, result)
    for row in sorted(set(ROW_ID.findall(cell))):
        if row not in results:
            found.append(f"{rid}: {row} is not pass or hand in a gate report it links")
    return found


@pytest.mark.xfail(
    not rows().get("A3.2") or not rows().get("A3.3"),
    strict=True,
    reason="P5's closing PR fills A3.2 and A3.3",
)
def test_built_rows_point_at_passing_checks():
    found = rows()
    assert all(rid in found for rid in BUILT), "a requirement row is missing"
    assert [p for rid in BUILT for p in problems(rid, found[rid])] == []


@pytest.mark.xfail(strict=True, reason="P6's closing PR fills D1 to D3 and removes this mark")
def test_delivered_rows_point_at_passing_checks():
    found = rows()
    assert [p for rid in DELIVERED for p in problems(rid, found.get(rid, ""))] == []
