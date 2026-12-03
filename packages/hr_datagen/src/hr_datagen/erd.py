"""Write the ERD (docs/erd.md) from the data model in spec/schema.yml.

Usage: uv run python -m hr_datagen.erd [--check] [--out PATH] [--spec PATH]

By default it reads spec/schema.yml and writes docs/erd.md at the repository root, found by
walking up from the current folder to the one holding spec/schema.yml.

The page, top to bottom: how to read it; the layers (a flowchart); the core subject areas (a
flowchart map); the core by subject area (one diagram per area, with columns); the marts
in Kimball style (a bus matrix, then one star per fact); the raw and staging tables; and the full
column reference. It depends only on the spec's content, so the same spec always gives the same
file, byte for byte. Diagrams use plain Mermaid erDiagram and flowchart syntax, so they render on
GitHub.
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
SYSTEM_NAMES = {
    "hr": "HR system",
    "time_clock": "Time-clock system",
    "leave": "Leave system",
    "finance": "Finance system",
    "operations": "Operations system",
}
# Layout hint, not data: the order in which core tables are declared in each subject-area
# diagram. Mermaid's layout follows declaration order, and this order was picked by rendering the
# diagrams and keeping the one with the fewest crossing lines. A table not listed comes after
# these, in spec order.
LAYOUT_HINT = (
    "core_leave_types",
    "core_leave_requests",
    "core_employees",
    "core_compensation",
    "core_assignments",
    "core_lifecycle_events",
    "core_jobs",
    "core_departments",
    "core_department_budgets",
    "core_sites",
    "core_company_events",
    "core_scheduled_shifts",
    "core_clock_punches",
    "core_public_holidays",
)

Table = dict[str, Any]


def _layout(tables: list[Table]) -> list[Table]:
    """Tables in LAYOUT_HINT order, then any others in their spec order."""
    hint = {name: i for i, name in enumerate(LAYOUT_HINT)}
    return sorted(tables, key=lambda t: hint.get(t["name"], len(hint)))


# ------------------------------------------------------------------------------ small helpers


def _mermaid_type(sql_type: str) -> str:
    """Mermaid attribute types can't hold parentheses or commas: NUMBER(12,2) becomes NUMBER."""
    match = re.match(r"[A-Za-z_]+", str(sql_type))
    return match.group(0) if match else "UNKNOWN"


def _cell(value: Any) -> str:
    """One Markdown table cell: a single line, with pipes escaped."""
    text = " ".join(str(value if value is not None else "").split())
    return text.replace("|", "\\|")


def _row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _and(items: list[str]) -> str:
    """Names in prose: a, b and c."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _label(column: dict[str, Any]) -> str:
    """The relationship's verb phrase, read from the parent side; the column name if none."""
    label = column.get("label") or column["name"]
    return str(label).replace('"', "'")


def _foreign_keys(table: Table) -> list[tuple[dict[str, Any], str]]:
    """(column, parent table) for each column of the table that references another table."""
    result = []
    for column in table.get("columns") or []:
        ref = column.get("references")
        if ref:
            result.append((column, str(ref).split(".")[0]))
    return result


def _relationship(
    parent: str, child: str, required: bool, label: str, child_first: bool = False
) -> str:
    """One crow's-foot line: exactly one (or zero or one) parent, zero or many children.

    Written parent first by default. Mermaid places the first-named table above the other, so a
    star writes half its joins child first to put those dimensions below the fact.
    """
    if child_first:
        parent_end = "||" if required else "o|"
        return f'    {child} }}o--{parent_end} {parent} : "{label}"'
    parent_end = "||" if required else "|o"
    return f'    {parent} {parent_end}--o{{ {child} : "{label}"'


def _attribute(column: dict[str, Any], keys: set[str]) -> str:
    markers = (["PK"] if column["name"] in keys else []) + (
        ["FK"] if column.get("references") else []
    )
    suffix = f" {', '.join(markers)}" if markers else ""
    return f"        {_mermaid_type(column['type'])} {column['name']}{suffix}"


def _entity(table: Table, show: str) -> list[str]:
    """An entity block. show: all (every column), keys (PK and FK columns) or pk (PK only)."""
    keys = set(table.get("primary_key") or [])
    columns = []
    for column in table.get("columns") or []:
        is_key = column["name"] in keys
        if show == "all" or is_key or (show == "keys" and column.get("references")):
            columns.append(_attribute(column, keys))
    return [f"    {table['name']} {{", *columns, "    }"]


