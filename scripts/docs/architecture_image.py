"""Draw docs/architecture.png: the system design (P6-T5, #150).

A tiered architecture that reads left to right: sources, ingestion, the warehouse, the semantic
layer, serving, consumers, users. After the warehouse, two lanes: business intelligence on top
(the Tableau extract and dashboards), the AI agent below (the certified semantic layer, the MCP
server, the agent). The layer is built from the warehouse's metadata, the spec's glossary and
Tableau's workbook, and the data owner certifies it.
Each component shows its name and technology only, and every arrow is labelled. Grey is built
once; pink is one question at run time. The layout is fixed in this file and everything is drawn
in a fixed order, so two runs write identical bytes. Run it with `make architecture-image`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
W, H = 16.0, 8.4
INK, MUTED, BUILD, ASK = "#1f2933", "#616e7c", "#7b8794", "#b83265"
STYLE = {  # fill, edge
    "source": ("#eef2f6", "#52606d"),
    "snowflake": ("#e3f2fd", "#1e6fb8"),
    "tableau": ("#fff3e0", "#c56a12"),
    "semantic": ("#f3e5f5", "#7b3fa0"),
    "machine": ("#fce4ec", "#b83265"),
}
# The tiers, left to right: (header, centre x)
TIERS = [
    ("SOURCES", 1.2),
    ("INGESTION", 3.15),
    ("WAREHOUSE", 6.4),
    ("SEMANTIC LAYER", 9.8),
    ("SERVING", 11.8),
    ("CONSUMERS", 13.8),
    ("USERS", 15.35),
]
BI, CORE, AI = 6.0, 4.1, 2.4  # the rows' centre lines: BI lane, the main flow, the AI lane


def boundary(ax, x, y, w, h, kind, name) -> None:
    fill, edge = STYLE[kind]
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.15",
            fc=fill,
            ec=edge,
            lw=1.2,
            ls=(0, (5, 3)),
            zorder=1,
        )
    )
    ax.text(x + 0.12, y + h - 0.1, name, fontsize=9.5, weight="bold", color=edge, va="top")


def box(ax, cx, cy, w, h, kind, name, tech, size=10.5) -> tuple[float, float, float, float]:
    _, edge = STYLE[kind]
    x, y = cx - w / 2, cy - h / 2
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.1",
            fc="white",
            ec=edge,
            lw=1.6,
            zorder=3,
        )
    )
    if tech:
        extra = name.count("\n")  # a name on two lines moves apart from its technology
        ax.text(
            cx,
            cy + 0.14 + 0.07 * extra,
            name,
            fontsize=size,
            weight="bold",
            color=INK,
            ha="center",
            va="center",
            zorder=4,
        )
        ax.text(
            cx,
            cy - 0.19 - 0.07 * extra,
            tech,
            fontsize=8.5,
            color=MUTED,
            ha="center",
            va="center",
            zorder=4,
        )
    else:
        ax.text(
            cx,
            cy,
            name,
            fontsize=size,
            weight="bold",
            color=INK,
            ha="center",
            va="center",
            zorder=4,
            family="DejaVu Sans Mono",
        )
    return x, y, w, h


def actor(ax, cx, cy, name) -> None:
    """A person: a head and shoulders, the role under it."""
    ax.add_patch(Circle((cx, cy + 0.3), 0.18, fc="white", ec=INK, lw=1.5, zorder=3))
    ax.add_patch(
        FancyBboxPatch(
            (cx - 0.3, cy - 0.28),
            0.6,
            0.34,
            boxstyle="round,pad=0.02,rounding_size=0.16",
            fc="white",
            ec=INK,
            lw=1.5,
            zorder=3,
        )
    )
    ax.text(cx, cy - 0.5, name, fontsize=10, weight="bold", color=INK, ha="center", va="center")


def arrow(ax, points, text="", color=BUILD, at=None, dy=0.17, both=False) -> None:
    """An arrow along a path of points (an elbow when there are three or more)."""
    if len(points) > 2:
        xs, ys = zip(*points[:-1], strict=True)
        ax.plot(
            [*xs, points[-1][0]],
            [*ys, points[-1][1]],
            color=color,
            lw=1.6,
            zorder=2,
            solid_capstyle="round",
        )
        start = points[-2]
    else:
        start = points[0]
    ax.add_patch(
        FancyArrowPatch(
            start,
            points[-1],
            arrowstyle="<|-|>" if both else "-|>",
            mutation_scale=14,
            lw=1.6,
            color=color,
            zorder=2,
            shrinkA=0 if len(points) > 2 else 2,
            shrinkB=2,
        )
    )
    if text:
        a, b = (points[0], points[1]) if at is None else at
        ax.text(
            (a[0] + b[0]) / 2,
            (a[1] + b[1]) / 2 + dy,
            text,
            fontsize=8.8,
            color=color,
            ha="center",
            va="center",
            zorder=5,
            bbox={"fc": "white", "ec": "none", "pad": 1.0},
        )


def draw(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.text(0.4, 7.95, "System design", fontsize=17, weight="bold", color=INK)
    for name, x in TIERS:
        ax.text(x, 7.3, name, fontsize=8.5, weight="bold", color=MUTED, ha="center", va="center")
        half = 0.5 if name == "USERS" else 0.75
        ax.plot([x - half, x + half], [7.12, 7.12], color="#d9e2ec", lw=1.2)

    # The main flow: sources, ingestion, the warehouse.
    src = box(ax, 1.2, CORE, 1.6, 1.0, "source", "HR systems", "5, simulated")
    box(ax, 3.15, CORE, 1.5, 1.0, "source", "Loader", "Python")
    boundary(ax, 4.3, 3.3, 4.2, 1.75, "snowflake", "Snowflake")
    layers = [
        box(ax, x, CORE - 0.12, 0.85, 0.72, "snowflake", name, "")
        for x, name in ((4.92, "raw_"), (5.95, "stg_"), (6.98, "core_"), (8.01, "mart_"))
    ]
    arrow(ax, [(2.0, CORE), (2.4, CORE)], "CSV", dy=0.2)
    arrow(ax, [(3.9, CORE), (4.5, CORE - 0.12)], "COPY", dy=0.25)
    for a, b in zip(layers, layers[1:], strict=False):
        arrow(ax, [(a[0] + a[2], CORE - 0.12), (b[0], CORE - 0.12)])
    ax.text(6.4, 3.47, "dbt", fontsize=8.8, color=BUILD, ha="center", va="center")

    # The BI lane: the extract and the dashboards, in Tableau Cloud.
    boundary(ax, 10.85, 5.25, 3.9, 1.5, "tableau", "Tableau Cloud")
    extract = box(ax, 11.8, BI - 0.1, 1.55, 0.9, "tableau", "Extract", "5 marts")
    dash = box(ax, 13.8, BI - 0.1, 1.55, 0.9, "tableau", "Dashboards", "2")
    mx = layers[3][0] + layers[3][2] / 2
    arrow(
        ax,
        [(mx, layers[3][1] + layers[3][3]), (mx, BI - 0.1), (extract[0], BI - 0.1)],
        "extract",
        at=((mx, BI - 0.1), (extract[0], BI - 0.1)),
    )
    arrow(ax, [(extract[0] + extract[2], BI - 0.1), (dash[0], BI - 0.1)])

    # The AI lane: the certified layer, the MCP server and the agent.
    boundary(ax, 10.85, 1.6, 3.9, 1.5, "machine", "User's machine")
    layer = box(
        ax,
        9.8,
        AI - 0.1,
        1.6,
        1.05,
        "semantic",
        "Semantic layer\n(certified)",
        "31 metrics, YAML",
        size=10,
    )
    server = box(ax, 11.8, AI - 0.1, 1.55, 0.9, "machine", "MCP server", "guardrails")
    agent = box(ax, 13.8, AI - 0.1, 1.55, 0.9, "machine", "AI agent", "any MCP client")
    arrow(
        ax,
        [(mx - 0.2, layers[3][1]), (mx - 0.2, AI + 0.15), (layer[0], AI + 0.15)],
        "metadata, manifest",
        at=((mx - 0.2, AI + 0.15), (layer[0] - 0.4, AI + 0.15)),
    )
    arrow(ax, [(layer[0] + layer[2], AI - 0.1), (server[0], AI - 0.1)], "metrics")
    # Tableau's workbook is an input to the layer too: its fields and calculated fields.
    arrow(ax, [(11.25, 5.25), (10.3, layer[1] + layer[3])], "workbook", dy=0.0)
    arrow(
        ax, [(agent[0], AI - 0.1), (server[0] + server[2], AI - 0.1)], "MCP", color=ASK, both=True
    )
    sx = server[0] + server[2] - 0.15
    arrow(
        ax,
        [(sx, server[1] + server[3]), (sx, 3.05), (mx + 0.2, 3.05), (mx + 0.2, layers[3][1])],
        "SQL, read-only",
        color=ASK,
        at=((sx, 3.05), (sx - 1.6, 3.05)),
    )

    # The spec feeds the flow; the data owner certifies the layer.
    spec = box(ax, 1.2, AI - 0.1, 1.6, 0.95, "source", "Spec", "YAML")
    arrow(ax, [(1.2, spec[1] + spec[3]), (1.2, src[1])], "defines", dy=0.0)
    arrow(ax, [(spec[0] + spec[2], AI - 0.35), (layer[0], AI - 0.35)], "glossary")
    actor(ax, 9.8, 0.75, "Data owner")
    arrow(ax, [(9.8, 1.13), (9.8, layer[1])], "certifies", dy=0.0)

    # Users.
    actor(ax, 15.35, CORE, "HR user")
    arrow(
        ax,
        [(15.35, CORE + 0.55), (15.35, BI - 0.1), (dash[0] + dash[2], BI - 0.1)],
        "views",
        color=ASK,
        at=((15.35, CORE + 0.55), (15.35, BI - 0.1)),
        dy=0.0,
    )
    arrow(
        ax,
        [(15.35, CORE - 0.75), (15.35, AI - 0.1), (agent[0] + agent[2], AI - 0.1)],
        "asks",
        color=ASK,
        at=((15.35, CORE - 0.75), (15.35, AI - 0.1)),
        dy=0.0,
    )

    # Key.
    for x, color, text in ((0.45, BUILD, "built once"), (2.35, ASK, "a question, at run time")):
        ax.add_patch(
            FancyArrowPatch(
                (x, 0.3), (x + 0.5, 0.3), arrowstyle="-|>", mutation_scale=12, lw=1.6, color=color
            )
        )
        ax.text(x + 0.6, 0.3, text, fontsize=9, color=INK, va="center")
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "docs")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    draw(args.out / "architecture.png")


if __name__ == "__main__":
    main()
