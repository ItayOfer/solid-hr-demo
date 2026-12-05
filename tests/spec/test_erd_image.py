"""The ERD pictures for the summary (scripts/docs/erd_image.py): both are written, the same bytes
come out on a second run, every line is a real foreign key of the spec, and no line passes behind
a box other than its own two ends, so the picture shows no link the spec doesn't have."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
from spec_files import ROOT

SCRIPT = ROOT / "scripts" / "docs" / "erd_image.py"
NAMES = ("erd_core.png", "erd_marts.png")


def module():
    spec = importlib.util.spec_from_file_location("erd_image", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(out: Path) -> dict[str, bytes]:
    subprocess.run([sys.executable, str(SCRIPT), "--out", str(out)], check=True)
    return {n: (out / n).read_bytes() for n in NAMES}


def test_erd_images_are_written_and_repeatable(tmp_path: Path) -> None:
    first = run(tmp_path / "a")
    assert all(data.startswith(b"\x89PNG") for data in first.values())
    assert run(tmp_path / "b") == first


@pytest.mark.parametrize("picture", ["core_layout", "marts_layout"])
def test_no_line_passes_behind_another_box(picture: str) -> None:
    erd = module()
    boxes, lines, _ = getattr(erd, picture)(erd.load_tables(ROOT / "spec" / "schema.yml"))
    assert erd.crossings(boxes, lines, margin=0.08) == []


@pytest.mark.parametrize("picture", ["core_layout", "marts_layout"])
def test_every_line_is_a_foreign_key(picture: str) -> None:
    erd = module()
    tables = erd.load_tables(ROOT / "spec" / "schema.yml")
    _, lines, _ = getattr(erd, picture)(tables)
    for child, parent, _, _ in lines:
        refs = {c.get("references", ".").split(".")[0] for c in tables[child]["columns"]}
        assert parent in refs, f"{child} has no foreign key to {parent}"


def test_core_picture_draws_every_core_link() -> None:
    erd = module()
    tables = erd.load_tables(ROOT / "spec" / "schema.yml")
    boxes, lines, _ = erd.core_layout(tables)
    assert {(c, p) for c, p, _, _ in lines} == set(erd.links(tables, set(boxes)))
