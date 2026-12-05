"""Draw docs/process.png: how the repository was built (P6-T5, ADR-018).

Three bands: the phases with their gates and releases; how each phase starts and ends; and the loop
every task went through. Two strips list where a person decides and which agents did the work. The
data is fixed in this file and everything is drawn in a fixed order, so two runs write identical
bytes. Run it with `make process-image`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
W, H = 16.0, 9.6
INK, MUTED, LINE = "#1f2933", "#52606d", "#7b8794"
PHASE, AGENT, PERSON, CHECK = (
    ("#e3f2fd", "#1e6fb8"),
    ("#e8f5e9", "#2e7d32"),
    ("#fce4ec", "#b83265"),
    ("#eceff1", "#52606d"),
)
# (label, gates, release); P3 and P4 share a column, since they ran side by side
PHASES = [
    ("P0 Setup", "G0", "v0.1.0"),
    ("P1 Design", "G1 to G4", "v0.2.0"),
    ("P2 Data", "G5", "v0.3.0"),
    ("P3 Semantic layer and agent", "G6, G7", "v0.4.0"),
    ("P4 Dashboards", "G8", "v0.5.0"),
    ("P5 Evals", "G9, G10", "v0.6.0"),
    ("P6 Deliver", "G11", "v1.0.0"),
]
PHASE_STEPS = [  # (text, colour)
    ("Spec written by\nthe lead session", PHASE),
    ("Readiness check by\nthe phase-auditor,\nuntil READY", AGENT),
    ("Go from the owner", PERSON),
    ("Acceptance tests\ncommitted first,\nmarked to fail", PHASE),
    ("Tasks built\n(task loop below)", PHASE),
    ("Gate: make gate-pN,\nexit audit by the\nphase-auditor", AGENT),
    ("Hand checks\nby the owner", PERSON),
    ("Closing PR,\nrelease into main", PHASE),
]
TASK_STEPS = [
    ("Issue, from\nthe template", PHASE),
    ("Branch", PHASE),
    ("Built by a\nspecialist agent\nin its own worktree", AGENT),
    ("Pull request,\nwith its journal\nline", PHASE),
    ("CI: lint, tests,\nsecret scan", CHECK),
    ("Reviewer agent,\nwithout the\nbuilder's reasoning", AGENT),
    ("OK from\nthe owner", PERSON),
    ("Squash merge\ninto dev", PHASE),
]
CHECKPOINTS = (
    "Where a person decides:  the go on each spec  ·  hand checks at each gate  ·  certifying "
    "every metric of the semantic layer  ·  the OK on every merge  ·  an end-to-end review "
    "before anything is shared (G11, then G12)"
)
AGENTS = (
    "Agents:  a lead session per phase  ·  builders: data-engineer, semantic-engineer, "
    "mcp-engineer, tableau-guide, eval-author, docs-writer  ·  checkers: data-qa, reviewer, "
    "phase-auditor  ·  agents never start agents"
)


def box(ax, x, y, w, h, colours, text, size=9.5, weight="normal") -> None:
    fill, edge = colours
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.1",
            fc=fill,
            ec=edge,
            lw=1.3,
            zorder=3,
        )
    )
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        fontsize=size,
        weight=weight,
        color=INK,
        ha="center",
        va="center",
        zorder=4,
        linespacing=1.3,
    )


def arrow(ax, a, b) -> None:
    ax.add_patch(
        FancyArrowPatch(
            a,
            b,
            arrowstyle="-|>",
            mutation_scale=12,
            lw=1.2,
            color=LINE,
            zorder=2,
            shrinkA=1,
            shrinkB=1,
        )
    )


def chain(ax, steps, y, h, x0=0.4, gap=0.28) -> None:
    w = (W - 2 * x0 - gap * (len(steps) - 1)) / len(steps)
    for i, (text, colours) in enumerate(steps):
        x = x0 + i * (w + gap)
        box(ax, x, y, w, h, colours, text, size=9)
        if i:
            arrow(ax, (x - gap, y + h / 2), (x, y + h / 2))


def heading(ax, y, text) -> None:
    ax.text(0.4, y, text, fontsize=11.5, weight="bold", color=INK, va="center")


def draw(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.text(
        0.4,
        9.15,
        "How it was built: phases, gates and the task loop",
        fontsize=17,
        weight="bold",
        color=INK,
    )
    # The phases.
    heading(ax, 8.45, "Phases, each ending at a gate and a release")
    cols, gap, x0 = 6, 0.3, 0.4
    w = (W - 2 * x0 - gap * cols) / (cols + 1)
    xs = [x0 + i * (w + gap) for i in range(cols + 1)]
    places = {
        0: (xs[0], 6.3, 1.75),
        1: (xs[1], 6.3, 1.75),
        2: (xs[2], 6.3, 1.75),
        3: (xs[3], 7.2, 0.85),
        4: (xs[3], 6.3, 0.8),
        5: (xs[4], 6.3, 1.75),
        6: (xs[5], 6.3, 1.75),
    }
    for i, (label, gates, release) in enumerate(PHASES):
        x, y, h = places[i]
        box(ax, x, y, w, h, PHASE, f"{label}\n{gates} · {release}", size=9.5 if h > 1 else 8.5)
    ax.text(
        xs[3] + w / 2,
        6.12,
        "P3 and P4 side by side",
        fontsize=8.5,
        style="italic",
        color=MUTED,
        ha="center",
        va="center",
    )
    box(
        ax,
        xs[6],
        6.3,
        w,
        1.75,
        PERSON,
        "G12: the owner\nshares the repository\nand sends the\ninvitations",
        size=9,
    )
    for a, b in ((0, 1), (1, 2), (4, 5), (5, 6)):
        arrow(ax, (xs[a] + w, 7.18), (xs[b], 7.18))
    arrow(ax, (xs[2] + w, 7.18), (xs[3], 7.62))
    arrow(ax, (xs[2] + w, 7.18), (xs[3], 6.7))
    arrow(ax, (xs[3] + w, 7.62), (xs[4], 7.18))
    arrow(ax, (xs[3] + w, 6.7), (xs[4], 7.18))
    # How each phase starts and ends.
    heading(ax, 5.55, "Every phase starts and ends the same way")
    chain(ax, PHASE_STEPS, 4.05, 1.15)
    # The task loop.
    heading(ax, 3.4, "Every task: one issue, one branch, one pull request")
    chain(ax, TASK_STEPS, 1.9, 1.15)
    # Who decides, and the agents.
    for y, text, colours in ((1.05, CHECKPOINTS, PERSON), (0.4, AGENTS, AGENT)):
        fill, edge = colours
        ax.add_patch(
            FancyBboxPatch(
                (0.4, y),
                W - 0.8,
                0.5,
                boxstyle="round,pad=0.02,rounding_size=0.08",
                fc=fill,
                ec=edge,
                lw=1.1,
                zorder=3,
            )
        )
        ax.text(0.55, y + 0.25, text, fontsize=9, color=INK, va="center", zorder=4)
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
