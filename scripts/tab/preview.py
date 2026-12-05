"""Draws a preview of each dashboard from `tableau/layout.yml` (ADR-015, P4-T3 step 1).

`make tableau-preview` writes `tableau/layout/<sketch>.svg`. Each zone of the layout is a labelled
box at its exact position and size. Titles, headlines, tile names and control names come from
`tableau/workbook.yml`; tile values are the state `all` values of the guide's "Check your work"
table (`tableau/guide/5-publish-and-check.md`); site colours come from
`tableau/sketches/palette.yml`; each chart's kind comes from its sketch YAML. The shapes inside the
charts are illustrative only.

The output is plain SVG: no script, no font file, no link. The same inputs give the same bytes.
Nothing here reads a credential or talks to a server.
"""

from __future__ import annotations

import datetime as dt
import math
import re
import sys
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape, quoteattr

import yaml

ROOT = Path(__file__).resolve().parents[2]
LAYOUT = ROOT / "tableau" / "layout.yml"
WORKBOOK = ROOT / "tableau" / "workbook.yml"
SKETCHES = ROOT / "tableau" / "sketches"
GUIDE = ROOT / "tableau" / "guide" / "5-publish-and-check.md"
OUT = ROOT / "tableau" / "layout"

SITE_FIELD = "mart_dim_department.site_id"
CONTROL_NAMES = {SITE_FIELD: "Site", "mart_dim_department.department_id": "Department"}
SITE_NAMES = {
    "head_office": "Head office",
    "north": "North",
    "south": "South",
    "support": "Support",
}
KIND_NAMES = {
    "line": "line chart",
    "heatmap": "heatmap",
    "bar": "bar chart",
    "highlight_table": "highlight table",
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
DATA_AS_OF = "Data as of 30 November 2026"  # the date the gate's checklist expects (P4.md, G8)

INK, MUTED, LINE, TILE = "#1F2933", "#616E7C", "#E4E7EB", "#F5F7FA"
BAR = "#7B8794"
FONT = "Helvetica, Arial, sans-serif"
SHADES = ["#EEF1F4", "#BCC4CC", "#8996A4", "#56687B", "#243B53"]  # the wireframes' colour scale
MATRIX_SHADES = [  # the risk matrix wireframe's cells, streak 0, 1-5, 6+ by promotion gap
    ["#D8DDE2", "#D1D7DD", "#C6CDD4"],
    ["#CFD5DB", "#C2C9D1", "#ABB5BF"],
    ["#B9C1C9", "#9AA5B1", "#263D55"],
]


# ------------------------------------------------------------------------------------- text


def text_width(text: str, size: float, bold: bool) -> float:
    """A rough width in pixels. Helvetica averages about half its size per character."""
    return len(text) * size * (0.57 if bold else 0.52)


def fit_lines(text: str, width: float, size: float, bold: bool, max_lines: int) -> list[str]:
    """Wraps `text` to `width`. Raises ValueError if it needs more than `max_lines` lines."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if current and text_width(trial, size, bold) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    lines.append(current)
    if len(lines) > max_lines or any(text_width(line, size, bold) > width for line in lines):
        raise ValueError(f"text does not fit {width:.0f}px in {max_lines} line(s): {text!r}")
    return lines


def shrink(text: str, width: float, size: float, bold: bool, smallest: float = 16) -> float:
    """The largest size, from `size` down to `smallest`, at which `text` fits on one line."""
    while size > smallest and text_width(text, size, bold) > width:
        size -= 1
    return size


def n(value: float) -> str:
    out = f"{value:.1f}"
    return out[:-2] if out.endswith(".0") else out


def label(
    x: float,
    y: float,
    text: str,
    size: float = 12,
    fill: str = INK,
    bold: bool = False,
    anchor: str = "start",
) -> str:
    weight = ' font-weight="bold"' if bold else ""
    return (
        f'<text x="{n(x)}" y="{n(y)}" font-size="{n(size)}" fill="{fill}"{weight} '
        f'text-anchor="{anchor}">{escape(text)}</text>'
    )


def wrapped(
    x: float, y: float, width: float, text: str, size: float, fill: str, max_lines: int, bold=False
) -> tuple[list[str], float]:
    """Wrapped text from baseline `y`. Returns the elements and the baseline below the last line."""
    out = []
    for line in fit_lines(text, width, size, bold, max_lines):
        out.append(label(x, y, line, size, fill, bold))
        y += size + 2
    return out, y


# ------------------------------------------------------------------------------------- inputs


def load(path: Path) -> Any:
    return yaml.safe_load(path.read_text())


def guide_values() -> dict[str, str]:
    """Worksheet name to its state `all` value, from the guide's "Check your work" table."""
    values: dict[str, str] = {}
    pattern = re.compile(r"^\|\s*`(\w+)`\s*\|[^|]*\|\s*([^|]+?)\s*\|\s*[^|]+?\s*\|\s*$")
    for line in GUIDE.read_text().splitlines():
        match = pattern.match(line)
        if match:
            values[match.group(1)] = match.group(2)
    return values


def sketch_kinds(stem: str) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Each sketch id's mark kind ('tile' for a KPI tile), and the risk matrix's bands."""
    sketch = load(SKETCHES / f"{stem}.yml")
    kinds = {tile["id"]: "tile" for tile in sketch.get("kpi_tiles", [])}
    charts = [sketch["main_chart"], *sketch.get("supporting_charts", [])]
    kinds.update({chart["id"]: chart["kind"] for chart in charts})
    bands: dict[str, list[str]] = {}
    for chart in charts:
        bands.update(chart.get("bands", {}))
    return kinds, bands


def month_label(value: Any) -> str:
    date = value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))
    return f"{MONTHS[date.month - 1]} {date.year}"


class Context:
    """Everything one dashboard's preview reads."""

    def __init__(self, stem: str) -> None:
        layout = load(LAYOUT)
        spec = load(WORKBOOK)
        if layout.get("version") != 1:
            raise ValueError("tableau/layout.yml must be format version 1")
        self.stem = stem
        self.board = layout["dashboards"][stem]
        self.look = (layout.get("look") or {}).get("worksheets") or {}
        self.dashboard = next(d for d in spec["workbook"]["dashboards"] if d["sketch"] == stem)
        self.sheets = {s["name"]: s for s in spec["workbook"]["worksheets"]}
        self.params = {p["name"]: p for p in spec["workbook"]["parameters"]}
        self.sites = list(load(SKETCHES / "palette.yml")["sites"].items())
        self.kinds, self.bands = sketch_kinds(stem)
        self.values = guide_values()
        low, high = self.params["date_from"]["min"], self.params["date_from"]["max"]
        self.axis = (_date(low), _date(high))

    def kind(self, sheet: dict[str, Any]) -> str:
        # a worksheet the sketch draws as its own chart (the weekly absence chart) takes that kind
        kind = self.kinds.get(sheet["name"]) or self.kinds.get(sheet["sketch"] or "", "text")
        if kind == "tile" and sheet["dimensions"]:
            return "sparkline"
        return kind

    def site_colours(self, sheet: dict[str, Any]) -> list[tuple[str, str]]:
        """The sites a site-coloured chart draws, in palette order, after its chart filter."""
        allowed = None
        for field, values in sheet["chart_filters"].items():
            if field.endswith("site_id"):
                allowed = values
        return [(s, c) for s, c in self.sites if allowed is None or s in allowed]


def _date(value: Any) -> dt.date:
    return value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))