def _diagram(body: list[str]) -> list[str]:
    return ["```mermaid", "erDiagram", *body, "```", ""]


# ------------------------------------------------------------------------------ sections


def _legend(spec: dict[str, Any]) -> list[str]:
    return [
        "## How to read this page",
        "",
        "- **Boxes** are tables. Where a box lists columns, each reads `TYPE name`, and `PK` marks "
        "the primary key, `FK` a foreign key (a column pointing at another table's key). Types "
        "are shown without sizes, so `NUMBER(12,2)` appears as `NUMBER`; the column reference at "
        "the end has the full types and a comment on every column.",
        "- **Lines** join a foreign key to the table it points at. The label reads from the parent "
        'side: `core_sites ||--o{ core_departments : "hosts"` reads "a site hosts departments".',
        "- **Line ends** use crow's-foot notation. In the Mermaid text: `||` exactly one, `o|` (or "
        "`|o`) zero or one, `}o` (or `o{`) zero or many, `}|` (or `|{`) one or many. In the "
        "picture, a bar means one, a circle means zero (optional) and a crow's foot means many. "
        "A parent end of zero or one means the foreign key may be empty.",
        "- **Layers** live in one schema, `TEST_SANDBOX.ASSIGNMENT_ITAY`, and are told apart by "
        "their prefix: `raw_` (files as delivered), `stg_` (typed and flagged), `core_` (the "
        "normalized model) and `mart_` (the star schema for Tableau and the agent).",
        "",
    ]


def _layers(spec: dict[str, Any], core: list[Table], marts: list[Table]) -> list[str]:
    sources = spec.get("sources") or []
    systems: dict[str, int] = {}
    for source in sources:
        systems[source.get("system")] = systems.get(source.get("system"), 0) + 1
    facts = [t for t in marts if t["name"].startswith("mart_fct_")]
    dims = [t for t in marts if t["name"].startswith("mart_dim_")]
    n = len(sources)
    lines = [
        "## The layers",
        "",
        "Each source system exports CSV files. Each file lands as one `raw_` table and is typed "
        "as one `stg_` table; the core model is built from staging, and the marts from the core.",
        "",
        "```mermaid",
        "flowchart LR",
    ]
    for system, count in systems.items():
        name = SYSTEM_NAMES.get(system, f"{system} system")
        files = "file" if count == 1 else "files"
        lines.append(f'    sys_{system}["{name}<br/>{count} {files}"]')
    lines += [
        f'    raw["raw_ tables: {n}<br/>as delivered, all text"]',
        f'    stg["stg_ tables: {n}<br/>typed, anomalies flagged"]',
        f'    core["core_ tables: {len(core)}<br/>the normalized model"]',
        f'    marts["mart_ tables: {len(marts)}<br/>{len(facts)} facts, {len(dims)} dimensions"]',
    ]
    lines += [f"    sys_{system} --> raw" for system in systems]
    lines += ["    raw --> stg", "    stg --> core", "    core --> marts", "```", ""]
    return lines


def _subject_areas(spec: dict[str, Any], core: list[Table]) -> list[dict[str, Any]]:
    """The spec's subject areas in order, each with its core tables (spec order) under "tables".

    An area that a core table names but the list lacks is added at the end, titled by its id.
    """
    areas = {str(a["id"]): {**a, "tables": []} for a in spec.get("subject_areas") or []}
    for table in core:
        area = str(table.get("subject_area"))
        areas.setdefault(area, {"id": area, "title": area, "tables": []})["tables"].append(table)
    return [a for a in areas.values() if a["tables"]]


def _title(area: dict[str, Any]) -> str:
    return str(area.get("title") or area["id"])


