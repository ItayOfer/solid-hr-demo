"""Draw three pictures in the style of the system design: the ETL pipeline, the semantic layer
builder and the semantic layer's files.

docs/pipeline.png, docs/semantic-builder.png and docs/semantic-files.png. Boxes hold short text
only; the explanations are in the READMEs under each picture. The pipeline's tables, column counts
and lines come from the dbt project, and the script stops if a model is missing or a line isn't a
real reference. Everything is drawn in a fixed order, so two runs write identical bytes. Run it
with `make diagrams`.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import yaml  # noqa: E402
from architecture_image import (  # noqa: E402
    ASK,
    BUILD,
    INK,
    MUTED,
    STYLE,
    actor,
    arrow,
    boundary,
    box,
)
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "pipeline" / "models"


def canvas(width: float, height: float, title: str, tiers: list[tuple[str, float]]):
    """A picture with the system design's title and column headers."""
    fig, ax = plt.subplots(figsize=(width, height))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    ax.text(0.4, height - 0.45, title, fontsize=17, weight="bold", color=INK)
    for name, x in tiers:
        y = height - 1.05
        ax.text(x, y, name, fontsize=8.5, weight="bold", color=MUTED, ha="center", va="center")
        ax.plot([x - 0.75, x + 0.75], [y - 0.18, y - 0.18], color="#d9e2ec", lw=1.2)
    return fig, ax


def save(fig, out: Path) -> None:
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)


def right(b: tuple[float, float, float, float]) -> float:
    return b[0] + b[2]


def middle(b: tuple[float, float, float, float]) -> float:
    return b[1] + b[3] / 2


# One row per source file: (file, core model, mart in the first column, mart in the second).
ROWS = [
    ("hr_sites", "core_sites", "mart_dim_site", None),
    ("hr_departments", "core_departments", "mart_dim_department", None),
    ("hr_jobs", "core_jobs", "mart_dim_job", None),
    ("leave_types", "core_leave_types", "mart_dim_leave_type", None),
    ("operations_company_events", "core_company_events", "mart_dim_company_event", None),
    ("hr_employees", "core_employees", "mart_dim_employee", None),
    ("hr_public_holidays", "core_public_holidays", "mart_dim_date", "mart_dim_month"),
    ("hr_assignments", "core_assignments", None, None),
    ("hr_compensation", "core_compensation", None, None),
    ("hr_lifecycle_events", "core_lifecycle_events", "mart_fct_lifecycle_event", None),
    ("leave_requests", "core_leave_requests", "mart_fct_leave_day", None),
    ("operations_shifts", "core_scheduled_shifts", None, "mart_fct_employee_day"),
    ("time_clock_punches", "core_clock_punches", None, None),
    (None, None, None, "mart_fct_employee_month"),
    ("finance_department_budgets", "core_department_budgets", None, "mart_fct_department_month"),
]
# What each step does to a table. A table without an entry passes its columns through.
CHANGES = {
    "stg_time_clock_punches": "+3 flags",
    "core_assignments": "dates renamed",
    "core_compensation": "+annualized pay",
    "core_lifecycle_events": "+job and pay before/after",
    "core_clock_punches": "+shift, work date",
    "core_scheduled_shifts": "+scheduled hours",
    "mart_dim_department": "+parent name",
    "mart_dim_employee": "latest job, no PII",
    "mart_dim_date": "generated calendar",
    "mart_dim_month": "grouped by month",
    "mart_fct_lifecycle_event": "+pay change, tenure",
    "mart_fct_leave_day": "one row per leave day",
    "mart_fct_employee_day": "grouped by person, day",
    "mart_fct_employee_month": "grouped by person, month",
    "mart_fct_department_month": "grouped by department, month",
}
# The main inputs, drawn as lines; every input is in the table under the picture.
LINKS = [
    *((f"raw_{f}", f"stg_{f}") for f, *_ in ROWS if f),
    *((f"stg_{f}", c) for f, c, _, _ in ROWS if f),
    ("stg_hr_assignments", "core_lifecycle_events"),
    ("stg_hr_compensation", "core_lifecycle_events"),
    ("stg_operations_shifts", "core_clock_punches"),
    *((c, m) for _, c, m, _ in ROWS if c and m),
    ("core_scheduled_shifts", "mart_fct_employee_day"),
    ("core_clock_punches", "mart_fct_employee_day"),
    ("core_department_budgets", "mart_fct_department_month"),
    ("mart_dim_date", "mart_dim_month"),
    ("mart_fct_leave_day", "mart_fct_employee_day"),
]
DOWN = [
    ("stg_operations_shifts", "stg_time_clock_punches"),
    ("mart_fct_employee_day", "mart_fct_employee_month"),
    ("mart_fct_employee_month", "mart_fct_department_month"),
]
COLUMNS = {"raw": 4.2, "stg": 7.4, "core": 10.6, "mart": 13.8, "agg": 17.0}  # centre x
NODE_W, NODE_H, ROW_H = 2.75, 0.52, 0.66