# ------------------------------------------------------------------------------------- shapes


def series(index: int, points: int, plot: tuple[float, float, float, float]) -> str:
    """A smooth, repeatable line for the `index`-th series, as polyline points."""
    left, top, width, height = plot
    out = []
    for i in range(points):
        t = i / (points - 1)
        wave = math.sin(2 * math.pi * (3.5 * t + 0.21 * index)) * 0.12
        level = 0.35 + 0.17 * index + wave + 0.05 * math.sin(2 * math.pi * 11 * t + index)
        out.append(f"{n(left + t * width)},{n(top + height * (1 - level))}")
    return " ".join(out)


def year_ticks(ctx: Context, plot: tuple[float, float, float, float], baseline: float) -> list[str]:
    start, end = ctx.axis
    left, _, width, _ = plot
    out = []
    for year in range(start.year, end.year + 1):
        t = (dt.date(year, 1, 1) - start).days / (end - start).days
        out.append(label(left + t * width, baseline, str(year), 10, MUTED))
    return out


def line_chart(ctx: Context, sheet: dict[str, Any], w: float, h: float) -> list[str]:
    plot = (16.0, 56.0, w - 32.0, h - 56.0 - 28.0)
    left, top, width, height = plot
    out = [
        f'<line x1="{n(left)}" y1="{n(top + height)}" x2="{n(left + width)}" '
        f'y2="{n(top + height)}" stroke="{LINE}"/>'
    ]
    for k in (1, 2, 3):
        y = top + height * k / 4
        out.append(
            f'<line x1="{n(left)}" y1="{n(y)}" x2="{n(left + width)}" y2="{n(y)}" '
            'stroke="#F0F2F5"/>'
        )
    colours = ctx.site_colours(sheet) if sheet["colour"] else [("all", INK)]
    for i, (_, colour) in enumerate(colours):
        out.append(
            f'<polyline points="{series(i, 48, plot)}" fill="none" stroke="{colour}" '
            'stroke-width="2" stroke-linejoin="round"/>'
        )
    start, end = ctx.axis
    for k, marker in enumerate(sheet["event_markers"]):
        t = (_date(marker["date"]) - start).days / (end - start).days
        x = left + t * width
        out.append(
            f'<line x1="{n(x)}" y1="{n(top)}" x2="{n(x)}" y2="{n(top + height)}" stroke="{MUTED}" '
            'stroke-width="1" stroke-dasharray="3 3"/>'
        )
        y = top + 10 + 12 * (k % 3)
        if x + 4 + text_width(marker["label"], 9, False) <= left + width:
            out.append(label(x + 4, y, marker["label"], 9, INK))
        else:
            out.append(label(x - 4, y, marker["label"], 9, INK, anchor="end"))
    return out + year_ticks(ctx, plot, h - 12)