def _area_map(spec: dict[str, Any], core: list[Table]) -> list[str]:
    """A flowchart of the subject areas: one node per area listing its tables, and one edge per
    pair of areas joined by a foreign key, from the referencing area to the referenced one."""
    areas = _subject_areas(spec, core)
    area_of = {t["name"]: a["id"] for a in areas for t in a["tables"]}
    spec_order = {t["name"]: i for i, t in enumerate(core)}
    edges: dict[tuple[str, str], list[str]] = {}
    for area in areas:
        for table in area["tables"]:
            for _, parent in _foreign_keys(table):
                target = area_of.get(parent)
                if target is None or target == area["id"]:
                    continue
                via = edges.setdefault((area["id"], target), [])
                if parent not in via:
                    via.append(parent)
    rank = {a["id"]: i for i, a in enumerate(areas)}
    lines = [
        "## Core subject areas",
        "",
        "The core tables fall into subject areas. Each box lists an area's tables; an arrow means "
        "tables in one area point at tables in another, through the tables named on the arrow. "
        "The next section draws every table and join inside each area.",
        "",
        "```mermaid",
        "flowchart LR",
    ]
    for area in areas:
        text = "<br/>".join([_title(area)] + [t["name"] for t in area["tables"]])
        lines.append(f'    area_{area["id"]}["{text}"]')
    for (child, parent), via in sorted(edges.items(), key=lambda e: (rank[e[0][0]], rank[e[0][1]])):
        names = ", ".join(sorted(via, key=lambda name: spec_order[name]))
        lines.append(f'    area_{child} -->|"via {names}"| area_{parent}')
    lines += ["```", ""]
    for area in areas:
        lines.append(f"- **{_title(area)}** (`{area['id']}`): {_cell(area.get('description'))}")
    lines += ["", _row(["Table", "Subject area", "Grain", "History"]), _row(["---"] * 4)]
    for table in core:
        history = HISTORY_TEXT.get(table.get("history"), table.get("history"))
        cells = [
            f"`{table['name']}`",
            _cell(table.get("subject_area")),
            _cell(table.get("grain")),
            _cell(history),
        ]
        lines.append(_row(cells))
    return [*lines, ""]


def _areas(spec: dict[str, Any], core: list[Table], marts: list[Table]) -> list[str]:
    by_name = {t["name"]: t for t in core}
    areas = _subject_areas(spec, core)
    lines = [
        "## Core by subject area",
        "",
        "One diagram per area, with every column of its tables. A table from another area that "
        "it joins to appears with its key only.",
        "",
    ]
    for area in areas:
        tables = _layout(area["tables"])
        names = [t["name"] for t in tables]
        borrowed: list[str] = []
        joins: list[tuple[str, str, dict[str, Any]]] = []
        for table in tables:
            for column, parent in _foreign_keys(table):
                if parent not in names and parent not in borrowed:
                    borrowed.append(parent)
                joins.append((parent, table["name"], column))
        rank = {name: i for i, name in enumerate(names + borrowed)}
        joins.sort(key=lambda join: (rank[join[1]], rank[join[0]]))
        body: list[str] = []
        for table in tables:
            body += _entity(table, "all")
        for parent in borrowed:
            body += _entity(by_name[parent], "pk")
        body += [
            _relationship(parent, child, column.get("nullable", True) is False, _label(column))
            for parent, child, column in joins
        ]
        lines += [f"### {_title(area)}", ""]
        if area.get("description"):
            lines += [_cell(area["description"]), ""]
        drawn = {name for parent, child, _ in joins for name in (parent, child)}
        for name in names:
            if name in drawn:
                continue
            pointing = [t for t in core if any(p == name for _, p in _foreign_keys(t))]
            if pointing:
                where = _and([f"`{t['name']}` ({t.get('subject_area')} area)" for t in pointing])
                lines += [f"`{name}` has no line here: {where} point at it.", ""]
            else:
                users = [m["name"] for m in marts if name in (m.get("built_from") or [])]
                feeds = f"; it feeds {_and([f'`{u}`' for u in users])}" if users else ""
                lines += [f"`{name}` joins no other table{feeds}.", ""]
        lines += _diagram(body)
    return lines


