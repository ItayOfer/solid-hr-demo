"""Draw the ERD pictures for the summary document from spec/schema.yml (only that file).

Writes deliverables/erd_core.png (14 core tables, grouped by subject area) and
deliverables/erd_marts.png (the star schema). Run it with `make erd-image`.
The layout is fixed and everything is sorted, so two runs write identical bytes.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import yaml  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FONT = {"family": "DejaVu Sans Mono", "size": 7.5}
CHAR_W, LINE_H, PAD = 0.066, 0.13, 0.07  # inches per character and per text line
AREAS = ["leave", "attendance", "people", "organization"]
AREA_COLOURS = {
    "leave": "#f3e5f5",
    "attendance": "#e3f2fd",
    "people": "#e8f5e9",
    "organization": "#fff8e1",
}
Table = dict[str, Any]


def load_tables(schema: Path) -> dict[str, Table]:
    """Every core and mart table of the spec by name."""
    tables = yaml.safe_load(schema.read_text(encoding="utf-8"))["tables"]
    return {t["name"]: t for t in sorted(tables, key=lambda t: t["name"])}


def box_lines(table: Table) -> list[str]:
    """The table name, then one line per PK or FK column."""
    keys = set(table["primary_key"])
    lines = []
    for col in table["columns"]:
        tags = (["PK"] if col["name"] in keys else []) + (["FK"] if "references" in col else [])
        if tags:
            lines.append(f"{'/'.join(tags):6}{col['name']}")
    return [table["name"], *sorted(lines)]


def links(tables: dict[str, Table], names: set[str], star: bool = False) -> list[tuple[str, str]]:
    """(child, parent) for every FK between two tables of `names`, once per pair.

    With `star`, only fact-to-dimension links (and the company-event dimension's own) are kept.
    """
    pairs = set()
    for name in names:
        for col in tables[name]["columns"]:
            parent = col.get("references", ".").split(".")[0]
            if parent in names and parent != name:
                if not star or "_fct_" in name or name.endswith("company_event"):
                    pairs.add((name, parent))
    return sorted(pairs)


def edge_point(
    box: tuple[float, float, float, float], to: tuple[float, float]
) -> tuple[float, float]:
    """Where the line from the box centre towards `to` leaves the box."""
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    dx, dy = to[0] - cx, to[1] - cy
    k = min((w / 2) / abs(dx) if dx else 9e9, (h / 2) / abs(dy) if dy else 9e9)
    return cx + dx * k, cy + dy * k


def draw(
    tables: dict[str, Table],
    pos: dict[str, tuple[float, float]],
    colour: dict[str, str],
    title: str,
    out: Path,
    star: bool = False,
) -> None:
    """Draw boxes (top-left corner at pos, in inches), FK lines and a title, and save a PNG."""
    boxes = {}
    for name, (x, y) in sorted(pos.items()):
        lines = box_lines(tables[name])
        w = max(len(s) for s in lines) * CHAR_W + 2 * PAD
        h = len(lines) * LINE_H + 2 * PAD
        boxes[name] = (x, y, w, h)
    width = max(x + w for x, _, w, _ in boxes.values()) + 0.4
    height = max(y + h for _, y, _, h in boxes.values()) + 0.4
    fig, ax = plt.subplots(figsize=(width, height))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")
    ax.text(0.3, 0.3, title, fontsize=11, weight="bold", va="center")
    for child, parent in links(tables, set(pos), star):
        c, p = boxes[child], boxes[parent]
        c_mid, p_mid = (c[0] + c[2] / 2, c[1] + c[3] / 2), (p[0] + p[2] / 2, p[1] + p[3] / 2)
        ax.annotate(
            "",
            xy=edge_point(p, c_mid),
            xytext=edge_point(c, p_mid),
            arrowprops={"arrowstyle": "-|>", "lw": 0.6, "color": "#607d8b", "mutation_scale": 8},
            zorder=1,
        )
    for name, (x, y, w, h) in sorted(boxes.items()):
        ax.add_patch(Rectangle((x, y), w, h, fc=colour[name], ec="#37474f", lw=0.8, zorder=2))
        for i, line in enumerate(box_lines(tables[name])):
            weight = "bold" if i == 0 else "normal"
            ax.text(x + PAD, y + PAD + i * LINE_H, line, va="top", weight=weight, zorder=3, **FONT)
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)


def core_picture(tables: dict[str, Table], out: Path) -> None:
    """The 14 core tables in four columns, one per subject area, in the spec's area order."""
    core = {n: t for n, t in tables.items() if t["layer"] == "core"}
    start = {"leave": 2.6}  # leave sits level with the employee box, so its line stays short
    order = {"attendance": ["core_clock_punches", "core_scheduled_shifts", "core_public_holidays"]}
    pos, colour = {}, {}
    for i, area in enumerate(AREAS):
        y = start.get(area, 0.9)
        names = sorted(n for n, t in core.items() if t["subject_area"] == area)
        for name in order.get(area, names):
            pos[name] = (0.4 + i * 2.8, y)
            colour[name] = AREA_COLOURS[area]
            y += len(box_lines(core[name])) * LINE_H + 0.45
    pos["core_public_holidays"] = (0.4 + 1 * 2.8, 4.2)  # joins nothing: keep it out of the way
    title = "Core tables, one column per subject area: " + ", ".join(AREAS)
    draw(core, pos, colour, title, out)


def marts_picture(tables: dict[str, Table], out: Path) -> None:
    """The star schema: facts in the middle row, dimensions in rows above and below."""
    marts = {n: t for n, t in tables.items() if t["layer"] == "mart"}
    rows = [  # fixed order, chosen so the lines cross as little as possible
        ["mart_dim_leave_type", "mart_dim_date", "mart_dim_employee"],
        [
            "mart_fct_leave_day",
            "mart_fct_employee_day",
            "mart_fct_lifecycle_event",
            "mart_fct_employee_month",
            "mart_fct_department_month",
        ],
        ["mart_dim_job", "mart_dim_department", "mart_dim_month", "mart_dim_site"],
    ]
    pos = {"mart_dim_company_event": (13.0, 4.0)}  # joins date and site only, so it sits aside
    for r, names in enumerate(rows):
        pitch = 12.0 / len(names)
        for i, name in enumerate(names):
            pos[name] = (0.4 + i * pitch, 1.0 + r * 3.3)
    assert sorted(pos) == sorted(marts), "mart list changed"
    colour = {n: "#ffe0b2" if "_fct_" in n else "#e1f5fe" for n in pos}
    title = "Star schema: 5 facts (orange) in the middle, 8 dimensions (blue) around them"
    draw(marts, pos, colour, title, out, star=True)


def main() -> None:
    """Read the spec and write both pictures."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--schema", type=Path, default=ROOT / "spec" / "schema.yml")
    ap.add_argument("--out", type=Path, default=ROOT / "deliverables")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tables = load_tables(args.schema)
    core_picture(tables, args.out / "erd_core.png")
    marts_picture(tables, args.out / "erd_marts.png")


if __name__ == "__main__":
    main()
