"""Draw docs/process.png: how the repository was built (P6-T5, #150).

Three pictures in one. The road: the phases, each ending at a gate (a milestone) and a release,
with P3 and P4 side by side. Every phase: the same nine steps. Every task: one loop, from an
issue to a merge. Colours say who does each step. The data is fixed in this file and everything
is drawn in a fixed order, so two runs write identical bytes. Run it with `make process-image`.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
W, H = 16.0, 9.4
INK, MUTED, ROAD = "#1f2933", "#52606d", "#9aa5b1"
WHO = {  # fill, edge, name, what they do
    "lead": (
        "#e3f2fd",
        "#1e6fb8",
        "Lead session",
        "writes each spec, opens the issues, briefs the agents",
    ),
    "agent": (
        "#e8f5e9",
        "#2e7d32",
        "Agents",
        "build in their own worktree; reviewer and auditor check",
    ),
    "owner": (
        "#fce4ec",
        "#b83265",
        "The owner",
        "the go, the hand checks, every OK, certifying, releasing",
    ),
    "auto": ("#eceff1", "#52606d", "Automation", "CI on every pull request, make gate-pN"),
}
# The road: (label, start x, end x, y, gate label, release)
ROAD_Y, UP, DOWN = 7.1, 7.55, 6.65
PHASES = [
    ("P0 Setup", 0.6, 2.4, ROAD_Y, "G0", "v0.1.0"),
    ("P1 Design", 2.4, 4.5, ROAD_Y, "G1–G4", "v0.2.0"),
    ("P2 Data", 4.5, 6.4, ROAD_Y, "G5", "v0.3.0"),
    ("P3 Semantic layer and agent", 6.9, 9.6, UP, "G6, G7", "v0.4.0"),
    ("P4 Dashboards", 6.9, 9.6, DOWN, "G8", "v0.5.0"),
    ("P5 Evals", 10.1, 12.1, ROAD_Y, "G9, G10", "v0.6.0"),
    ("P6 Deliver", 12.1, 14.1, ROAD_Y, "G11", "v1.0.0"),
]
PHASE_STEPS = [  # (text, who)
    ("Spec", "lead"),
    ("Readiness\ncheck", "agent"),
    ("Go", "owner"),
    ("Tests first,\nfailing", "lead"),
    ("Build:\nthe task loop", "agent"),
    ("Gate:\nmake gate-pN", "auto"),
    ("Exit\naudit", "agent"),
    ("Hand\nchecks", "owner"),
    ("Release", "owner"),
]
TASK_LOOP = [  # (text, who), clockwise from the top
    ("Issue", "lead"),
    ("Branch", "lead"),
    ("Build", "agent"),
    ("Pull\nrequest", "lead"),
    ("CI", "auto"),
    ("Review", "agent"),
    ("OK", "owner"),
    ("Merge", "lead"),
]


def chip(ax, cx, cy, w, h, text, who, size=9.5) -> None:
    fill, edge, *_ = WHO[who]
    ax.add_patch(
        FancyBboxPatch(
            (cx - w / 2, cy - h / 2),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.12",
            fc=fill,
            ec=edge,
            lw=1.4,
            zorder=4,
        )
    )
    ax.text(
        cx, cy, text, fontsize=size, color=INK, ha="center", va="center", zorder=5, linespacing=1.2
    )


def arrow(ax, a, b, rad=0.0, color=ROAD, shrink=2) -> None:
    ax.add_patch(
        FancyArrowPatch(
            a,
            b,
            arrowstyle="-|>",
            mutation_scale=12,
            lw=1.4,
            color=color,
            zorder=3,
            shrinkA=shrink,
            shrinkB=shrink,
            connectionstyle=f"arc3,rad={rad}",
        )
    )


def milestone(ax, x, y, label, release, below) -> None:
    """A gate: a diamond on the road, its name above and its release tag below (or the reverse)."""
    d = 0.17
    ax.add_patch(
        Polygon(
            [(x, y + d), (x + d, y), (x, y - d), (x - d, y)],
            closed=True,
            fc="white",
            ec=INK,
            lw=1.4,
            zorder=6,
        )
    )
    sign = -1 if below else 1
    ax.text(
        x,
        y + sign * 0.36,
        label,
        fontsize=8.5,
        weight="bold",
        color=INK,
        ha="center",
        va="center",
        zorder=6,
    )
    ax.text(
        x,
        y - sign * 0.36,
        release,
        fontsize=8,
        family="DejaVu Sans Mono",
        color=MUTED,
        ha="center",
        va="center",
        zorder=6,
    )


def heading(ax, y, text, sub) -> None:
    ax.text(0.55, y, text, fontsize=12, weight="bold", color=INK, va="center")
    ax.text(0.55 + 0.122 * len(text) + 0.2, y, sub, fontsize=9.5, color=MUTED, va="center")


def draw(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.text(0.4, 8.95, "How it was built", fontsize=17, weight="bold", color=INK)

    # The road.
    heading(ax, 8.4, "The road", "seven phases; each ends at a gate and a release")
    road = {"lw": 6, "color": "#d9e2ec", "solid_capstyle": "round", "zorder": 2}
    ax.plot([0.6, 6.4], [ROAD_Y, ROAD_Y], **road)
    ax.plot([6.4, 6.9, 9.6, 10.1], [ROAD_Y, UP, UP, ROAD_Y], **road)
    ax.plot([6.4, 6.9, 9.6, 10.1], [ROAD_Y, DOWN, DOWN, ROAD_Y], **road)
    ax.plot([10.1, 14.1], [ROAD_Y, ROAD_Y], **road)
    for label, x0, x1, y, gate, release in PHASES:
        below = y == DOWN
        ty = y - 0.36 if below else y + 0.36
        if y == ROAD_Y:
            ax.text(
                (x0 + x1) / 2 - 0.15,
                ty,
                label,
                fontsize=9.5,
                color=INK,
                ha="center",
                va="center",
                zorder=6,
            )
        else:
            ax.text(x0 + 0.1, ty, label, fontsize=9.5, color=INK, ha="left", va="center", zorder=6)
        milestone(ax, x1 - (0.25 if y != ROAD_Y else 0), y, gate, release, below=below)
    ax.text(
        8.2,
        ROAD_Y,
        "side by side",
        fontsize=8,
        style="italic",
        color=MUTED,
        ha="center",
        va="center",
        zorder=6,
    )
    # G12: the owner's last step.
    ax.plot([14.1, 14.6], [ROAD_Y, ROAD_Y], lw=2, color=WHO["owner"][1], ls=(0, (2, 2)), zorder=2)
    chip(ax, 15.15, ROAD_Y, 1.1, 0.95, "G12\nthe owner\nshares it", "owner", size=8.5)

    # Every phase.
    heading(ax, 5.75, "Every phase", "the same nine steps, start to end")
    n = len(PHASE_STEPS)
    w, gap, x0 = 1.4, 0.29, 0.6
    for i, (text, who) in enumerate(PHASE_STEPS):
        cx = x0 + w / 2 + i * (w + gap)
        chip(ax, cx, 4.95, w, 0.95, text, who)
        if i < n - 1:
            arrow(ax, (cx + w / 2, 4.95), (cx + w / 2 + gap, 4.95))

    # Every task: one loop.
    heading(
        ax, 3.85, "Every task", "the Build step, one issue at a time: one branch, one pull request"
    )
    cx, cy, rx, ry = 4.0, 1.78, 2.1, 1.28
    n_loop = len(TASK_LOOP)
    ax.add_patch(Ellipse((cx, cy), 2 * rx, 2 * ry, fc="none", ec="#c3ccd6", lw=2.2, zorder=2))
    pts = []
    for i in range(n_loop):
        t = math.pi / 2 - 2 * math.pi * i / n_loop
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    for i in range(n_loop):  # an arrowhead halfway between each step and the next, clockwise
        t = math.pi / 2 - 2 * math.pi * (i + 0.5) / n_loop
        a = (cx + rx * math.cos(t + 0.06), cy + ry * math.sin(t + 0.06))
        b = (cx + rx * math.cos(t - 0.06), cy + ry * math.sin(t - 0.06))
        ax.add_patch(
            FancyArrowPatch(
                a, b, arrowstyle="-|>", mutation_scale=16, lw=0, color="#7b8794", zorder=3
            )
        )
    for (x, y), (text, who) in zip(pts, TASK_LOOP, strict=True):
        chip(ax, x, y, 1.05, 0.6, text, who, size=9)
    ax.text(
        cx,
        cy,
        "repeat for\nevery task",
        fontsize=9,
        style="italic",
        color=MUTED,
        ha="center",
        va="center",
        linespacing=1.3,
    )

    # Who does what.
    ax.text(9.0, 3.2, "Who does what", fontsize=11, weight="bold", color=INK, va="center")
    for i, key in enumerate(("lead", "agent", "owner", "auto")):
        fill, edge, name, what = WHO[key]
        y = 2.6 - i * 0.62
        ax.add_patch(
            FancyBboxPatch(
                (9.0, y - 0.2),
                0.5,
                0.4,
                boxstyle="round,pad=0.02,rounding_size=0.08",
                fc=fill,
                ec=edge,
                lw=1.4,
                zorder=4,
            )
        )
        ax.text(9.7, y, name, fontsize=9.5, weight="bold", color=INK, va="center")
        ax.text(11.25, y, what, fontsize=9, color=INK, va="center")
    ax.text(
        9.0,
        0.3,
        "Agents never start agents; the lead runs at most four at once.",
        fontsize=8.5,
        style="italic",
        color=MUTED,
        va="center",
    )
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "docs")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    draw(args.out / "process.png")


if __name__ == "__main__":
    main()
