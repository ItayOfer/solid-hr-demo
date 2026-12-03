"""Write the ERD (docs/erd.md) from the data model in spec/schema.yml.

Usage: uv run python -m hr_datagen.erd [--check] [--out PATH] [--spec PATH]

By default it reads spec/schema.yml and writes docs/erd.md at the repository root, found by
walking up from the current folder to the one holding spec/schema.yml.

The output is Markdown with two Mermaid erDiagram blocks, one for the core tables and one for
the marts, followed by a table of each table's grain and history and the column list. It
depends only on the spec's content, so the same spec always gives the same file, byte for byte.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

DEFAULT_SPEC = Path("spec/schema.yml")
DEFAULT_OUT = Path("docs/erd.md")

HISTORY_TEXT = {
    "effective_dated": "effective-dated: valid_from_date to valid_to_date, null while current",
    "event": "one row per event, with its date",
    "none": "none: not versioned",
}


def _mermaid_type(sql_type: str) -> str:
    """Mermaid attribute types can't hold parentheses or commas: NUMBER(12,2) becomes NUMBER."""
    match = re.match(r"[A-Za-z_]+", str(sql_type))
    return match.group(0) if match else "UNKNOWN"


def _cell(value: Any) -> str:
    """One Markdown table cell: a single line, with pipes escaped."""
    text = " ".join(str(value if value is not None else "").split())
    return text.replace("|", "\\|")


def _diagram(tables: list[dict[str, Any]]) -> list[str]:
    """One Mermaid erDiagram: each table with its key columns, then its relationships."""
    lines = ["```mermaid", "erDiagram"]
    for table in tables:
        keys = set(table.get("primary_key") or [])
        lines.append(f"    {table['name']} {{")
        for column in table.get("columns") or []:
            markers = []
            if column["name"] in keys:
                markers.append("PK")
            if "references" in column:
                markers.append("FK")
            if not markers:
                continue  # the diagram shows keys only; every column is listed below it
            lines.append(
                f"        {_mermaid_type(column['type'])} {column['name']} {', '.join(markers)}"
            )
        lines.append("    }")
    for table in tables:
        for column in table.get("columns") or []:
            ref = column.get("references")
            if not ref:
                continue
            parent = ref.split(".")[0]
            # Many rows point at one parent row; the parent is optional when the key is nullable.
            parent_end = "||" if column.get("nullable", True) is False else "o|"
            lines.append(f'    {table["name"]} }}o--{parent_end} {parent} : "{column["name"]}"')
    lines.append("```")
    return lines


