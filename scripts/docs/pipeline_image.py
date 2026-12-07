"""Draw docs/pipeline.png: the ETL, from the 14 source files to the marts, with each step's logic.

One row per source file, left to right: raw_, stg_, core_, mart_. A line means "built from"; the
other tables a mart reads are listed in its box. The lineage comes from the models' ref() and
source() calls, and the script stops if a model is missing or a line isn't a real reference. The
logic written in the boxes is a summary of each model's SQL. Everything is drawn in a fixed order,
so two runs write identical bytes. Run it with `make diagrams`; it is meant to be zoomed into.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import yaml  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "pipeline" / "models"
INK, MUTED, LINE = "#1f2933", "#52606d", "#7b8794"
FILL = {  # fill, edge
    "raw": ("#eef2f6", "#52606d"),
    "stg": ("#e3f2fd", "#1e6fb8"),
    "core": ("#e3f2fd", "#1e6fb8"),
    "dim": ("#e1f5fe", "#1e6fb8"),
    "fct": ("#ffe0b2", "#a65d00"),
}
EXTRACT = "#c56a12"
COLUMNS = {"raw": (0.4, 3.1), "stg": (4.2, 4.1), "core": (9.0, 4.0), "mart": (13.9, 6.2)}
WIDTH, HEAD, GAP = 20.5, 2.45, 0.2
TITLE_H, LINE_H, PAD = 0.24, 0.18, 0.09

HEADERS = {
    "raw": (
        "1  Extract and load",
        "make data writes 14 CSV files on\nyour machine; make load uploads them\n"
        "to a stage and runs COPY INTO raw_:\nall text, + source_file_name,\n"
        "source_row_number, loaded_at",
    ),
    "stg": (
        "2  Clean: stg_ views",
        "every source column cast to its type, empty\ntext to null; names unchanged.\n"
        "Only the punches gain columns.",
    ),
    "core": (
        "3  Model: core_ tables",
        "the normalized model: columns as in\nstg_ unless the box says otherwise.",
    ),
    "mart": (
        "4  Serve: mart_ tables",
        "a star schema of 5 facts (orange) and 8 dimensions.\nA line means built from; "
        "'also reads' lists other inputs. A bare box copies core_.\n"
        "Orange frame: in the Tableau extract.",
    ),
}

LOGIC = {
    "stg_time_clock_punches": [
        "+ is_double_punch: same type within 120 s",
        "+ is_missing_clock_out: an 'in' with no 'out'",
        "    before the next 'in' or within 16 h",
        "+ is_late_arrival: first 'in' of the day over",
        "    5 minutes after the shift starts",
    ],
    "core_assignments": ["effective_date, end_date renamed to", "valid_from_date, valid_to_date"],
    "core_compensation": [
        "+ annualized_pay_usd: the salary,",
        "    or the hourly rate x 2080",
        "dates renamed to valid_from / valid_to",
    ],
    "core_lifecycle_events": [
        "joins assignments and pay as they were",
        "before and after each event:",
        "+ from / to department and job",
        "+ old / new annualized pay",
    ],
    "core_clock_punches": ["left join shifts on person and day:", "+ shift_id, work_date"],
    "core_scheduled_shifts": ["+ scheduled_hours: end - start - break"],
    "mart_dim_department": ["self-join: + parent_department_name"],
    "mart_dim_employee": [
        "+ is_active, is_voluntary_exit, is_people_manager",
        "+ latest site, department, job and manager",
        "drops names, birth date, gender and contacts",
    ],
    "mart_dim_date": [
        "a generated calendar, 2010 to 30 November 2026",
        "+ week, month, weekday, is_weekend, is_public_holiday",
    ],
    "mart_dim_month": [
        "GROUP BY month",
        "+ month_end_date, quarter, month_name, working_days",
    ],
    "mart_fct_lifecycle_event": [
        "one row per event",
        "+ site, department and manager at the time",
        "+ job levels, pay_change_usd, pay_change_pct, tenure",
    ],
    "mart_fct_leave_day": [
        "approved requests, one row per working day from 2023",
        "(weekends and public holidays left out)",
        "+ site, department and pay_basis on that day",
    ],
    "mart_fct_employee_day": [
        "one row per person per day with a shift, punch or leave",
        "punches GROUP BY person, day: first in, last out,",
        "    time between each in and out",
        "+ worked_hours: that time - break",
        "+ overtime_hours: worked - scheduled, at least 0",
        "+ flags: scheduled, on leave, late, missing clock-out",
    ],
    "mart_fct_employee_month": [
        "one row per person per month employed",
        "GROUP BY person, month: scheduled, worked and",
        "    overtime hours; leave days by type",
        "+ active at start and end, hired, left, voluntary",
        "+ tenure, months since promotion",
        "+ overtime streak: weeks in a row with 1 h or more",
        "+ pay_cost_usd: base pay for the days employed",
        "    - unpaid leave + hourly overtime at 1.5x",
    ],
    "mart_fct_department_month": [
        "GROUP BY department, month: headcount, hires,",
        "    leavers, overtime, pay cost",
        "+ budget_usd, budget_variance_usd: budget - cost",
    ],
}

# One row per source file: (source, core model, mart). None leaves the cell empty.
ROWS = [
    ("hr_sites", "core_sites", "mart_dim_site"),
    ("hr_departments", "core_departments", "mart_dim_department"),
    ("hr_jobs", "core_jobs", "mart_dim_job"),
    ("leave_types", "core_leave_types", "mart_dim_leave_type"),
    ("operations_company_events", "core_company_events", "mart_dim_company_event"),
    ("hr_employees", "core_employees", "mart_dim_employee"),
    ("hr_public_holidays", "core_public_holidays", "mart_dim_date"),
    (None, None, "mart_dim_month"),
    ("hr_assignments", "core_assignments", None),
    ("hr_compensation", "core_compensation", None),
    ("hr_lifecycle_events", "core_lifecycle_events", "mart_fct_lifecycle_event"),
    ("leave_requests", "core_leave_requests", "mart_fct_leave_day"),
    ("operations_shifts", "core_scheduled_shifts", "mart_fct_employee_day"),
    ("time_clock_punches", "core_clock_punches", None),
    (None, None, "mart_fct_employee_month"),
    ("finance_department_budgets", "core_department_budgets", "mart_fct_department_month"),
]
# The lines into core_ and mart_ boxes that are drawn; a mart's other inputs are listed in its box.
ACROSS = [  # left to right
    *((f"stg_{s}", c) for s, c, _ in ROWS if s),
    ("stg_hr_assignments", "core_lifecycle_events"),
    ("stg_hr_compensation", "core_lifecycle_events"),
    ("stg_operations_shifts", "core_clock_punches"),
    *(
        (c, m)
        for s, c, m in ROWS
        if c and m and m not in ("mart_fct_employee_day", "mart_fct_department_month")
    ),
    ("core_scheduled_shifts", "mart_fct_employee_day"),
    ("core_clock_punches", "mart_fct_employee_day"),
    ("core_department_budgets", "mart_fct_department_month"),
]
DOWN = [  # top to bottom, within one column
    ("stg_operations_shifts", "stg_time_clock_punches"),
    ("mart_dim_date", "mart_dim_month"),
    ("mart_fct_leave_day", "mart_fct_employee_day"),
    ("mart_fct_employee_day", "mart_fct_employee_month"),
    ("mart_fct_employee_month", "mart_fct_department_month"),
]


def lineage() -> dict[str, set[str]]:
    """Model → what it reads, from its ref() and source() calls."""
    found = {}
    for path in sorted(MODELS.rglob("*.sql")):
        sql = path.read_text()
        refs = set(re.findall(r"ref\(\s*'([^']+)'", sql))
        found[path.stem] = refs | set(re.findall(r"source\(\s*'raw'\s*,\s*'([^']+)'", sql))
    return found


def extract_marts() -> set[str]:
    """The marts in the Tableau data source, from tableau/workbook.yml."""
    spec = yaml.safe_load((ROOT / "tableau" / "workbook.yml").read_text())
    return set(re.findall(r"\bmart_(?:dim|fct)_[a-z_]+", yaml.safe_dump(spec["data_source"])))


def body(name: str, deps: dict[str, set[str]]) -> list[tuple[str, str]]:
    """(line, colour) under a box's title."""
    lines = [(text, INK) for text in LOGIC.get(name, [])]
    if name.startswith("mart_"):
        drawn = {a for a, b in [*ACROSS, *DOWN] if b == name}
        other = sorted(deps[name] - drawn)
        for i in range(0, len(other), 3):
            lead = "also reads: " if i == 0 else "    "
            tail = "," if i + 3 < len(other) else ""
            lines.append((lead + ", ".join(other[i : i + 3]) + tail, MUTED))
    return lines


