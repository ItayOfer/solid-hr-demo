"""Draw docs/architecture.png: the system design (P6-T5, #150).

A container diagram in the C4 style: two actors (the data team, an HR user), four boundaries
(the repository, Snowflake, Tableau Cloud, the user's machine), each component with its name and
technology only, and every arrow labelled with a word or two. Grey arrows are built once by the
data team; pink arrows are one question at run time. The layout is fixed in this file and
everything is drawn in a fixed order, so two runs write identical bytes. Run it with
`make architecture-image`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
W, H = 16.0, 9.0
INK, MUTED, BUILD, ASK = "#1f2933", "#616e7c", "#7b8794", "#b83265"
STYLE = {  # fill, edge
    "repo": ("#eef2f6", "#52606d"),
    "snowflake": ("#e3f2fd", "#1e6fb8"),
    "tableau": ("#fff3e0", "#c56a12"),
    "semantic": ("#f3e5f5", "#7b3fa0"),
    "machine": ("#fce4ec", "#b83265"),
}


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
    ax.text(x + 0.15, y + h - 0.15, name, fontsize=11, weight="bold", color=edge, va="top")


def component(ax, x, y, w, h, kind, name, tech) -> tuple[float, float, float, float]:
    _, edge = STYLE[kind]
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
    ax.text(
        x + w / 2,
        y + h / 2 + 0.13,
        name,
        fontsize=11,
        weight="bold",
        color=INK,
        ha="center",
        va="center",
        zorder=4,
    )
    ax.text(
        x + w / 2,
        y + h / 2 - 0.2,
        f"[{tech}]",
        fontsize=8.5,
        color=MUTED,
        ha="center",
        va="center",
        zorder=4,
    )
    return x, y, w, h


def actor(ax, cx, cy, name) -> None:
    """A person: a head and shoulders, the role under it."""
    ax.add_patch(Circle((cx, cy + 0.32), 0.2, fc="white", ec=INK, lw=1.6, zorder=3))
    ax.add_patch(
        FancyBboxPatch(
            (cx - 0.34, cy - 0.3),
            0.68,
            0.38,
            boxstyle="round,pad=0.02,rounding_size=0.18",
            fc="white",
            ec=INK,
            lw=1.6,
            zorder=3,
        )
    )
    ax.text(cx, cy - 0.55, name, fontsize=11, weight="bold", color=INK, ha="center", va="center")


def arrow(ax, a, b, text="", color=BUILD, at=0.5, dx=0.0, dy=0.18, ls="-", rad=0.0) -> None:
    ax.add_patch(
        FancyArrowPatch(
            a,
            b,
            arrowstyle="-|>",
            mutation_scale=14,
            lw=1.6,
            color=color,
            ls=ls,
            zorder=2,
            shrinkA=2,
            shrinkB=2,
            connectionstyle=f"arc3,rad={rad}",
        )
    )
    if text:
        x = a[0] + (b[0] - a[0]) * at + dx
        y = a[1] + (b[1] - a[1]) * at + dy
        ax.text(
            x,
            y,
            text,
            fontsize=9,
            color=color,
            ha="center",
            va="center",
            zorder=5,
            bbox={"fc": "white", "ec": "none", "pad": 1.0},
        )


def left(box):
    x, y, w, h = box
    return x, y + h / 2


def right(box):
    x, y, w, h = box
    return x + w, y + h / 2


def top(box):
    x, y, w, h = box
    return x + w / 2, y + h


def bottom(box):
    x, y, w, h = box
    return x + w / 2, y


def draw(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.text(0.4, 8.5, "System design", fontsize=17, weight="bold", color=INK)

    # The repository: the spec, the generator, the layer builder and the certified layer.
    boundary(ax, 2.0, 0.6, 4.6, 7.4, "repo", "Repository")
    spec = component(ax, 2.3, 6.1, 1.85, 0.95, "repo", "Spec", "YAML")
    gen = component(ax, 4.45, 6.1, 1.85, 0.95, "repo", "Generator", "Python")
    builder = component(ax, 2.3, 3.6, 4.0, 0.95, "semantic", "Layer builder", "Python, fixed rules")
    layer = component(ax, 2.3, 1.1, 4.0, 0.95, "semantic", "Certified layer", "YAML, 31 metrics")

    # Snowflake: the four layers, built by dbt.
    boundary(ax, 7.1, 3.0, 3.0, 5.0, "snowflake", "Snowflake")
    raw = component(ax, 7.4, 6.6, 2.4, 0.7, "snowflake", "raw_", "14 tables")
    stg = component(ax, 7.4, 5.65, 2.4, 0.7, "snowflake", "stg_", "dbt views")
    core = component(ax, 7.4, 4.7, 2.4, 0.7, "snowflake", "core_", "dbt tables")
    mart = component(ax, 7.4, 3.3, 2.4, 0.95, "snowflake", "mart_", "star schema")

    # Tableau Cloud and the user's machine.
    boundary(ax, 10.6, 5.0, 3.6, 3.0, "tableau", "Tableau Cloud")
    extract = component(ax, 10.85, 5.3, 1.45, 0.95, "tableau", "Extract", "5 marts")
    dash = component(ax, 12.55, 5.3, 1.45, 0.95, "tableau", "Dashboards", "2")
    boundary(ax, 10.6, 0.6, 3.6, 3.1, "machine", "User's machine")
    server = component(ax, 10.85, 1.1, 1.45, 0.95, "machine", "MCP server", "Python")
    client = component(ax, 12.55, 1.1, 1.45, 0.95, "machine", "MCP client", "Claude")

    # Actors.
    actor(ax, 1.0, 6.4, "Data team")
    actor(ax, 15.15, 3.75, "HR user")

    # Built once, by the data team.
    arrow(ax, (1.4, 6.6), left(spec), "writes")
    arrow(ax, right(spec), left(gen), "drives", dy=0.2)
    arrow(ax, (gen[0] + gen[2], gen[1] + 0.75), left(raw), "loads", dy=0.2)
    arrow(ax, bottom(raw), top(stg), "dbt", dx=0.32, dy=0.0)
    arrow(ax, bottom(stg), top(core), "dbt", dx=0.32, dy=0.0)
    arrow(ax, bottom(core), top(mart), "dbt", dx=0.32, dy=0.0)
    arrow(ax, right(mart), left(extract), "extract", dy=0.22)
    arrow(ax, right(extract), left(dash))
    arrow(
        ax,
        bottom(spec),
        (spec[0] + spec[2] / 2, builder[1] + builder[3]),
        "glossary",
        dx=0.5,
        dy=0.0,
    )
    arrow(ax, left(core), (builder[0] + builder[2], builder[1] + 0.7), "metadata", dy=0.2)
    # The workbook: up from the dashboards, over Snowflake, down the gap, into the builder.
    wx, wy = dash[0] + dash[2] / 2, 8.3
    gx, by = 6.85, builder[1] + 0.3
    ax.plot(
        [wx, wx, gx, gx],
        [dash[1] + dash[3], wy, wy, by],
        color=BUILD,
        lw=1.6,
        ls=(0, (4, 3)),
        zorder=2,
    )
    arrow(ax, (gx, by), (builder[0] + builder[2], by), ls=(0, (4, 3)))
    ax.text(
        10.35,
        wy,
        "workbook",
        fontsize=9,
        color=BUILD,
        ha="center",
        va="center",
        zorder=5,
        bbox={"fc": "white", "ec": "none", "pad": 1.0},
    )
    arrow(ax, bottom(builder), top(layer), "drafts", dx=0.45, dy=0.0)
    arrow(ax, (1.0, 5.5), left(layer), "certifies", at=0.45, dx=-0.15, rad=0.25)

    # One question, at run time.
    arrow(ax, (14.8, 3.75), (dash[0] + 1.2, dash[1]), "views", color=ASK, dx=0.15, dy=0.05)
    arrow(ax, (14.8, 3.55), top(client), "asks", color=ASK, dx=0.2, dy=0.1)
    arrow(ax, left(client), right(server), "MCP", color=ASK, dy=0.22)
    arrow(
        ax,
        (server[0] + 0.5, server[1] + server[3]),
        bottom(mart),
        "SELECT, read-only",
        color=ASK,
        at=0.5,
        dx=-0.15,
        dy=0.12,
    )
    arrow(ax, right(layer), left(server), "loads", color=ASK, dy=0.22)

    # Key: the two colours.
    for x, color, text in (
        (2.05, BUILD, "built once, by the data team"),
        (5.6, ASK, "at every question"),
    ):
        arrow(ax, (x, 0.28), (x + 0.55, 0.28), color=color)
        ax.text(x + 0.65, 0.28, text, fontsize=9.5, color=INK, va="center")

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