def lineage() -> tuple[dict[str, set[str]], dict[str, int]]:
    """Each model's inputs (ref and source calls), and each table's column count."""
    deps = {}
    for path in sorted(MODELS.rglob("*.sql")):
        sql = path.read_text()
        refs = set(re.findall(r"ref\(\s*'([^']+)'", sql))
        deps[path.stem] = refs | set(re.findall(r"source\(\s*'raw'\s*,\s*'([^']+)'", sql))
    sources = yaml.safe_load((MODELS / "sources.yml").read_text())["sources"][0]["tables"]
    columns = {t["name"]: len(t["columns"]) for t in sources}
    for name in ("staging/_staging.yml", "core/_core.yml", "marts/_marts.yml"):
        for model in yaml.safe_load((MODELS / name).read_text())["models"]:
            columns[model["name"]] = len(model["columns"])
    return deps, columns


def pipeline(out: Path) -> None:
    """Every table of every layer, its column count, and what the step into it does."""
    deps, columns = lineage()
    spec = yaml.safe_load((ROOT / "tableau" / "workbook.yml").read_text())["data_source"]
    extract = set(re.findall(r"\bmart_(?:dim|fct)_[a-z_]+", yaml.safe_dump(spec)))
    width, height = 18.7, 1.75 + ROW_H * len(ROWS) + 0.75
    first = height - 1.95  # the first row's centre
    places = {}
    for i, (file, core, mart, aggregate) in enumerate(ROWS):
        y = first - ROW_H * i
        if file:
            places[f"raw_{file}"] = ("raw", y)
            places[f"stg_{file}"] = ("stg", y)
            places[core] = ("core", y)
        if mart:
            places[mart] = ("mart", y)
        if aggregate:
            places[aggregate] = ("agg", y)
    drawn = {name for name in places if not name.startswith("raw_")}
    assert drawn == set(deps), f"models changed: {sorted(drawn ^ set(deps))}"
    for a, b in [*LINKS, *DOWN]:
        assert a in deps[b], f"{b} doesn't read {a}"

    fig, ax = canvas(width, height, "ETL pipeline", [])
    for x, name, does in [
        (1.35, "SOURCES", "14 CSV files"),
        (COLUMNS["raw"], "RAW", "text, +3 load columns"),
        (COLUMNS["stg"], "STAGING", "typed, load columns dropped"),
        (COLUMNS["core"], "CORE", "integrated model"),
        (COLUMNS["mart"], "MARTS", "star schema"),
        (COLUMNS["agg"], "MARTS", "daily, monthly"),
    ]:
        ax.text(x, height - 0.95, name, fontsize=10, weight="bold", color=INK, ha="center")
        ax.text(x, height - 1.22, does, fontsize=9, color=MUTED, ha="center")
        ax.plot([x - 0.9, x + 0.9], [height - 1.38] * 2, color="#d9e2ec", lw=1.4)

    files = [(f, places[f"raw_{f}"][1]) for f, *_ in ROWS if f]
    low = files[-1][1] - 0.5
    boundary(ax, 0.25, low, 2.2, first + 0.5 - low, "source", "Your machine")
    for file, y in files:
        ax.text(
            2.33,
            y,
            f"{file}.csv",
            fontsize=7.6,
            family="DejaVu Sans Mono",
            color=INK,
            ha="right",
            va="center",
            zorder=4,
        )
        arrow(ax, [(2.45, y), (COLUMNS["raw"] - NODE_W / 2, y)])

    for name, (column, y) in sorted(places.items()):
        x = COLUMNS[column]
        change = CHANGES.get(name)
        _, edge = STYLE["snowflake"]
        framed = name in extract
        worked = change is not None
        ax.add_patch(
            FancyBboxPatch(
                (x - NODE_W / 2, y - NODE_H / 2),
                NODE_W,
                NODE_H,
                boxstyle="round,pad=0,rounding_size=0.08",
                fc="#e3f2fd" if worked else "white",
                ec=STYLE["tableau"][1] if framed else edge if worked else "#b8c4ce",
                lw=2.6 if framed else 1.5 if worked else 1.0,
                zorder=3,
            )
        )
        ax.text(
            x,
            y + 0.1,
            name,
            fontsize=8.4,
            weight="bold",
            family="DejaVu Sans Mono",
            color=INK,
            ha="center",
            va="center",
            zorder=4,
        )
        detail = f"{columns[name]} columns" + (f"  ·  {change}" if change else "")
        ax.text(
            x,
            y - 0.12,
            detail,
            fontsize=8.2,
            color=INK if worked else MUTED,
            ha="center",
            va="center",
            zorder=4,
        )

    for a, b in LINKS:
        start = (COLUMNS[places[a][0]] + NODE_W / 2, places[a][1])
        arrow(ax, [start, (COLUMNS[places[b][0]] - NODE_W / 2, places[b][1])])
    for a, b in DOWN:
        x = COLUMNS[places[a][0]]
        arrow(ax, [(x, places[a][1] - NODE_H / 2), (x, places[b][1] + NODE_H / 2)])
    ax.text(
        0.4,
        0.25,
        "Shaded: the step adds, renames or aggregates.  Orange frame: in the Tableau extract "
        "(the semantic layer reads every mart).  Lines: main inputs; lookups join in too.",
        fontsize=9,
        color=MUTED,
        va="center",
    )
    save(fig, out)