def heatmap(ctx: Context, sheet: dict[str, Any], w: float, h: float) -> list[str]:
    rows, cols = 8, 24
    left, top = 16.0, 52.0
    cw, ch = (w - 32.0) / cols, (h - top - 28.0) / rows
    out = []
    for r in range(rows):
        for c in range(cols):
            heat = 0.08 + 0.1 * ((r * 7 + c * 3) % 4) / 3  # a faint pattern
            if r in (5, 6) and 8 <= c <= 14:  # one hot spot, as in the wireframe
                heat += 0.8 - 0.1 * abs(c - 11)
            shade = SHADES[min(4, int(heat * 5))]
            out.append(
                f'<rect x="{n(left + c * cw)}" y="{n(top + r * ch)}" width="{n(cw - 1)}" '
                f'height="{n(ch - 1)}" fill="{shade}"/>'
            )
    return out + year_ticks(ctx, (left, top, w - 32.0, 0), h - 12)


def bar_chart(ctx: Context, sheet: dict[str, Any], w: float, h: float) -> list[str]:
    out = []
    gap = (h - 52.0 - 14.0) / 5
    for i, share in enumerate((0.92, 0.5, 0.38, 0.3, 0.22)):
        y = 52.0 + i * gap
        out.append(label(16, y + 13, f"Manager {i + 1}", 11, MUTED))
        out.append(
            f'<rect x="100" y="{n(y)}" width="{n((w - 120) * share)}" height="{n(gap - 8)}" '
            f'rx="3" fill="{BAR}"/>'
        )
    return out


