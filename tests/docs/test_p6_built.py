"""P6-T5 acceptance: the "How it was built" page and the two pictures (docs/phases/P6.md, T5.2).

Marked `xfail(strict=True)` until P6-T5's cleanup PR adds them. No network.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs" / "how-it-was-built.md"
ARCHITECTURE = ROOT / "docs" / "architecture.md"
SECTIONS = ("The lifecycle", "Agents", "Make commands", "Key decisions", "On GitHub")
MODELS = {"opus": "Opus 5.5", "sonnet": "Sonnet 5.5", "haiku": "Haiku 5.5"}
PICTURES = {
    "scripts/docs/architecture_image.py": "architecture.png",
    "scripts/docs/process_image.py": "process.png",
}
LINK = re.compile(r"\]\(([^)\s]+)\)")
T5 = pytest.mark.xfail(strict=True, reason="P6-T5's cleanup PR removes this mark")


def page() -> str:
    return PAGE.read_text()


def section(name: str) -> str:
    text = page()
    start = text.index(f"\n## {name}")
    end = text.find("\n## ", start + 1)
    return text[start : end if end != -1 else None]


def frontmatter(card: Path) -> dict[str, str]:
    head = card.read_text().split("---", 2)[1]
    return dict(
        (k.strip(), v.strip())
        for k, v in (line.split(":", 1) for line in head.splitlines() if ":" in line)
    )


def cells(row: str) -> list[str]:
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def tracked() -> set[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return set(out.stdout.split())


@T5
def test_page_has_its_sections():
    for name in SECTIONS:
        assert f"\n## {name}" in page(), name


@T5
def test_every_agent_is_listed_with_its_model_and_effort():
    header, *rows = [cells(line) for line in section("Agents").splitlines() if line.startswith("|")]
    name, model, effort = (header.index(c) for c in ("Agent", "Model", "Effort"))
    by_name = {row[name].strip("`"): row for row in rows}
    for card in sorted((ROOT / ".claude" / "agents").glob("*.md")):
        meta = frontmatter(card)
        row = by_name.get(meta["name"])
        assert row, meta["name"]
        assert row[model] == MODELS[meta["model"]], meta["name"]
        assert row[effort] == meta["effort"], meta["name"]


@T5
def test_every_make_target_is_listed():
    targets = re.findall(r"^([a-z0-9-]+):.*## ", (ROOT / "Makefile").read_text(), re.M)
    table = section("Make commands")
    missing = [t for t in targets if f"`{t}`" not in table and f"`make {t}`" not in table]
    assert missing == []


@T5
def test_key_decisions_name_existing_records():
    records = re.findall(r"ADR-\d{3}", section("Key decisions"))
    assert records, "no decision record named"
    for record in set(records):
        assert list((ROOT / "docs" / "decisions").glob(f"{record}-*.md")), record


@pytest.mark.parametrize(
    "path", [pytest.param(PAGE, marks=T5, id="page"), pytest.param(ARCHITECTURE, id="architecture")]
)
def test_relative_links_resolve(path):
    files = tracked()
    assert path.exists(), f"{path.name} doesn't exist yet"
    for target in LINK.findall(path.read_text()):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        rel = (path.parent / target.split("#", 1)[0]).resolve().relative_to(ROOT).as_posix()
        assert rel in files or any(f.startswith(rel.rstrip("/") + "/") for f in files), target


@T5
def test_readme_links_the_page():
    assert "](docs/how-it-was-built.md)" in (ROOT / "README.md").read_text()


@T5
@pytest.mark.parametrize("script", sorted(PICTURES))
def test_pictures_are_repeatable(script, tmp_path):
    out = {}
    for run in ("a", "b"):
        folder = tmp_path / run
        subprocess.run([sys.executable, str(ROOT / script), "--out", str(folder)], check=True)
        out[run] = (folder / PICTURES[script]).read_bytes()
    assert out["a"].startswith(b"\x89PNG")
    assert out["a"] == out["b"]
