"""Draw the ERD pictures for the summary document from spec/schema.yml (only that file).

Writes deliverables/erd_core.png (the 14 core tables, coloured by subject area) and
deliverables/erd_marts.png (the star schema). Run it with `make erd-image`.

Tables, columns and links come from the spec. Each line is one-to-many: a crow's foot at the
foreign-key end (many rows), a bar at the referenced end (one row). The layout is fixed in this
file and checked by tests/spec/test_erd_image.py: no line passes behind a box other than its own
two ends, so every line on the page is a real foreign key. Everything is sorted, so two runs write
identical bytes.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import yaml  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FONT_SIZE = 8.5
FONT = {"family": "DejaVu Sans Mono", "size": FONT_SIZE}
CHAR_W, LINE_H, PAD = FONT_SIZE * 0.64 / 72, FONT_SIZE * 1.3 / 72, 0.09  # inches
AREAS = {  # subject area id → the name the summary uses, and its colour
    "organization": ("Organization", "#fff8e1"),
    "people": ("People and careers", "#e8f5e9"),
    "attendance": ("Time and attendance", "#e3f2fd"),
    "leave": ("Leave", "#f3e5f5"),
}
FACT, DIM = "#ffe0b2", "#e1f5fe"
MARTS_LINE = "#b0bec5"  # paler than the core picture, so the boxes stand out
FOOT_LEN, FOOT_HALF, BAR_GAP = 0.11, 0.06, 0.08  # the crow's foot and the bar, inches
HUB_GAP = 0.15  # lines that end at one point meet here, then share one stub and one bar
# Four equal blocks, one per subject area, in a 2 x 2 grid. Each block is a grid of 3 columns and
# 2 rows of equal cells; a table is centred in its cell. The slots were found by a search for the
# shortest lines with none behind a box: employees sit beside the people tables, attendance below
# the sites and leave below the employees. All sizes are inches.
CELL_W, CELL_H, BLOCK_PAD, BLOCK_HEAD, BLOCK_GAP, MARGIN_TOP = 2.2, 1.3, 0.15, 0.4, 0.4, 1.0
BLOCK_COLS, BLOCK_ROWS = 3, 2
BLOCK_CELLS = {  # subject area → (column, row) of its block in the 2 x 2 grid
    "organization": (0, 0),
    "people": (1, 0),
    "attendance": (0, 1),
    "leave": (1, 1),
}
CORE_SLOTS = {  # table → (column, row) of its cell inside its block
    "core_sites": (1, 1),
    "core_departments": (2, 0),
    "core_jobs": (2, 1),
    "core_department_budgets": (1, 0),
    "core_company_events": (0, 1),
    "core_employees": (2, 1),
    "core_assignments": (0, 0),
    "core_lifecycle_events": (0, 1),
    "core_compensation": (2, 0),
    "core_scheduled_shifts": (1, 0),
    "core_clock_punches": (2, 1),
    "core_public_holidays": (1, 1),
    "core_leave_types": (1, 0),
    "core_leave_requests": (2, 0),
}
MART_BANDS = [  # top dimensions, facts, bottom dimensions; lines only join adjacent bands
    ["mart_dim_leave_type", "mart_dim_date", "mart_dim_employee", "mart_dim_company_event"],
    [
        "mart_fct_leave_day",
        "mart_fct_employee_day",
        "mart_fct_lifecycle_event",
        "mart_fct_employee_month",
        "mart_fct_department_month",
    ],
    ["mart_dim_job", "mart_dim_department", "mart_dim_month", "mart_dim_site"],
]
Table = dict[str, Any]
Box = tuple[float, float, float, float]  # left, top, width, height
Point = tuple[float, float]
Line = tuple[str, str, Point, Point]  # child, parent, from, to


def load_tables(schema: Path) -> dict[str, Table]:
    """Every core and mart table of the spec by name."""
    tables = yaml.safe_load(schema.read_text(encoding="utf-8"))["tables"]
    return {t["name"]: t for t in sorted(tables, key=lambda t: t["name"])}


def box_lines(table: Table) -> list[str]:
    """The table name, then one line per PK or FK column, primary key first."""
    keys = set(table["primary_key"])
    rows = []
    for col in table["columns"]:
        tags = (["PK"] if col["name"] in keys else []) + (["FK"] if "references" in col else [])
        if tags:
            rows.append((col["name"] not in keys, col["name"], f"{'/'.join(tags):6}{col['name']}"))
    return [table["name"], *(text for _, _, text in sorted(rows))]


def size(table: Table) -> tuple[float, float]:
    lines = box_lines(table)
    return max(len(s) for s in lines) * CHAR_W + 2 * PAD, len(lines) * LINE_H + 2 * PAD


def links(tables: dict[str, Table], names: set[str]) -> list[tuple[str, str]]:
    """(child, parent) for every FK between two different tables of `names`, once per pair."""
    pairs = set()
    for name in names:
        for col in tables[name]["columns"]:
            parent = col.get("references", ".").split(".")[0]
            if parent in names and parent != name:
                pairs.add((name, parent))
    return sorted(pairs)


def edge_point(box: Box, to: Point) -> Point:
    """Where the line from the box centre towards `to` leaves the box."""
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    dx, dy = to[0] - cx, to[1] - cy
    k = min((w / 2) / abs(dx) if dx else 9e9, (h / 2) / abs(dy) if dy else 9e9)
    return cx + dx * k, cy + dy * k


def block_size() -> Point:
    return (
        BLOCK_COLS * CELL_W + 2 * BLOCK_PAD,
        BLOCK_ROWS * CELL_H + 2 * BLOCK_PAD + BLOCK_HEAD,
    )


def block_origin(area: str) -> Point:
    """Top-left corner of an area's block."""
    col, row = BLOCK_CELLS[area]
    w, h = block_size()
    return 0.4 + col * (w + BLOCK_GAP), MARGIN_TOP + row * (h + BLOCK_GAP)