def builder(out: Path) -> None:
    """Two kinds of input, four steps, and the two a person does."""
    fig, ax = canvas(
        15.4,
        6.6,
        "Semantic layer builder",
        [("INPUTS", 1.7), ("BUILD", 5.2), ("REVIEW", 7.9), ("CERTIFY", 10.6), ("SERVE", 13.5)],
    )
    boundary(ax, 0.4, 2.15, 2.6, 3.0, "source", "Client's systems")
    boundary(ax, 0.4, 0.15, 2.6, 1.85, "tableau", "Definitions")
    for name, tech, y in [
        ("Snowflake", "metadata", 4.35),
        ("dbt", "manifest", 3.5),
        ("Tableau", "workbook", 2.65),
    ]:
        box(ax, 1.7, y, 2.2, 0.68, "source", name, tech)
    for name, tech, y in [
        ("Glossary", "approved metrics", 1.32),
        ("Vocabulary", "synonym pack", 0.55),
    ]:
        box(ax, 1.7, y, 2.2, 0.62, "tableau", name, tech)
    mid = 3.1
    steps = [
        box(ax, 5.2, mid, 1.9, 1.0, "semantic", "Build", "draft layer"),
        box(ax, 7.9, mid, 1.9, 1.0, "machine", "Review", "correct it"),
        box(ax, 10.6, mid, 1.9, 1.0, "machine", "Certify", "each metric"),
        box(ax, 13.5, mid, 1.9, 1.0, "semantic", "Serve", "MCP server"),
    ]
    for y in (3.5, 1.05):
        arrow(ax, [(3.0, y), (3.7, y), (3.7, mid), (steps[0][0], mid)])
    for a, b in zip(steps, steps[1:], strict=False):
        arrow(ax, [(right(a), mid), (b[0], mid)])
    for b in steps[1:3]:
        x = b[0] + b[2] / 2
        actor(ax, x, 1.35, "A person")
        arrow(ax, [(x, 1.9), (x, b[1])], color=ASK)
    save(fig, out)


def files(out: Path) -> None:
    """The files in semantic/, apart from the systems they are read from, each arrow labelled
    with the command that makes the next file."""
    fig, ax = canvas(
        16.6,
        6.7,
        "Semantic layer files",
        [("SYSTEMS", 1.35), ("INPUT FILES", 5.8), ("BUILD OUTPUT", 10.7), ("SIGN-OFF", 14.8)],
    )
    boundary(ax, 4.25, 0.25, 12.1, 4.95, "semantic", "semantic/  (files in this repository)")
    rows = [4.35, 3.45, 2.55]
    reads = [
        ("Snowflake", "warehouse", "inputs/warehouse.json", "make semantic-inputs"),
        ("dbt", "manifest", "inputs/dbt.json", "make semantic-inputs"),
        ("Tableau", "workbook", "inputs/tableau.json", "introspect tableau"),
    ]
    inputs = []
    for y, (system, what, file, command) in zip(rows, reads, strict=True):
        source = box(ax, 1.35, y, 1.9, 0.74, "source", system, what)
        target = box(ax, 5.8, y, 2.5, 0.74, "source", file, "snapshot")
        arrow(ax, [(right(source), y), (target[0], y)], command)
        inputs.append(target)
    inputs.append(box(ax, 5.8, 1.65, 2.5, 0.74, "machine", "build.yml", "by hand"))
    inputs.append(box(ax, 5.8, 0.75, 2.5, 0.74, "machine", "corrections.yml", "by hand"))
    layer = box(ax, 10.7, 3.9, 2.3, 0.9, "semantic", "hr.semantic.yml", "generated")
    review = box(ax, 10.7, 1.6, 2.3, 0.9, "semantic", "review.md", "generated")
    signed = box(ax, 14.8, 1.6, 2.4, 0.9, "machine", "certifications.yml", "by a person")
    join = 8.8
    for b in inputs:
        ax.plot([right(b), join], [middle(b), middle(b)], color=BUILD, lw=1.6, zorder=2)
    ax.plot([join, join], [middle(inputs[-1]), rows[0]], color=BUILD, lw=1.6, zorder=2)
    for target in (layer, review):
        arrow(ax, [(join, middle(target)), (target[0], middle(target))])
    label_x = (right(inputs[0]) + join) / 2
    ax.text(label_x, rows[0] + 0.17, "make semantic-build", fontsize=8.8, color=BUILD, ha="center")
    arrow(ax, [(right(review), 1.6), (signed[0], 1.6)], "make certify", color=ASK)
    x = signed[0] + signed[2] / 2
    arrow(
        ax,
        [(x, signed[1] + signed[3]), (x, 3.9), (right(layer), 3.9)],
        "make semantic-build",
        at=((x, 3.9), (right(layer), 3.9)),
    )
    save(fig, out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "docs")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pipeline(args.out / "pipeline.png")
    builder(args.out / "semantic-builder.png")
    files(args.out / "semantic-files.png")


if __name__ == "__main__":
    main()