def _marts(marts: list[Table]) -> list[str]:
    by_name = {t["name"]: t for t in marts}
    facts = [t for t in marts if t["name"].startswith("mart_fct_")]
    dims = [t for t in marts if t["name"].startswith("mart_dim_")]
    lines = [
        "## Marts: the star schema",
        "",
        "Kimball style: facts (`mart_fct_`) hold the measurements at a stated grain; dimensions "
        "(`mart_dim_`) hold what they are filtered and grouped by. No mart holds contact details.",
        "",
        "### Bus matrix",
        "",
        "One row per fact, one column per dimension; ✓ where the fact joins the dimension.",
        "",
        _row(["Fact", "Grain", *[f"`{d['name'].removeprefix('mart_dim_')}`" for d in dims]]),
        _row(["---"] * (2 + len(dims))),
    ]
    for fact in facts:
        parents = {p for _, p in _foreign_keys(fact)}
        marks = ["✓" if d["name"] in parents else "" for d in dims]
        lines.append(_row([f"`{fact['name']}`", _cell(fact.get("grain")), *marks]))
    lines += ["", "Column names drop the `mart_dim_` prefix.", ""]
    unused = [
        d["name"]
        for d in dims
        if not any(d["name"] in {p for _, p in _foreign_keys(f)} for f in facts)
    ]
    for name in unused:
        own = [f"`{p}`" for _, p in _foreign_keys(by_name[name])]
        via = f"; it joins {_and(own)}" if own else ""
        lines += [f"`{name}` is joined by no fact{via}.", ""]
    for fact in facts:
        body = _entity(fact, "keys")
        shown: list[str] = []
        for _, parent in _foreign_keys(fact):
            if parent not in shown:
                shown.append(parent)
        below = set(shown[(len(shown) + 1) // 2 :])  # half the dimensions under the fact
        for parent in shown:
            body += _entity(by_name[parent], "pk")
        relationships = [
            _relationship(
                parent,
                fact["name"],
                column.get("nullable", True) is False,
                _label(column),
                child_first=parent in below,
            )
            for column, parent in _foreign_keys(fact)
        ]
        lines += [
            f"### Star: `{fact['name']}`",
            "",
            f"Grain: {_cell(fact.get('grain'))}.",
            "",
            *_diagram(body + relationships),
        ]
    joins = [(d, c, p) for d in dims for c, p in _foreign_keys(d)]
    if joins:
        lines += [
            "### Joins between dimensions",
            "",
            _row(["Dimension", "Column", "Points at", "Parent end", "Reads"]),
            _row(["---"] * 5),
        ]
        for dim, column, parent in joins:
            reads = f"{parent} {_label(column)} {dim['name']}"
            end = "exactly one" if column.get("nullable", True) is False else "zero or one"
            cells = [f"`{dim['name']}`", f"`{column['name']}`", f"`{parent}`", end, _cell(reads)]
            lines.append(_row(cells))
        lines.append("")
    return lines


def _raw_and_staging(spec: dict[str, Any]) -> list[str]:
    lines = [
        "## Raw and staging: one pair per source file",
        "",
        "Each file a source system exports lands as `raw_<name>`: every column as text, "
        "exactly as delivered, plus `source_file_name`, `source_row_number` and `loaded_at`. "
        "It is then typed as `stg_<name>`: the declared types, plus anomaly flags as booleans. "
        "Anomalies are flagged, never deleted.",
        "",
        _row(["Source", "System", "File", "Raw table", "Staging table", "Grain", "Flags"]),
        _row(["---"] * 7),
    ]
    for source in spec.get("sources") or []:
        name = source["name"]
        flags = ", ".join(f"`{f['name']}`" for f in source.get("flags") or [])
        cells = [
            f"`{name}`",
            _cell(source.get("system")),
            f"`{source.get('file')}`",
            f"`raw_{name}`",
            f"`stg_{name}`",
            _cell(source.get("grain")),
            _cell(flags),
        ]
        lines.append(_row(cells))
    return [*lines, ""]


def _columns(table: Table) -> list[str]:
    """The column list of one table, folded so the page stays short."""
    keys = set(table.get("primary_key") or [])
    lines = [
        "<details>",
        f"<summary><code>{table['name']}</code>: {_cell(table.get('comment'))}</summary>",
        "",
        _row(["Column", "Type", "Key", "Null", "PII", "Comment"]),
        _row(["---"] * 6),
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
        lines.append(_row(cells))
    return [*lines, "", "</details>", ""]


def render(spec_path: Path) -> str:
    """The Markdown of docs/erd.md for the spec at spec_path."""
    with Path(spec_path).open(encoding="utf-8") as handle:
        spec = yaml.safe_load(handle)
    every = spec.get("tables") or []
    core = [t for t in every if t.get("layer") == "core"]
    marts = [t for t in every if t.get("layer") == "mart"]

    lines = [
        "# ERD",
        "",
        "<!-- Written by `make erd` from spec/schema.yml. Do not edit by hand. -->",
        "",
        "The data model of `TEST_SANDBOX.ASSIGNMENT_ITAY`, written from "
        "[`spec/schema.yml`](../spec/schema.yml).",
        "",
        *_legend(spec),
        *_layers(spec, core, marts),
        *_area_map(spec, core),
        *_areas(spec, core, marts),
        *_marts(marts),
        *_raw_and_staging(spec),
        "## Column reference",
        "",
        "Every core and mart table with every column, its type, key, whether it may be empty, "
        "its personal-data tag and its comment.",
        "",
        "### Core",
        "",
    ]
    for table in core:
        lines += _columns(table)
    lines += ["### Marts", ""]
    for table in marts:
        lines += _columns(table)
    return "\n".join(lines).rstrip("\n") + "\n"


# ------------------------------------------------------------------------------ command line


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
