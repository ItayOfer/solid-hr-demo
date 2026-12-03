"""Write dbt's YAML (sources, descriptions and generic tests) from the data model in
spec/schema.yml.

Usage: uv run python -m hr_datagen.dbt_yaml [--check]   (also `make dbt-yaml`)

It writes, under pipeline/models/:
  sources.yml            source `raw`, in the target's own database and schema, with the 14 raw_
                         tables, each described by its source's comment;
  staging/_staging.yml   one entry per stg_ view;
  core/_core.yml         one entry per core table;
  marts/_marts.yml       one entry per mart table.

Each model entry carries the spec's table comment as its description and, per column in spec
order, the spec's column comment and these generic tests: not_null on a column that is not
nullable or is the whole primary key; unique on a one-column primary key; relationships on a
column that references another table (a staging column points at the staging table of the source
it names). A composite primary key gets a model-level unique test on the key's columns joined.

Like hr_datagen.erd, it depends only on the spec, so the same spec always gives the same files.
With --check it writes nothing and returns 1 if any file differs from what the spec gives.
To cover another layer, add it to MODEL_FOLDERS.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

from hr_datagen.erd import find_root
from hr_datagen.spec import Table, layer, load

DEFAULT_SPEC = Path("spec/schema.yml")
MODELS = Path("pipeline/models")
SOURCES_FILE = MODELS / "sources.yml"
# (folder under pipeline/models, spec layer): one YAML file per folder, named _<folder>.yml.
MODEL_FOLDERS: tuple[tuple[str, str], ...] = (
    ("staging", "stg"),
    ("core", "core"),
    ("marts", "mart"),
)
HEADER = (
    "# Generated from spec/schema.yml by `uv run python -m hr_datagen.dbt_yaml` (make dbt-yaml).\n"
    "# Do not edit by hand: change the spec and regenerate.\n"
)


def _dump(document: dict[str, Any]) -> str:
    return HEADER + yaml.safe_dump(
        document, sort_keys=False, allow_unicode=True, width=1000, default_flow_style=False
    )


def _reference(table: Table, column: dict[str, Any]) -> tuple[str, str]:
    """The model and column a column references; staging columns name sources, so they point at
    the source's staging view."""
    target, field = column["references"].split(".")
    if table.get("layer") == "stg":
        target = f"stg_{target}"
    return target, field


def column_tests(table: Table, column: dict[str, Any]) -> list[Any]:
    key = table.get("primary_key") or []
    tests: list[Any] = []
    if column.get("nullable", True) is False or key == [column["name"]]:
        tests.append("not_null")
    if key == [column["name"]]:
        tests.append("unique")
    if "references" in column:
        target, field = _reference(table, column)
        tests.append({"relationships": {"arguments": {"to": f"ref('{target}')", "field": field}}})
    return tests


def model_entry(table: Table) -> dict[str, Any]:
    entry: dict[str, Any] = {"name": table["name"], "description": table["comment"]}
    key = table.get("primary_key") or []
    if len(key) > 1:
        expression = " || '|' || ".join(f"coalesce(to_varchar({k}), '')" for k in key)
        entry["data_tests"] = [{"unique": {"arguments": {"column_name": expression}}}]
    columns = []
    for column in table["columns"]:
        item: dict[str, Any] = {"name": column["name"], "description": column["comment"]}
        tests = column_tests(table, column)
        if tests:
            item["data_tests"] = tests
        columns.append(item)
    entry["columns"] = columns
    return entry


def sources_document(schema: dict[str, Any]) -> dict[str, Any]:
    raw = layer(schema, "raw")
    return {
        "version": 2,
        "sources": [
            {
                "name": "raw",
                "description": "The source files as loaded by make load (scripts/sf/load_raw.py).",
                "database": "{{ target.database }}",
                "schema": "{{ target.schema }}",
                "tables": [
                    {
                        "name": name,
                        "description": table["comment"],
                        "columns": [
                            {"name": c["name"], "description": c["comment"]}
                            for c in table["columns"]
                        ],
                    }
                    for name, table in raw.items()
                ],
            }
        ],
    }


def models_document(schema: dict[str, Any], layer_name: str) -> dict[str, Any]:
    return {
        "version": 2,
        "models": [model_entry(t) for t in layer(schema, layer_name).values()],
    }


def render(schema: dict[str, Any]) -> dict[Path, str]:
    """Every file this module writes, by path relative to the repository root, and its text."""
    files = {SOURCES_FILE: _dump(sources_document(schema))}
    for folder, layer_name in MODEL_FOLDERS:
        files[MODELS / folder / f"_{folder}.yml"] = _dump(models_document(schema, layer_name))
    return files


def main(argv: list[str] | None = None) -> int:
    """Write the files, or with --check report whether they are current.

    Returns 0 when written or current, 1 when --check finds a file missing or stale, 2 when the
    repository root can't be found.
    """
    parser = argparse.ArgumentParser(prog="python -m hr_datagen.dbt_yaml", description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit 1 if a file is stale")
    args = parser.parse_args(argv)

    root = find_root(Path.cwd())
    if root is None:
        print("error: no spec/schema.yml in this folder or any parent", file=sys.stderr)
        return 2
    files = render(load(root / DEFAULT_SPEC))
    stale = []
    for relative, text in files.items():
        path = root / relative
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        if current == text:
            continue
        if args.check:
            stale.append(str(relative))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {relative}")
    if stale:
        print("stale, run make dbt-yaml: " + ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
