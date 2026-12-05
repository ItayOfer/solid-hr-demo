"""The ERD pictures for the summary (scripts/docs/erd_image.py): both are written, and the same
bytes come out on a second run."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from spec_files import ROOT

SCRIPT = ROOT / "scripts" / "docs" / "erd_image.py"
NAMES = ("erd_core.png", "erd_marts.png")


def run(out: Path) -> dict[str, bytes]:
    subprocess.run([sys.executable, str(SCRIPT), "--out", str(out)], check=True)
    return {n: (out / n).read_bytes() for n in NAMES}


def test_erd_images_are_written_and_repeatable(tmp_path: Path) -> None:
    first = run(tmp_path / "a")
    assert all(data.startswith(b"\x89PNG") for data in first.values())
    assert run(tmp_path / "b") == first