def core_groups() -> dict[str, Box]:
    """One frame per subject area, named as the summary names it."""
    return {AREAS[a][0]: (*block_origin(a), *block_size()) for a in BLOCK_CELLS}


def core_layout(tables: dict[str, Table]) -> tuple[dict[str, Box], list[Line], dict[str, str]]:
    """The core tables at their fixed centres; a straight line per FK, edge to edge."""
    core = {n for n, t in tables.items() if t["layer"] == "core"}
    assert core == set(CORE_SLOTS), "the core tables changed: update CORE_SLOTS"
    boxes = {}
    for name, (col, row) in sorted(CORE_SLOTS.items()):
        ox, oy = block_origin(tables[name]["subject_area"])
        cx = ox + BLOCK_PAD + (col + 0.5) * CELL_W
        cy = oy + BLOCK_HEAD + BLOCK_PAD + (row + 0.5) * CELL_H
        w, h = size(tables[name])
        boxes[name] = (cx - w / 2, cy - h / 2, w, h)
    lines = []
    for child, parent in links(tables, core):
        c, p = boxes[child], boxes[parent]
        c_mid, p_mid = (c[0] + c[2] / 2, c[1] + c[3] / 2), (p[0] + p[2] / 2, p[1] + p[3] / 2)
        lines.append((child, parent, edge_point(c, p_mid), edge_point(p, c_mid)))
    colour = {n: AREAS[tables[n]["subject_area"]][1] for n in boxes}
    return boxes, lines, colour