def _summary(tables: list[dict[str, Any]], with_history: bool) -> list[str]:
    """A table of each table's grain, history and lineage."""
    if with_history:
        lines = ["| Table | Grain | History | Built from |", "| --- | --- | --- | --- |"]
    else:
        lines = ["| Table | Grain | Built from |", "| --- | --- | --- |"]
    for table in tables:
        cells = [f"`{table['name']}`", _cell(table.get("grain"))]
        if with_history:
            cells.append(_cell(HISTORY_TEXT.get(table.get("history"), table.get("history"))))
        cells.append(_cell(", ".join(f"`{b}`" for b in table.get("built_from") or [])))
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def _columns(table: dict[str, Any]) -> list[str]:
    """The column list of one table, folded so the page stays short."""
    keys = set(table.get("primary_key") or [])
    lines = [
        "<details>",
        f"<summary><code>{table['name']}</code>: {_cell(table.get('comment'))}</summary>",
        "",
        "| Column | Type | Key | Null | PII | Comment |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for column in table.get("columns") or []:
        key = []
        if column["name"] in keys:
            key.append("PK")
        if column.get("references"):
            key.append(f"FK `{column['references']}`")
        cells = [
            f"`{column['name']}`",
            _cell(column.get("type")),
            _cell(", ".join(key)),
            "yes" if column.get("nullable", True) else "no",
            _cell(column.get("pii") or ""),
            _cell(column.get("comment")),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "</details>", ""]
    return lines


def render(spec_path: Path) -> str:
    """The Markdown of docs/erd.md for the spec at spec_path."""
    with Path(spec_path).open(encoding="utf-8") as handle:
        spec = yaml.safe_load(handle)
    sources = spec.get("sources") or []
    every = spec.get("tables") or []
    core = [t for t in every if t.get("layer") == "core"]
    marts = [t for t in every if t.get("layer") == "mart"]

    lines = [
        "# ERD",
        "",
        "<!-- Written by `make erd` from spec/schema.yml. Do not edit by hand. -->",
        "",
        "The data model of `TEST_SANDBOX.ASSIGNMENT_ITAY`: "
        f"{len(sources)} source files, each landing as one `raw_` and one `stg_` table, "
        f"{len(core)} core tables and {len(marts)} marts. "
        "The diagrams show each table's keys (PK primary key, FK foreign key) and how tables "
        "join; every column is listed under each diagram. "
        "Source: [`spec/schema.yml`](../spec/schema.yml).",
        "",
        "## Core: the normalized model",
        "",
        "Built from the `stg_` tables. Contact details live here only.",
        "",
    ]
    lines += _diagram(core)
    lines += [""] + _summary(core, with_history=True) + [""]
    for table in core:
        lines += _columns(table)
    lines += [
        "## Marts: the star schema for Tableau and the agent",
        "",
        "Facts (`mart_fct_`) and dimensions (`mart_dim_`), built from core and other marts. "
        "History is one row per period (an employee-day, an employee-month, a department-month) "
        "or one row per event. No contact details.",
        "",
    ]
    lines += _diagram(marts)
    lines += [""] + _summary(marts, with_history=False) + [""]
    for table in marts:
        lines += _columns(table)
    lines += [
        "## Raw and staging: one pair per source file",
        "",
        "Each file a source system exports lands as `raw_<name>`: every column as text, "
        "exactly as delivered, plus `source_file_name`, `source_row_number` and `loaded_at`. "
        "It is then typed as `stg_<name>`: the declared types, plus anomaly flags as booleans. "
        "Anomalies are flagged, never deleted.",
        "",
        "| Source file | System | Raw table | Staging table | Grain | Flags |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for source in sources:
        name = source["name"]
        flags = ", ".join(f"`{f['name']}`" for f in source.get("flags") or [])
        cells = [
            f"`{source.get('file')}`",
            _cell(source.get("system")),
            f"`raw_{name}`",
            f"`stg_{name}`",
            _cell(source.get("grain")),
            _cell(flags),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def find_root(start: Path) -> Path | None:
    """The repository root: the nearest folder, from start upwards, that holds spec/schema.yml."""
    start = start.resolve()
    for folder in (start, *start.parents):
        if (folder / DEFAULT_SPEC).is_file():
            return folder
    return None


def _shown(path: Path) -> Path:
    """A path for messages: relative to the current folder when inside it."""
    try:
        return path.resolve().relative_to(Path.cwd().resolve())
    except ValueError:
        return path


def main(argv: list[str] | None = None) -> int:
    """Write the ERD, or with --check report whether the file on disk is current.

    Returns 0 when written or current, 1 when --check finds the file stale, 2 when the spec
    can't be found.
    """
    parser = argparse.ArgumentParser(prog="python -m hr_datagen.erd", description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit 1 if the file is stale")
    parser.add_argument("--out", type=Path, help="default: docs/erd.md at the repository root")
    parser.add_argument("--spec", type=Path, help="default: spec/schema.yml at the repository root")
    args = parser.parse_args(argv)

    spec, out = args.spec, args.out
    if spec is None or out is None:
        root = find_root(Path.cwd())
        if root is None:
            print(
                "error: no spec/schema.yml in this folder or any parent; run from the repository "
                "or pass --spec and --out",
                file=sys.stderr,
            )
            return 2
        spec = spec if spec is not None else root / DEFAULT_SPEC
        out = out if out is not None else root / DEFAULT_OUT
    if not spec.is_file():
        print(f"error: spec not found: {_shown(spec)}", file=sys.stderr)
        return 2

    expected = render(spec)
    if args.check:
        current = out.read_text(encoding="utf-8") if out.exists() else None
        if current != expected:
            print(f"{_shown(out)} is stale: run make erd", file=sys.stderr)
            return 1
        print(f"{_shown(out)} is up to date")
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(expected)
    print(f"wrote {_shown(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