def matrix(ctx: Context, sheet: dict[str, Any], w: float, h: float) -> list[str]:
    rows = ctx.bands["current_overtime_streak_weeks"]
    cols = ctx.bands["months_since_last_promotion"]
    left, top = 16.0 + 56.0, 96.0
    cw, ch = (w - 32.0 - 56.0) / 3, (h - top - 20.0) / 3
    out = [label(left + 3 * cw / 2, 68, "Months since promotion", 11, MUTED, anchor="middle")]
    out.append(
        f'<text x="26" y="{n(top + 3 * ch / 2)}" font-size="11" fill="{MUTED}" '
        'text-anchor="middle" '
        f'transform="rotate(-90 26 {n(top + 3 * ch / 2)})">Overtime streak (weeks)</text>'
    )
    for c, name in enumerate(cols):
        out.append(label(left + c * cw + cw / 2, top - 6, name, 11, INK, anchor="middle"))
    for r, name in enumerate(rows):
        out.append(label(left - 8, top + r * ch + ch / 2 + 4, name, 11, INK, anchor="end"))
        for c in range(3):
            out.append(
                f'<rect x="{n(left + c * cw + 2)}" y="{n(top + r * ch + 2)}" width="{n(cw - 4)}" '
                f'height="{n(ch - 4)}" rx="4" fill="{MATRIX_SHADES[r][c]}"/>'
            )
    return out


def sparkline_shape(w: float, h: float, top: float) -> list[str]:
    plot = (8.0, top, w - 20.0, h - top - 8.0)
    pts = series(0, 24, plot)
    last = pts.split()[-1].split(",")
    return [
        f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="1.5" '
        'stroke-linejoin="round"/>',
        f'<circle cx="{last[0]}" cy="{last[1]}" r="2.5" fill="{INK}"/>',
    ]


# ------------------------------------------------------------------------------------- zones


def draw_tile(ctx: Context, name: str, w: float, h: float) -> list[str]:
    sheet = ctx.sheets[name]
    out = [f'<rect width="{n(w)}" height="{n(h)}" rx="8" fill="{TILE}"/>']
    lines, _ = wrapped(12, 22, w - 24, sheet["title"], 12, MUTED, 2)
    value = ctx.values.get(name, "n/a")
    size = shrink(value, w - 24, 28, True)
    return out + lines + [label(12, h - 12, value, size, INK, True)]


def draw_chart(ctx: Context, name: str, w: float, h: float) -> list[str]:
    sheet = ctx.sheets[name]
    kind = ctx.kind(sheet)
    if kind == "sparkline":
        out = [f'<rect width="{n(w)}" height="{n(h)}" rx="8" fill="{TILE}"/>']
        lines, y = wrapped(8, 14, w - 16, sheet["title"], 9, MUTED, 2)
        out += lines + [label(8, y, "sparkline", 9, MUTED)]
        return out + sparkline_shape(w, h, y + 6)
    out = [f'<rect width="{n(w)}" height="{n(h)}" rx="8" fill="#FFFFFF" stroke="{LINE}"/>']
    # A title that doesn't fit one line wraps to a second, and the chart moves down under it.
    title, y = wrapped(16, 26, w - 32, sheet["title"], 14, INK, 2, True)
    extra = y - 42
    out += title
    out.append(label(16, 42 + extra, KIND_NAMES[kind], 10, MUTED))
    shapes = {"line": line_chart, "heatmap": heatmap, "bar": bar_chart, "highlight_table": matrix}
    drawn = shapes[kind](ctx, sheet, w, h - extra)
    if not extra:
        return out + drawn
    return out + [f'<g transform="translate(0 {n(extra)})">', *drawn, "</g>"]


def draw_control(ctx: Context, item: str, w: float, h: float) -> list[str]:
    if item in ctx.params:
        param = ctx.params[item]
        title, value = param["title"], month_label(param["default"])
    else:
        title, value = CONTROL_NAMES[item], "All"
    return [
        f'<rect width="{n(w)}" height="{n(h)}" rx="8" fill="#FFFFFF" stroke="#9AA5B1"/>',
        label(10, 14, title, 10, MUTED),
        label(10, 29, f"{value}  ▾", 12, INK),
    ]


