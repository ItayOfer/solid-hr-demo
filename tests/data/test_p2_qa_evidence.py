"""P2-T6 acceptance: the G5 evidence in docs/phases/P2-qa/ is complete (docs/phases/P2.md).
It checks the evidence's shape; Itay judges its content at the gate. No Snowflake."""

import re
from pathlib import Path

import pytest
from hr_datagen.spec import layer
from p2_helpers import QA, SCHEMA, load, report

pytestmark = pytest.mark.xfail(strict=True)

SMALL_TABLES = {"core_sites": 4, "core_departments": 14, "core_leave_types": 3}
SMALL_TABLES["core_company_events"] = 7
HISTORIES = ("south_leaver.md", "ai_team_move.md", "north_planner.md")
PNG = b"\x89PNG\r\n\x1a\n"
LINK = re.compile(r"\]\(([^)\s]+)\)")
CELL_SPLIT = re.compile(r"(?<!\\)\|")


def cells(line: str) -> list[str]:
    parts = [p.strip() for p in CELL_SPLIT.split(line.strip())]
    return parts[1:-1] if len(parts) >= 2 else parts


def first_table(path: Path) -> tuple[list[str], int]:
    """The first Markdown table's header cells and its number of data rows."""
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith("|") and i + 1 < len(lines):
            separator = lines[i + 1].strip()
            if separator.startswith("|") and set(separator) <= set("|-: "):
                rows = 0
                for row in lines[i + 2 :]:
                    if not row.strip().startswith("|"):
                        break
                    rows += 1
                return cells(line), rows
    return [], 0


def test_qa_readme_links_every_file() -> None:
    readme = QA / "README.md"
    assert readme.exists(), "docs/phases/P2-qa/README.md is missing"
    linked = {
        (QA / target.split("#")[0]).resolve()
        for target in LINK.findall(readme.read_text(encoding="utf-8"))
        if not target.startswith(("http://", "https://", "#"))
    }
    files = {
        p.resolve()
        for p in QA.rglob("*")
        if p.is_file()
        and p != readme
        and not any(part.startswith(".") for part in p.relative_to(QA).parts)
    }
    missing = sorted(str(p.relative_to(QA.resolve())) for p in files - linked)
    assert files, "no evidence files"
    assert not missing, report([f"README.md doesn't link {m}" for m in missing])


def test_qa_samples_have_twenty_rows() -> None:
    core = layer(load(SCHEMA), "core")
    folder = QA / "samples"
    found = {p.stem for p in folder.glob("*.md")}
    errors = [f"samples/{n}.md is missing" for n in sorted(set(core) - found)]
    errors += [f"samples/{n}.md is not a core table" for n in sorted(found - set(core))]
    for name, table in core.items():
        path = folder / f"{name}.md"
        if not path.exists():
            continue
        header, rows = first_table(path)
        want = [c["name"] for c in table["columns"]]
        if header != want:
            errors.append(f"samples/{name}.md: header {header}, expected the spec's columns")
        expected_rows = SMALL_TABLES.get(name, 20)
        if rows != expected_rows:
            errors.append(f"samples/{name}.md: {rows} rows, expected {expected_rows}")
    assert not errors, report(errors)


def test_qa_three_histories() -> None:
    errors = []
    for name in HISTORIES:
        path = QA / "histories" / name
        if not path.exists():
            errors.append(f"histories/{name} is missing")
            continue
        text = path.read_text(encoding="utf-8")
        if "employee_id" not in text:
            errors.append(f"histories/{name} doesn't name an employee_id")
        if "```sql" not in text:
            errors.append(f"histories/{name} shows no SQL")
    assert not errors, report(errors)


def test_qa_charts_cover_each_area() -> None:
    charts = QA / "charts"
    errors = []
    for area in range(1, 6):
        if not list(charts.glob(f"r{area}_*.png")):
            errors.append(f"no chart charts/r{area}_….png for R{area}")
    if not (charts / "rates.png").exists():
        errors.append("charts/rates.png is missing")
    for path in sorted(charts.glob("*.png")):
        if not path.read_bytes().startswith(PNG):
            errors.append(f"charts/{path.name} is not a PNG")
    assert not errors, report(errors)
