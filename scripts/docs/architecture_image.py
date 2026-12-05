"""Draw docs/architecture.png: the system design, end to end (P6-T5, ADR-018).

Two rows. The top row is the data path, from the spec to the two dashboards. The bottom row is the
semantic layer system and the agent, from the builder to the person asking. A band at the foot lists
the checks across both. The layout is fixed in this file and everything is drawn in a fixed order,
so two runs write identical bytes. It names no account and no site, only the database and schema
the assignment gives. Run it with `make architecture-image`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
W, H = 16.0, 10.0
INK, MUTED, LINE = "#1f2933", "#52606d", "#7b8794"
AREAS = {  # fill, edge
    "data": ("#e3f2fd", "#1e6fb8"),
    "warehouse": ("#e8f5e9", "#2e7d32"),
    "bi": ("#fff3e0", "#c56a12"),
    "semantic": ("#f3e5f5", "#7b3fa0"),
    "agent": ("#fce4ec", "#b83265"),
    "checks": ("#eceff1", "#52606d"),
}
TOP, MID = 6.0, 2.55  # the bottom edge of each row's boxes
# name: (x, y, w, h, area, title, lines); x, y is the bottom-left corner, in inches
BOXES = {
    "spec": (
        0.4,
        TOP,
        2.3,
        2.3,
        "data",
        "Spec  (spec/)",
        [
            "schema.yml: every table,",
            "column, key, comment",
            "scenario.yml: the story",
            "glossary.yml: 23 metrics",
        ],
    ),
    "generator": (
        3.0,
        TOP,
        2.0,
        2.3,
        "data",
        "Generator",
        ["packages/hr_datagen", "simulates Parcelo", "day by day", "from one seed"],
    ),
    "files": (
        5.3,
        TOP,
        1.9,
        2.3,
        "data",
        "Source files",
        ["5 source systems", "14 CSV files", "byte-identical", "for one seed"],
    ),
    "raw": (8.55, TOP + 1.65, 3.0, 0.5, "warehouse", "raw_   14 tables, as delivered", []),
    "stg": (8.55, TOP + 1.1, 3.0, 0.5, "warehouse", "stg_   14 views, typed, flagged", []),
    "core": (8.55, TOP + 0.55, 3.0, 0.5, "warehouse", "core_  14 tables, effective-dated", []),
    "mart": (8.55, TOP, 3.0, 0.5, "warehouse", "mart_  5 facts, 8 dims (star)", []),
    "dashboards": (
        12.35,
        TOP + 1.3,
        3.3,
        1.0,
        "bi",
        "Two dashboards",
        ["attendance; retention and turnover"],
    ),
    "extract": (12.35, TOP, 3.3, 1.0, "bi", "Published extract", ['"Parcelo HR marts": 5 marts']),
    "builder": (
        0.4,
        MID,
        2.3,
        1.75,
        "semantic",
        "Builder",
        ["fixed rules, no LLM", "drafts every metric", "and dimension"],
    ),
    "review": (
        3.1,
        MID,
        2.2,
        1.75,
        "semantic",
        "Draft and review",
        ["hr.semantic.yml", "review.md: flags", "corrections.yml"],
    ),
    "certify": (
        5.7,
        MID,
        2.1,
        1.75,
        "semantic",
        "A person certifies",
        ["each metric, by hash", "in the terminal only"],
    ),
    "layer": (
        8.2,
        MID,
        2.0,
        1.75,
        "semantic",
        "Certified layer",
        ["31 metrics", "served only while", "its hash matches"],
    ),
    "server": (
        10.6,
        MID,
        2.25,
        1.75,
        "agent",
        "MCP server",
        ["compiler and guard", "4 tools, over stdio", "SQL with every answer"],
    ),
    "client": (
        13.25,
        MID,
        2.4,
        1.75,
        "agent",
        "Claude Code or Desktop",
        ["the person asks in", "plain English and gets", "the number and its SQL"],
    ),
}
GROUPS = [  # x, y, w, h, area, label, label's x offset from the left edge
    (
        8.35,
        TOP - 0.2,
        3.4,
        3.2,
        "warehouse",
        "Snowflake · dbt: 421 models and tests\nTEST_SANDBOX.ASSIGNMENT_ITAY",
        0.12,
    ),
    (12.15, TOP - 0.2, 3.7, 3.2, "bi", "Tableau Cloud", 0.12),
    (0.2, MID - 0.2, 10.2, 2.6, "semantic", "Semantic layer system · packages/semantic_mcp", 2.9),
    (10.4, MID - 0.2, 5.45, 2.6, "agent", "The agent", 2.95),
]
BUS_Y = 5.1  # the builder's inputs run along this line, between the rows


def right(name: str) -> tuple[float, float]:
    x, y, w, h, *_ = BOXES[name]
    return x + w, y + h / 2


def left(name: str) -> tuple[float, float]:
    x, y, w, h, *_ = BOXES[name]
    return x, y + h / 2


def arrow(ax, a, b, style: str = "-|>") -> None:
    ax.add_patch(
        FancyArrowPatch(
            a,
            b,
            arrowstyle=style,
            mutation_scale=13,
            lw=1.3,
            color=LINE,
            zorder=2,
            shrinkA=1,
            shrinkB=1,
        )
    )


def line(ax, points) -> None:
    xs, ys = zip(*points, strict=True)
    ax.plot(xs, ys, color=LINE, lw=1.3, zorder=2, solid_capstyle="round")


def label(ax, x, y, text: str, ha: str = "center") -> None:
    ax.text(
        x,
        y,
        text,
        fontsize=8.5,
        style="italic",
        color=MUTED,
        ha=ha,
        va="center",
        zorder=4,
        bbox={"fc": "white", "ec": "none", "pad": 1.2},
    )


def draw(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.text(0.4, 9.6, "Parcelo HR analytics: system design", fontsize=17, weight="bold", color=INK)
    ax.text(
        0.4,
        9.22,
        "From a seeded spec to a certified answer, with the SQL behind every number",
        fontsize=11,
        color=MUTED,
    )
    for x, y, w, h, area, text, dx in GROUPS:
        edge = AREAS[area][1]
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.02,rounding_size=0.15",
                fc="none",
                ec=edge,
                lw=1.0,
                ls=(0, (4, 3)),
                zorder=1,
            )
        )
        ax.text(
            x + dx,
            y + h - 0.1,
            text,
            fontsize=9,
            color=edge,
            weight="bold",
            va="top",
            linespacing=1.4,
        )
    # The data path.
    arrow(ax, right("spec"), left("generator"))
    arrow(ax, right("generator"), left("files"))
    fx = BOXES["files"][0] + BOXES["files"][2]
    ry = left("raw")[1]
    arrow(ax, (fx, ry), left("raw"))
    label(ax, (fx + 8.55) / 2, ry - 0.45, "stage +\nCOPY INTO")
    for upper, lower in (("raw", "stg"), ("stg", "core"), ("core", "mart")):
        ux, uy, uw, _, *_ = BOXES[upper]
        arrow(ax, (ux + uw - 0.25, uy), (ux + uw - 0.25, BOXES[lower][1] + BOXES[lower][3]))
    arrow(ax, right("mart"), left("extract"))
    label(ax, 11.95, TOP + 0.62, "5 marts")
    ex, ey, ew, eh, *_ = BOXES["extract"]
    arrow(ax, (ex + ew / 2, ey + eh), (ex + ew / 2, BOXES["dashboards"][1]))
    # The builder's inputs, along the bus between the rows.
    sx = BOXES["spec"][0] + 0.6
    arrow(ax, (sx, TOP), (sx, MID + 1.75))
    label(ax, sx + 0.05, 5.55, "glossary")
    wx = BOXES["raw"][0] + 0.7
    tx = BOXES["extract"][0] + 0.7
    line(ax, [(wx, TOP - 0.2), (wx, BUS_Y)])
    line(ax, [(tx, TOP - 0.2), (tx, BUS_Y), (1.9, BUS_Y)])
    arrow(ax, (1.9, BUS_Y), (1.9, MID + 1.75))
    label(ax, 5.6, BUS_Y, "warehouse metadata · dbt manifest · Tableau workbook")
    # The semantic layer and the agent.
    for a, b in (
        ("builder", "review"),
        ("review", "certify"),
        ("certify", "layer"),
        ("layer", "server"),
    ):
        arrow(ax, right(a), left(b))
    arrow(ax, right("server"), left("client"), "<|-|>")
    qx = BOXES["server"][0] + 0.55
    arrow(ax, (qx, MID + 1.75), (qx, TOP - 0.2))
    label(
        ax, qx + 0.1, 4.62, "one guarded SELECT on mart_,\nwith the user's own sign-in", ha="left"
    )
    # Boxes on top.
    for name in sorted(BOXES):
        x, y, w, h, area, title, lines = BOXES[name]
        fill, edge = AREAS[area]
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.02,rounding_size=0.1",
                fc=fill,
                ec=edge,
                lw=1.4,
                zorder=3,
            )
        )
        top = y + h / 2 if not lines else y + h - 0.16
        va = "center" if not lines else "top"
        weight = "normal" if not lines else "bold"
        ax.text(
            x + 0.14,
            top,
            title,
            fontsize=10.5 if lines else 9.5,
            weight=weight,
            color=INK,
            va=va,
            zorder=5,
            family="DejaVu Sans Mono" if not lines else None,
        )
        for i, text in enumerate(lines):
            ax.text(
                x + 0.14, y + h - 0.5 - i * 0.3, text, fontsize=9, color=INK, va="top", zorder=5
            )
    # The checks across it.
    fill, edge = AREAS["checks"]
    ax.add_patch(
        FancyBboxPatch(
            (0.4, 0.3),
            15.25,
            1.2,
            boxstyle="round,pad=0.02,rounding_size=0.1",
            fc=fill,
            ec=edge,
            lw=1.4,
            zorder=3,
        )
    )
    ax.text(
        0.55,
        1.28,
        "Checks across the system",
        fontsize=10.5,
        weight="bold",
        color=INK,
        va="top",
        zorder=5,
    )
    ax.text(
        0.55,
        0.78,
        "Gates G0 to G11 (make gate-pN, then hand checks; G12 by hand)  ·  CI on every PR "
        "(lint, tests, secret scan)  ·  dbt invariant tests (R1 to R5)  ·  Tableau parity "
        "at G8 (every view equals SQL)  ·  evals (63 questions)  ·  identifier scan",
        fontsize=9,
        color=INK,
        va="center",
        zorder=5,
    )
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