def height(lines: list[tuple[str, str]]) -> float:
    return TITLE_H + LINE_H * len(lines) + 2 * PAD


def layout(deps: dict[str, set[str]]) -> tuple[dict[str, tuple], float]:
    """Every box as name → (column, top, height, lines), and the picture's height."""
    boxes, top = {}, HEAD
    spare = 0.0  # what the two-row daily fact still needs from the next row
    for source, core, mart in ROWS:
        cells = []
        if source:
            raw = f"raw_{source}"
            cells.append(("raw", raw, [(f"{source}.csv", MUTED)]))
            cells.append(("stg", f"stg_{source}", body(f"stg_{source}", deps)))
            cells.append(("core", core, body(core, deps)))
        if mart:
            cells.append(("mart", mart, body(mart, deps)))
        row = 0.0
        for column, name, lines in cells:
            boxes[name] = (column, top, height(lines), lines)
            if name != "mart_fct_employee_day":
                row = max(row, height(lines))
        if mart == "mart_fct_employee_day":
            spare = height(boxes[mart][3]) - row - GAP
        elif spare:
            row, spare = max(row, spare), 0.0
        top += row + GAP
    return boxes, top + 0.2


def draw(out: Path) -> None:
    deps = lineage()
    boxes, total = layout(deps)
    models = {name for name in boxes if not name.startswith("raw_")}
    assert models == set(deps), f"models changed: {sorted(models ^ set(deps))}"
    for a, b in [*ACROSS, *DOWN]:
        assert a in deps[b], f"{b} doesn't read {a}"
    extract = extract_marts()
    assert extract and extract <= models, "the extract's marts changed"

    fig, ax = plt.subplots(figsize=(WIDTH, total))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, WIDTH)
    ax.set_ylim(total, 0)
    ax.axis("off")
    ax.text(0.4, 0.4, "The ETL, table by table", fontsize=20, weight="bold", color=INK, va="center")
    for column, (title, text) in HEADERS.items():
        x, w = COLUMNS[column]
        ax.text(x, 0.95, title, fontsize=13, weight="bold", color=INK, va="center")
        ax.plot([x, x + w], [1.15, 1.15], color="#cbd5e1", lw=2)
        ax.text(x, 1.28, text, fontsize=10, color=MUTED, va="top", linespacing=1.45)

    for name in sorted(boxes):
        column, y, h, lines = boxes[name]
        x, w = COLUMNS[column]
        kind = ("fct" if "_fct_" in name else "dim") if column == "mart" else column
        fill, edge = FILL[kind]
        framed = name in extract
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0,rounding_size=0.08",
                fc=fill,
                ec=EXTRACT if framed else edge,
                lw=3.0 if framed else 1.0,
                zorder=3,
            )
        )
        ax.text(
            x + 0.12,
            y + PAD + TITLE_H / 2,
            name,
            fontsize=10.5,
            weight="bold",
            family="DejaVu Sans Mono",
            color=INK,
            va="center",
            zorder=4,
        )
        for i, (line, colour) in enumerate(lines):
            ax.text(
                x + 0.12,
                y + PAD + TITLE_H + LINE_H * (i + 0.5),
                line,
                fontsize=9.3,
                color=colour,
                va="center",
                zorder=4,
            )

    def head_arrow(start: tuple[float, float], end: tuple[float, float]) -> None:
        ax.add_patch(
            FancyArrowPatch(
                start,
                end,
                arrowstyle="-|>",
                mutation_scale=11,
                lw=1.1,
                color=LINE,
                zorder=2,
                shrinkA=0,
                shrinkB=0,
            )
        )

    def anchor(name: str) -> float:
        """The height lines leave and reach a box at: its title's, or its middle when short."""
        _, y, h, _ = boxes[name]
        return y + min(h / 2, PAD + TITLE_H)

    for source, _, _ in ROWS:
        if source:
            y = anchor(f"raw_{source}")
            head_arrow((sum(COLUMNS["raw"]), y), (COLUMNS["stg"][0], y))
    for a, b in ACROSS:
        x0 = sum(COLUMNS[boxes[a][0]])
        x1 = COLUMNS[boxes[b][0]][0]
        end = anchor(b)
        if b == "mart_fct_employee_day":  # two inputs: each arrives level with its source
            end = max(anchor(a), boxes[b][1] + 0.2)
        head_arrow((x0, anchor(a)), (x1, end))
    for a, b in DOWN:
        column, y, h, _ = boxes[a]
        x = sum(COLUMNS[column]) - 0.35
        head_arrow((x, y + h), (x, boxes[b][1]))

    fig.savefig(out, dpi=140, metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "docs")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    draw(args.out / "pipeline.png")


if __name__ == "__main__":
    main()
