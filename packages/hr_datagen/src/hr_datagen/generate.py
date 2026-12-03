"""Simulate Parcelo from the scenario's seed and write the files its source systems would export.

Usage: uv run python -m hr_datagen.generate [--out PATH]   (default: data/out)

Reads only spec/scenario.yml and spec/schema.yml. Replaces the folder's files with the 14 source
files and truth.json (docs/phases/P2.md, "Source files"), then exits 1 if any planted fact or
rate in truth.json misses its tolerance or range. The same seed gives byte-identical files.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hr_datagen.daily import Daily
from hr_datagen.erd import find_root
from hr_datagen.identity import assign_ids
from hr_datagen.marts import misses, self_check
from hr_datagen.people import Careers
from hr_datagen.sources import Sources, write_all
from hr_datagen.spec import load

DEFAULT_OUT = Path("data/out")


def prepare(folder: Path) -> str | None:
    """Empty the output folder of earlier output. Refuses a folder that holds anything else."""
    folder.mkdir(parents=True, exist_ok=True)
    stray = [
        p.name
        for p in folder.iterdir()
        if not p.name.startswith(".") and not (p.is_file() and p.suffix in (".csv", ".json"))
    ]
    if stray:
        return f"{folder} holds other things ({', '.join(sorted(stray)[:3])}); not replacing it"
    for path in folder.iterdir():
        if path.is_file() and path.suffix in (".csv", ".json"):
            path.unlink()
    return None


@dataclass
class Run:
    """One generation: what was simulated, the rows written per file and the self-check."""

    scenario: dict[str, Any]
    careers: Careers
    daily: Daily
    counts: dict[str, int]
    result: dict[str, Any]


def generate(root: Path, out: Path) -> Run:
    """Simulate from the seed and write the 14 files and truth.json into `out`."""
    scenario = load(root / "spec" / "scenario.yml")
    schema = load(root / "spec" / "schema.yml")
    seed = scenario["seed"]
    careers = Careers(scenario, seed)
    careers.run()
    assign_ids(careers, seed)
    daily = Daily(careers, seed)
    daily.run()
    with tempfile.TemporaryDirectory(prefix="hr-datagen-") as tmp:
        day_csv = Path(tmp) / "mart_fct_employee_day.csv"
        daily.emit(day_csv)
        counts = write_all(out, schema, Sources(scenario, careers, daily, seed))
        result = self_check(daily, scenario, Path(tmp), day_csv)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    (out / "truth.json").write_text(text, encoding="utf-8")
    return Run(scenario, careers, daily, counts, result)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m hr_datagen.generate", description=__doc__)
    parser.add_argument("--out", type=Path, help="default: data/out at the repository root")
    args = parser.parse_args(argv)
    root = find_root(Path.cwd())
    if root is None:
        print("error: no spec/schema.yml in this folder or any parent", file=sys.stderr)
        return 2
    out = args.out if args.out is not None else root / DEFAULT_OUT
    problem = prepare(out)
    if problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    run = generate(root, out)
    counts, result = run.counts, run.result
    print(f"wrote {len(counts)} source files and truth.json ({sum(counts.values()):,} rows)")
    problems = misses(result, run.scenario)
    checks = len(result["facts"]) + len(result["rates"])
    print(f"self-check: {checks - len(problems)} of {checks} facts and rates pass")
    for line in problems:
        print(f"miss {line}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