def marts_layout(tables: dict[str, Table]) -> tuple[dict[str, Box], list[Line], dict[str, str]]:
    """Three bands of equal-height boxes. A fact's line to a dimension leaves the fact's top or
    bottom edge and ends on the dimension's facing edge, so it crosses only the gap between bands.
    Links between dimensions are left out (see docs/erd.md)."""
    marts = {n for n, t in tables.items() if t["layer"] == "mart"}
    assert marts == {n for band in MART_BANDS for n in band}, "the marts changed: update MART_BANDS"
    gap_x, gap_y, top = 0.35, 1.5, 0.9
    widths = {n: size(tables[n])[0] for n in marts}
    heights = [max(size(tables[n])[1] for n in band) for band in MART_BANDS]
    total = max(sum(widths[n] for n in band) + gap_x * (len(band) - 1) for band in MART_BANDS)
    boxes, y = {}, top
    for band, height in zip(MART_BANDS, heights, strict=True):
        used = sum(widths[n] for n in band) + gap_x * (len(band) - 1)
        x = 0.4 + (total - used) / 2
        for name in band:
            boxes[name] = (x, y, widths[name], height)
            x += widths[name] + gap_x
        y += height + gap_y
    above, facts = set(MART_BANDS[0]), MART_BANDS[1]
    lines = []
    for child in facts:
        parents = [p for c, p in links(tables, marts) if c == child]
        for k, parent in enumerate(parents):
            fx, fy, fw, fh = boxes[child]
            px, py, pw, ph = boxes[parent]
            start_x = fx + fw * (k + 1) / (len(parents) + 1)
            if parent in above:
                lines.append((child, parent, (start_x, fy), (px + pw / 2, py + ph)))
            else:
                lines.append((child, parent, (start_x, fy + fh), (px + pw / 2, py)))
    colour = {n: FACT if "_fct_" in n else DIM for n in boxes}
    return boxes, lines, colour


def crossings(boxes: dict[str, Box], lines: list[Line], margin: float = 0.02) -> list[str]:
    """Each line that passes through a box other than its own two ends (sampled finely)."""
    found = []
    for child, parent, (x0, y0), (x1, y1) in lines:
        for name, (x, y, w, h) in boxes.items():
            if name in (child, parent):
                continue
            for i in range(1, 400):
                t = i / 400
                px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                if x - margin < px < x + w + margin and y - margin < py < y + h + margin:
                    found.append(f"{child} -> {parent} passes behind {name}")
                    break
    return found


def edge_frame(box: Box, point: Point) -> tuple[Point, Point]:
    """For a point on a box edge: the unit vectors along that edge and out of the box."""
    x, y, w, h = box
    sides = {
        (0.0, -1.0): abs(point[1] - y),
        (0.0, 1.0): abs(point[1] - y - h),
        (-1.0, 0.0): abs(point[0] - x),
        (1.0, 0.0): abs(point[0] - x - w),
    }
    out = min(sides, key=sides.__getitem__)
    return (abs(out[1]), abs(out[0])), out