def draw_legend(ctx: Context, item: str, w: float, h: float) -> list[str]:
    sheet = ctx.sheets[item.split(":", 1)[1]]
    out = [
        f'<rect width="{n(w)}" height="{n(h)}" rx="6" fill="#FFFFFF" stroke="{LINE}" '
        'stroke-dasharray="3 3"/>'
    ]
    mid = h / 2 + 4
    if sheet["colour"] == SITE_FIELD:  # the site colour legend: one dot and name per site
        x = 12.0
        for site, colour in ctx.sites:
            name = fit_lines(SITE_NAMES[site], w, 12, False, 1)[0]
            out.append(f'<circle cx="{n(x + 5)}" cy="{n(h / 2)}" r="5" fill="{colour}"/>')
            out.append(label(x + 16, mid, name, 12, INK))
            x += 16 + text_width(name, 12, False) + 16
        if x - 16 > w:
            raise ValueError(f"the site legend does not fit {w:.0f}px")
        return out
    # A colour scale legend: its title (the look's legend title, as Tableau shows it), then Less
    # to More.
    words = (ctx.look.get(sheet["name"]) or {}).get("legend_title") or sheet["title"]
    caption = fit_lines(words, w - 170, 10, False, 1)[0]
    out.append(label(10, mid - 1, caption, 10, MUTED))
    x = w - 16 - 5 * 16 - 8 - 24
    out.append(label(x, mid - 1, "Less", 10, MUTED, anchor="end"))
    for i, shade in enumerate(SHADES):
        out.append(
            f'<rect x="{n(x + 6 + i * 16)}" y="{n(h / 2 - 5)}" width="16" height="10" '
            f'fill="{shade}"/>'
        )
    out.append(label(x + 6 + 5 * 16 + 4, mid - 1, "More", 10, MUTED))
    return out


def draw_zone(ctx: Context, zone: dict[str, Any]) -> list[str]:
    item, w, h = zone["item"], zone["w"], zone["h"]
    if item == "title":
        size = 22
        return [
            label(0, h - 8, fit_lines(ctx.dashboard["title"], w, size, True, 1)[0], size, INK, True)
        ]
    if item == "headline":
        return [
            label(0, h - 6, fit_lines(ctx.dashboard["headline"], w, 14, False, 1)[0], 14, MUTED)
        ]
    if item == "data_as_of":
        return [
            label(w, h - 8, fit_lines(DATA_AS_OF, w - 4, 11, False, 1)[0], 11, MUTED, anchor="end")
        ]
    if item.startswith("legend:"):
        return draw_legend(ctx, item, w, h)
    if item in ctx.params or item in CONTROL_NAMES:
        return draw_control(ctx, item, w, h)
    if ctx.kind(ctx.sheets[item]) == "tile":
        return draw_tile(ctx, item, w, h)
    return draw_chart(ctx, item, w, h)


def render(stem: str) -> str:
    """The preview of one dashboard, as SVG text."""
    ctx = Context(stem)
    size = ctx.board["size"]
    width, height = size["width"], size["height"]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
        f'height="{height}" font-family="{FONT}" role="img">',
        f"<title>Layout preview: {escape(ctx.dashboard['name'])}</title>",
        f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
    ]
    for zone in ctx.board["zones"]:
        out.append(
            f"<g data-item={quoteattr(zone['item'])} "
            f'transform="translate({zone["x"]} {zone["y"]})">'
        )
        out.append(f"<title>{escape(zone['item'])}</title>")
        out += draw_zone(ctx, zone)
        out.append("</g>")
    note = (
        f"Layout preview from tableau/layout.yml, {width} x {height} px. "
        "Shapes and values are illustrative."
    )
    out.append(label(24, height - 8, note, 10, MUTED))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    del argv
    stems = list(load(LAYOUT)["dashboards"])
    OUT.mkdir(parents=True, exist_ok=True)
    for stem in stems:
        path = OUT / f"{stem}.svg"
        path.write_text(render(stem))
        print(f"wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
