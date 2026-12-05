"""Draw docs/architecture.png: the system design, end to end (P6-T5, #150).

Two lanes. BUILD is what the data team sets up once: the data platform (spec, generator,
Snowflake's four layers, the Tableau extract and dashboards) and the semantic layer, which the
data owner certifies before anyone asks. ASK is what happens at every question: the person asks
their MCP client, the server on their machine answers from the certified layer only, and the
answer comes back with its SQL. The layout is fixed in this file and everything is drawn in a
fixed order, so two runs write identical bytes. It names no account and no site, only the
database and schema the assignment gives. Run it with `make architecture-image`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
W, H = 16.0, 10.6
INK, MUTED, LINE, ASK = "#1f2933", "#52606d", "#7b8794", "#b83265"
PLATFORM = {  # fill, edge
    "repo": ("#eef2f6", "#52606d"),
    "snowflake": ("#e3f2fd", "#1e6fb8"),
    "tableau": ("#fff3e0", "#c56a12"),
    "semantic": ("#f3e5f5", "#7b3fa0"),
    "ask": ("#fce4ec", "#b83265"),
}
MONO = "DejaVu Sans Mono"


def rounded(ax, x, y, w, h, fill, edge, lw=1.3, ls="-", z=3, r=0.1) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle=f"round,pad=0.02,rounding_size={r}",
            fc=fill,
            ec=edge,
            lw=lw,
            ls=ls,
            zorder=z,
        )
    )


def card(ax, x, y, w, h, kind, title, lines=(), size=9.5) -> None:
    """A component: a title in bold and a few short lines under it."""
    fill, edge = PLATFORM[kind]
    rounded(ax, x, y, w, h, fill, edge)
    ax.text(
        x + 0.14, y + h - 0.14, title, fontsize=size, weight="bold", color=INK, va="top", zorder=5
    )
    for i, text in enumerate(lines):
        ax.text(
            x + 0.14, y + h - 0.48 - i * 0.27, text, fontsize=8.5, color=INK, va="top", zorder=5
        )


def layer(ax, x, y, w, h, name, text, second="") -> None:
    """One Snowflake layer: its prefix in monospace, then what it holds."""
    fill, edge = PLATFORM["snowflake"]
    rounded(ax, x, y, w, h, "white", edge, lw=1.2, z=4, r=0.06)
    mid = y + h / 2 + (0.12 if second else 0)
    ax.text(
        x + 0.12,
        mid,
        name,
        fontsize=9,
        family=MONO,
        weight="bold",
        color=INK,
        va="center",
        zorder=5,
    )
    ax.text(x + 0.82, mid, text, fontsize=8.5, color=INK, va="center", zorder=5)
    if second:
        ax.text(x + 0.82, mid - 0.27, second, fontsize=8.5, color=INK, va="center", zorder=5)


def container(ax, x, y, w, h, kind, label, sub="", bottom=False) -> None:
    """A platform boundary: a dashed outline with its name at the top left (or bottom left)."""
    fill, edge = PLATFORM[kind]
    rounded(ax, x, y, w, h, fill, edge, lw=1.1, ls=(0, (4, 3)), z=2, r=0.15)
    if bottom:
        ax.text(
            x + 0.14,
            y + 0.12,
            label,
            fontsize=9.5,
            weight="bold",
            color=edge,
            va="bottom",
            zorder=5,
        )
        return
    ax.text(
        x + 0.14, y + h - 0.12, label, fontsize=9.5, weight="bold", color=edge, va="top", zorder=5
    )
    if sub:
        ax.text(x + 0.14, y + h - 0.4, sub, fontsize=8, color=MUTED, va="top", zorder=5)


def arrow(ax, a, b, color=LINE, ls="-", style="-|>", lw=1.4) -> None:
    ax.add_patch(
        FancyArrowPatch(
            a,
            b,
            arrowstyle=style,
            mutation_scale=13,
            lw=lw,
            color=color,
            ls=ls,
            zorder=6,
            shrinkA=1,
            shrinkB=1,
        )
    )


def line(ax, points, color=LINE, ls="-") -> None:
    xs, ys = zip(*points, strict=True)
    ax.plot(xs, ys, color=color, lw=1.3, ls=ls, zorder=6, solid_capstyle="round")


def step(ax, x, y, n: int) -> None:
    """A numbered badge on the path of one question."""
    ax.add_patch(Circle((x, y), 0.17, fc=ASK, ec="white", lw=1.2, zorder=8))
    ax.text(
        x,
        y - 0.005,
        str(n),
        fontsize=8.5,
        weight="bold",
        color="white",
        ha="center",
        va="center",
        zorder=9,
    )


def note(ax, x, y, text, ha="left", color=MUTED) -> None:
    ax.text(
        x,
        y,
        text,
        fontsize=8.5,
        style="italic",
        color=color,
        ha=ha,
        va="center",
        zorder=7,
        bbox={"fc": "white", "ec": "none", "pad": 1.2},
        linespacing=1.35,
    )


def lane(ax, y, h, title, sub) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (0.3, y),
            W - 0.6,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.2",
            fc="#f8fafc",
            ec="#d9e2ec",
            lw=1.0,
            zorder=1,
        )
    )
    ax.text(0.5, y + h - 0.2, title, fontsize=11, weight="bold", color=INK, va="top", zorder=5)
    ax.text(
        0.5 + 0.13 * len(title) + 0.15,
        y + h - 0.23,
        sub,
        fontsize=9,
        color=MUTED,
        va="top",
        zorder=5,
    )


def draw(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.text(0.4, 10.2, "Parcelo HR analytics: system design", fontsize=17, weight="bold", color=INK)
    ax.text(
        0.4,
        9.83,
        "Built once by the data team; asked any time, by anyone, with the SQL behind every number",
        fontsize=11,
        color=MUTED,
    )

    # The two lanes.
    lane(ax, 5.3, 4.25, "BUILD", "once, by the data team")
    lane(ax, 1.2, 3.95, "ASK", "at every question, by any user")

    # BUILD: the data platform.
    card(
        ax,
        0.55,
        6.15,
        2.0,
        1.95,
        "repo",
        "Spec",
        [
            "spec/ in the repository",
            "every table and column",
            "the story and its facts",
            "the 23-metric glossary",
        ],
    )
    card(
        ax,
        2.85,
        6.15,
        2.05,
        1.95,
        "repo",
        "Data generator",
        ["simulates 5 HR source", "systems, day by day,", "from one seed", "14 CSV files"],
    )
    arrow(ax, (2.55, 7.1), (2.85, 7.1))

    container(ax, 5.2, 4.4, 3.8, 4.35, "snowflake", "Snowflake", "TEST_SANDBOX.ASSIGNMENT_ITAY")
    layer(ax, 5.4, 7.3, 3.4, 0.5, "raw_", "14 tables, as delivered")
    layer(ax, 5.4, 6.6, 3.4, 0.5, "stg_", "14 views, typed and flagged")
    layer(ax, 5.4, 5.9, 3.4, 0.5, "core_", "14 tables, effective-dated")
    layer(ax, 5.4, 4.6, 3.4, 0.85, "mart_", "star schema, read by", "the dashboards and the agent")
    for top, bottom in ((7.3, 7.1), (6.6, 6.4), (5.9, 5.45)):
        arrow(ax, (8.45, top), (8.45, bottom))
    note(ax, 5.45, 5.68, "dbt: 421 models and tests")
    arrow(ax, (4.9, 7.55), (5.4, 7.55))

    container(ax, 9.35, 5.6, 2.6, 3.15, "tableau", "Tableau Cloud")
    card(
        ax,
        9.5,
        7.05,
        2.3,
        1.1,
        "tableau",
        "Two dashboards",
        ["attendance; retention", "viewed in the browser"],
        size=9.3,
    )
    card(ax, 9.5, 5.8, 2.3, 0.95, "tableau", "One extract", ["of 5 marts"], size=9.3)
    arrow(ax, (10.65, 6.75), (10.65, 7.05))
    arrow(ax, (8.8, 5.15), (9.5, 6.2))

    # BUILD: the semantic layer.
    container(ax, 12.3, 5.6, 3.35, 3.15, "semantic", "Semantic layer")
    card(
        ax,
        12.45,
        7.45,
        3.05,
        0.72,
        "semantic",
        "1  Builder drafts",
        ["by fixed rules, no LLM"],
        size=9.3,
    )
    card(
        ax,
        12.45,
        6.55,
        3.05,
        0.72,
        "semantic",
        "2  Data owner certifies",
        ["each metric, once, by hash"],
        size=9.3,
    )
    card(ax, 12.45, 5.75, 3.05, 0.62, "semantic", "3  Certified layer: 31 metrics", [], size=9.3)
    arrow(ax, (13.97, 7.45), (13.97, 7.27))
    arrow(ax, (13.97, 6.55), (13.97, 6.37))

    # What the builder reads, along one line above the build lane's boxes.
    bus = 8.95
    for x, top in ((1.55, 8.1), (7.1, 8.75), (10.65, 8.75)):
        line(ax, [(x, top), (x, bus)], ls=(0, (4, 3)))
    line(ax, [(1.55, bus), (15.35, bus)], ls=(0, (4, 3)))
    arrow(ax, (15.35, bus), (15.35, 8.17), ls=(0, (4, 3)))
    note(
        ax,
        4.25,
        bus,
        "the builder reads: the glossary, warehouse metadata, the dbt manifest and "
        "the Tableau workbook",
        ha="left",
    )

    # ASK: one question.
    card(
        ax,
        14.15,
        2.0,
        1.5,
        2.05,
        "ask",
        "Person",
        ["an HR manager", "or analyst,", "in plain English"],
    )
    container(ax, 9.25, 1.45, 4.65, 2.95, "repo", "The person's machine", bottom=True)
    card(
        ax,
        11.85,
        2.0,
        1.85,
        2.05,
        "ask",
        "MCP client",
        ["Claude Code,", "Claude Desktop", "or any client"],
    )
    card(
        ax,
        9.45,
        2.0,
        2.1,
        2.05,
        "ask",
        "MCP server",
        ["certified metrics only", "compiles the SQL", "and checks it"],
    )

    arrow(ax, (14.15, 3.5), (13.7, 3.5), color=ASK)
    step(ax, 13.92, 3.78, 1)
    arrow(ax, (11.85, 3.5), (11.55, 3.5), color=ASK)
    step(ax, 11.7, 3.78, 2)
    step(ax, 11.3, 3.12, 3)
    arrow(ax, (9.75, 4.05), (8.3, 4.6), color=ASK)
    step(ax, 9.3, 4.52, 4)
    note(
        ax,
        5.45,
        4.0,
        "one read-only SELECT on mart_,\nwith the person's own Snowflake sign-in",
        color=ASK,
    )
    arrow(ax, (11.55, 2.45), (11.85, 2.45), color=ASK, ls=(0, (3, 2)))
    arrow(ax, (13.7, 2.45), (14.15, 2.45), color=ASK, ls=(0, (3, 2)))
    step(ax, 13.92, 2.17, 5)
    note(ax, 13.82, 1.66, "the number, and the SQL that ran", ha="right", color=ASK)

    # The certified layer is what the server serves.
    arrow(ax, (12.9, 5.75), (11.2, 4.05), color="#7b3fa0", ls=(0, (4, 3)))
    note(ax, 12.15, 4.75, "the server loads\nthe certified layer", color="#7b3fa0")

    # Guardrails, enforced in the server's code.
    rounded(ax, 5.25, 1.45, 3.75, 2.05, "white", ASK, lw=1.1, ls=(0, (2, 2)), z=3)
    ax.text(
        5.4, 3.33, "The server refuses", fontsize=9.3, weight="bold", color=INK, va="top", zorder=5
    )
    for i, text in enumerate(
        [
            "a metric not certified, or changed since",
            "anything but one read-only SELECT",
            "tables outside mart_",
            "names, contacts, one person's pay",
            "over 1,000 rows or 60 seconds",
        ]
    ):
        ax.text(5.4, 3.0 - i * 0.28, f"·  {text}", fontsize=8.5, color=INK, va="top", zorder=5)
    line(ax, [(9.0, 2.5), (9.45, 2.5)], color=ASK, ls=(0, (2, 2)))

    # How to read it.
    rounded(ax, 0.55, 1.45, 4.4, 2.05, "white", "#d9e2ec", lw=1.0, z=3)
    ax.text(0.7, 3.33, "How to read it", fontsize=9.3, weight="bold", color=INK, va="top", zorder=5)
    legend = [
        ((LINE, "-"), "data flow, built once"),
        ((LINE, (0, (4, 3))), "read by the builder"),
        ((ASK, "-"), "one question, steps 1 to 4"),
        ((ASK, (0, (3, 2))), "the answer, step 5"),
    ]
    for i, ((color, ls), text) in enumerate(legend):
        y = 2.88 - i * 0.36
        arrow(ax, (0.75, y), (1.45, y), color=color, ls=ls)
        ax.text(1.6, y, text, fontsize=8.5, color=INK, va="center", zorder=5)

    # The checks across it.
    rounded(ax, 0.3, 0.3, W - 0.6, 0.6, "#eceff1", "#52606d", lw=1.0, z=3)
    ax.text(
        0.5,
        0.6,
        "Checks:  CI on every pull request  ·  dbt tests (R1 to R5)  ·  gates G0 to G11, "
        "then hand checks  ·  Tableau parity (G8)  ·  evals, 63 questions  ·  identifier scan",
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