def along(start: Point, end: Point, out: Point, distance: float) -> Point:
    """The point on the line from `start` towards `end` that is `distance` away from the edge."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / length, dy / length
    step = distance / max(abs(ux * out[0] + uy * out[1]), 0.75)  # capped for shallow lines
    return start[0] + ux * step, start[1] + uy * step


def markers(boxes: dict[str, Box], line: Line, shared: bool) -> list[tuple[Point, Point]]:
    """The line, the crow's foot at its foreign-key end and the bar at its referenced end. When
    `shared`, other lines end at the same point: they meet just outside the box, and one stub and
    one bar serve them all."""
    child, parent, start, end = line
    tangent, out = edge_frame(boxes[child], start)
    apex = along(start, end, out, FOOT_LEN)
    prongs = [
        (apex, (start[0] + k * FOOT_HALF * tangent[0], start[1] + k * FOOT_HALF * tangent[1]))
        for k in (-1, 0, 1)
    ]
    tangent, out = edge_frame(boxes[parent], end)
    if shared:
        hub = (end[0] + HUB_GAP * out[0], end[1] + HUB_GAP * out[1])
        path = [(start, hub), (hub, end)]
        mid = (end[0] + BAR_GAP * out[0], end[1] + BAR_GAP * out[1])
    else:
        path = [(start, end)]
        mid = along(end, start, out, BAR_GAP)
    bar = (
        (mid[0] - FOOT_HALF * tangent[0], mid[1] - FOOT_HALF * tangent[1]),
        (mid[0] + FOOT_HALF * tangent[0], mid[1] + FOOT_HALF * tangent[1]),
    )
    return [*path, *prongs, bar]


def draw(
    tables: dict[str, Table],
    layout: tuple[dict[str, Box], list[Line], dict[str, str]],
    title: str,
    legend: list[tuple[str, str]],
    out: Path,
    line_colour: str = "#546e7a",
    line_width: float = 0.7,
    groups: dict[str, Box] | None = None,
    marker_colour: str | None = None,
    note: str = "crow's foot: many rows  ·  bar: one row",
) -> None:
    """Draw the boxes, the FK lines, a title and a legend, and save a PNG at 150 dpi."""
    boxes, lines, colour = layout
    frames = groups or {}
    extent = [*boxes.values(), *frames.values()]
    width = max(x + w for x, _, w, _ in extent) + 0.4
    height = max(y + h for _, y, _, h in extent) + 0.4
    fig, ax = plt.subplots(figsize=(width, height))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")
    ax.text(0.4, 0.3, title, fontsize=11, weight="bold", va="center")
    x = 0.4
    for label, fill in legend:
        ax.add_patch(Rectangle((x, 0.52), 0.18, 0.14, fc=fill, ec="#37474f", lw=0.6))
        ax.text(x + 0.25, 0.59, label, fontsize=9, va="center")
        x += 0.25 + len(label) * 0.075 + 0.35
    ax.text(x + 0.2, 0.59, note, fontsize=9, va="center", color="#52606d")
    for label, (gx, gy, gw, gh) in sorted(frames.items()):
        ax.add_patch(Rectangle((gx, gy), gw, gh, fc="none", ec="#90a4ae", lw=1.0, zorder=0))
        ax.text(
            gx + gw - 0.15,
            gy + 0.2,
            label,
            fontsize=10,
            weight="bold",
            ha="right",
            va="center",
            color="#37474f",
        )
    ends = Counter(end for _, _, _, end in lines)
    for line in lines:
        shared = ends[line[3]] > 1
        segments = markers(boxes, line, shared)
        for i, ((x0, y0), (x1, y1)) in enumerate(segments):
            if i < len(segments) - 4:  # the line itself, behind the boxes
                ax.plot([x0, x1], [y0, y1], lw=line_width, color=line_colour, zorder=1)
            else:  # the three prongs and the bar
                ink = marker_colour or line_colour
                ax.plot([x0, x1], [y0, y1], lw=0.9, color=ink, zorder=2.5)
    for name, (bx, by, bw, bh) in sorted(boxes.items()):
        ax.add_patch(Rectangle((bx, by), bw, bh, fc=colour[name], ec="#37474f", lw=0.8, zorder=2))
        for i, line in enumerate(box_lines(tables[name])):
            weight = "bold" if i == 0 else "normal"
            ax.text(
                bx + PAD, by + PAD + i * LINE_H, line, va="top", weight=weight, zorder=3, **FONT
            )
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    """Read the spec and write both pictures."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--schema", type=Path, default=ROOT / "spec" / "schema.yml")
    ap.add_argument("--out", type=Path, default=ROOT / "deliverables")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tables = load_tables(args.schema)
    areas = [(label, fill) for label, fill in AREAS.values()]
    draw(
        tables,
        core_layout(tables),
        "Core tables",
        areas,
        args.out / "erd_core.png",
        groups=core_groups(),
    )
    draw(
        tables,
        marts_layout(tables),
        "Star schema",
        [("Fact", FACT), ("Dimension", DIM)],
        args.out / "erd_marts.png",
        line_colour=MARTS_LINE,
        line_width=0.5,
        marker_colour="#607d8b",
        note="crow's foot: many rows  ·  bar: one row  ·  links between dimensions: docs/erd.md",
    )


if __name__ == "__main__":
    main()
