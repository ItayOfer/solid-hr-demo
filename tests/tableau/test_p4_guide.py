"""P4-T2 acceptance: the click-by-click guide in `tableau/guide/` (docs/phases/P4.md, P4-T2).

It must cover everything in `tableau/workbook.yml`, carry every formula exactly, and end with the
numbers Itay checks his work against."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = pytest.mark.xfail(strict=True)

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "tableau" / "guide"
WORKBOOK = ROOT / "tableau" / "workbook.yml"
PARTS = [
    "1-data-source.md",
    "2-fields.md",
    "3-worksheets.md",
    "4-dashboards.md",
    "5-publish-and-check.md",
]
CODE_BLOCK = re.compile(r"```[a-z]*\n(.*?)```", re.DOTALL)
FORBIDDEN = [
    re.compile(r"snowflakecomputing", re.IGNORECASE),
    re.compile(r"[a-z0-9-]+\.online\.tableau\.com", re.IGNORECASE),
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    re.compile(r"^\s*TABLEAU_[A-Z_]+\s*=\s*\S", re.MULTILINE),
]


def text(name: str) -> str:
    path = GUIDE / name
    assert path.exists(), f"tableau/guide/{name} does not exist yet"
    return path.read_text()


def everything() -> str:
    return "\n".join(text(name) for name in ["README.md", *PARTS])


def workbook() -> dict[str, Any]:
    assert WORKBOOK.exists(), "tableau/workbook.yml does not exist yet"
    return yaml.safe_load(WORKBOOK.read_text())


def normalise(formula: str) -> str:
    return "\n".join(line.strip() for line in formula.strip().splitlines() if line.strip())


def test_guide_files_exist_and_link():
    readme = text("README.md")
    for name in PARTS:
        text(name)
        assert f"({name})" in readme, f"README.md does not link {name}"


def test_guide_covers_the_workbook():
    guide = everything()
    data = workbook()
    book = data["workbook"]
    names = [data["project"], data["data_source"]["name"], book["name"]]
    names += [p["name"] for p in book["parameters"]]
    names += [f["caption"] for f in book["calculated_fields"]]
    names += [w["name"] for w in book["worksheets"]]
    names += [d["name"] for d in book["dashboards"]]
    for board in book["dashboards"]:
        for action in board["actions"]:
            names += [action["source"], *action["targets"]]
    assert names
    missing = sorted({n for n in names if n not in guide})
    assert not missing, missing


def test_guide_formulas_are_the_spec():
    blocks = {normalise(b) for b in CODE_BLOCK.findall(text("2-fields.md"))}
    fields = workbook()["workbook"]["calculated_fields"]
    assert fields
    missing = [f["caption"] for f in fields if normalise(f["formula"]) not in blocks]
    assert not missing, missing


def test_guide_check_your_work():
    page = text("5-publish-and-check.md")
    assert "Check your work" in page
    section = page.split("Check your work", 1)[1]
    tiles = [w["name"] for w in workbook()["workbook"]["worksheets"] if w["name"].endswith("_tile")]
    assert len(tiles) == 9
    rows = [line for line in section.splitlines() if line.startswith("|")]
    for tile in tiles:
        row = [r for r in rows if f"`{tile}`" in r or f" {tile} " in r]
        assert len(row) == 1, tile
        cells = [c.strip() for c in row[0].strip("|").split("|")]
        assert len(cells) >= 3 and all(re.search(r"\d", c) for c in cells[-2:]), (tile, cells)
    for pattern in FORBIDDEN:
        hits = [name for name in ["README.md", *PARTS] if pattern.search(text(name))]
        assert not hits, (pattern.pattern, hits)
