"""Draw the two semantic-layer pictures, in the style of the system design.

docs/semantic-builder.png: how the package works, on one screen.
docs/semantic-files.png: this repository's files in semantic/, and who writes each.
The layout is fixed in this file and drawn in a fixed order, so two runs write identical bytes.
Run it with `make diagrams`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from architecture_image import ASK, BUILD, INK, MUTED, STYLE, actor, arrow, boundary  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCALE = 0.87


def card(ax, cx, cy, w, h, kind, title, text="", mono=False) -> tuple[float, float, float, float]:
    """A white box with a bold title and a few muted lines under it."""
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
            lw=1.8,
            zorder=3,
        )
    )
    family = "DejaVu Sans Mono" if mono else "DejaVu Sans"
    lines = text.count("\n") + 1 if text else 0
    ax.text(
        cx,
        cy + 0.11 * lines,
        title,
        fontsize=11,
        weight="bold",
        family=family,
        color=INK,
        ha="center",
        va="center",
        zorder=4,
    )
    if text:
        ax.text(
            cx,
            cy - 0.18,
            text,
            fontsize=9.3,
            color=MUTED,
            ha="center",
            va="center",
            linespacing=1.4,
            zorder=4,
        )
    return x, y, w, h


def canvas(width: float, height: float):
    # Drawn smaller than its coordinates, so the text stays legible at a README's width.
    fig, ax = plt.subplots(figsize=(width * SCALE, height * SCALE))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    return fig, ax


def save(fig, out: Path) -> None:
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)


def builder(out: Path) -> None:
    """What the package reads, the four steps, and a question at run time."""
    fig, ax = canvas(15.2, 4.5)
    mid = 2.45
    boundary(ax, 0.25, 0.55, 2.75, 3.35, "source", "What you already have")
    for i, name in enumerate(["Warehouse metadata", "dbt project", "Tableau workbook", "Glossary"]):
        card(ax, 1.62, 3.15 - 0.68 * i, 2.35, 0.5, "source", name)
    steps = [
        (4.4, "semantic", "1  Draft", "a semantic layer,\nproposed for you"),
        (6.7, "semantic", "2  Correct", "a person fixes\nwhat is wrong"),
        (9.0, "semantic", "3  Certify", "a person signs\neach metric"),
        (11.3, "machine", "4  Serve", "certified metrics,\nor labelled ad hoc SQL"),
        (14.0, "machine", "AI agent", "any MCP client;\nanswers with the SQL"),
    ]
    boxes = [card(ax, x, mid, 1.9, 1.05, kind, title, text) for x, kind, title, text in steps]
    arrow(ax, [(3.0, mid), (boxes[0][0], mid)])
    for left, right in zip(boxes[:3], boxes[1:4], strict=True):
        arrow(ax, [(left[0] + left[2], mid), (right[0], mid)])
    arrow(ax, [(boxes[3][0] + boxes[3][2], mid), (boxes[4][0], mid)], "MCP", color=ASK, both=True)
    actor(ax, 7.85, 0.85, "Data owner")
    for x in (6.7, 9.0):
        arrow(ax, [(7.5 if x < 7.85 else 8.2, 0.95), (x, 0.95), (x, boxes[1][1])])
    top = 3.65
    arrow(
        ax,
        [(11.3, mid + 0.53), (11.3, top), (3.0, top)],
        "at question time: read-only SQL on the warehouse",
        color=ASK,
        at=((11.3, top), (3.0, top)),
    )
    save(fig, out)


def files(out: Path) -> None:
    """semantic/: what goes into a build, what comes out, and what a person writes."""
    fig, ax = canvas(13.2, 4.6)
    person, built, read = "machine", "semantic", "source"
    inputs = [
        card(
            ax,
            1.75,
            3.7,
            2.9,
            0.9,
            read,
            "inputs/*.json",
            "snapshots of the warehouse,\ndbt and Tableau",
            True,
        ),
        card(
            ax,
            1.75,
            2.55,
            2.9,
            0.9,
            person,
            "build.yml",
            "settings, and which\nglossary to use",
            True,
        ),
        card(
            ax,
            1.75,
            1.4,
            2.9,
            0.9,
            person,
            "corrections.yml",
            "a person's changes,\neach with a reason",
            True,
        ),
    ]
    build = card(ax, 5.1, 2.55, 2.4, 0.8, "snowflake", "make semantic-build", "", True)
    layer = card(
        ax, 8.1, 3.4, 2.5, 0.9, built, "hr.semantic.yml", "the layer the\nserver serves", True
    )
    review = card(
        ax, 8.1, 1.7, 2.5, 0.9, built, "review.md", "every metric, laid out\nto be checked", True
    )
    cert = card(
        ax,
        11.6,
        1.7,
        2.6,
        0.9,
        person,
        "certifications.yml",
        "who certified each metric,\nwith its hash",
        True,
    )
    for i, box in enumerate(inputs):
        y = box[1] + box[3] / 2
        arrow(ax, [(box[0] + box[2], y), (build[0], 2.75 - 0.2 * i)])
    for target in (layer, review):
        arrow(ax, [(build[0] + build[2], 2.55), (target[0], target[1] + target[3] / 2)])
    arrow(ax, [(review[0] + review[2], 1.7), (cert[0], 1.7)], "make certify", color=ASK, dy=0.2)
    ax.text(9.82, 1.45, "a person", fontsize=8.8, color=ASK, ha="center", va="center")
    back = 0.55
    arrow(
        ax,
        [(11.6, cert[1]), (11.6, back), (5.1, back), (5.1, build[1])],
        "the next build marks those metrics certified",
        at=((11.6, back), (5.1, back)),
    )
    for x, kind, label in [
        (0.35, read, "read from systems"),
        (2.7, person, "settings and decisions"),
        (5.2, built, "generated"),
    ]:
        ax.add_patch(
            FancyBboxPatch(
                (x, 0.14),
                0.26,
                0.16,
                boxstyle="round,pad=0.02",
                fc="white",
                ec=STYLE[kind][1],
                lw=1.8,
            )
        )
        ax.text(x + 0.4, 0.22, label, fontsize=9.3, color=BUILD, va="center")
    save(fig, out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "docs")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    builder(args.out / "semantic-builder.png")
    files(args.out / "semantic-files.png")


if __name__ == "__main__":
    main()
