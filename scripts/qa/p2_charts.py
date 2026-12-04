"""P2-T6 charts: one or more PNG per data area (R1 to R5) and rates.png, from the marts.

Metrics come from the glossary's SQL (hr_datagen.truth), so a chart shows the number the gate
checks. Weeks start on Monday (the session sets WEEK_START = 1). PNGs carry fixed metadata (no
date), so a rerun on the same machine writes the same bytes. Each site keeps its palette colour on
every chart (tableau/sketches/palette.yml); other series use colours no site uses.
"""

from __future__ import annotations

import datetime as dt
import sys
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hr_datagen import truth  # noqa: E402
from hr_datagen.spec import load  # noqa: E402
from p2_facts import AI_TEAM, EVENT_PERIOD  # noqa: E402
from p2_lib import OUT, Row, rows_of  # noqa: E402
from sfconn import ROOT  # noqa: E402

NEUTRAL = "#333333"
ORANGE = "#E69F00"  # Okabe-Ito colours that no site uses
SKY = "#56B4E9"
NAVY = "#0B4F6C"
GREY = "#999999"
CHART_META: dict[str, Any] = {"Software": None}
SITE_ORDER = ("head_office", "north", "south", "support")
FIRST_MONTH = dt.date(2023, 1, 1)
LAST_MONTH = dt.date(2026, 11, 1)

CHARTS = (
    ("r1_headcount_hires_exits.png", "R1"),
    ("r1_voluntary_turnover.png", "R1"),
    ("r2_headcount_by_department.png", "R2"),
    ("r2_span_of_control.png", "R2"),
    ("r3_overtime_by_site.png", "R3"),
    ("r3_south_missing_clock_outs.png", "R3"),
    ("r4_sick_leave_and_absence.png", "R4"),
    ("r5_promotions_and_transfers.png", "R5"),
    ("r5_raises_by_event_type.png", "R5"),
    ("rates.png", "all"),
)


def palette() -> dict[str, str]:
    return load(ROOT / "tableau" / "sketches" / "palette.yml")["sites"]


def pyplot() -> Any:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "figure.dpi": 100,
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
        }
    )
    return plt


def save(plt: Any, fig: Any, name: str) -> None:
    path = OUT / "charts" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, format="png", metadata=CHART_META)
    plt.close(fig)


def time_axis(ax: Any, start: dt.date = FIRST_MONTH, end: dt.date = LAST_MONTH) -> None:
    import matplotlib.dates as mdates

    ax.set_xlim(start, end + dt.timedelta(days=31))
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=(4, 7, 10)))


def event_legend(events: list[Row], numbered: bool = True) -> str:
    if numbered:
        items = [f"{n} {t} ({d.isoformat()})" for n, (_, d, _s, t) in enumerate(events, 1)]
        return "Company events, coloured by site: " + "; ".join(items)
    items = [f"{t} ({d.isoformat()})" for _, d, _s, t in events]
    return "Grey dashes mark company events: " + "; ".join(items)


def headroom(ax: Any, share: float = 0.08) -> None:
    """Leave room above the tallest bar."""
    low, high = ax.get_ylim()
    ax.set_ylim(low, high + (high - low) * share)


def mark_events(axes: Sequence[Any], events: list[Row], colours: dict[str, str], fig: Any) -> None:
    """A dashed line and a number per company event on each axis; the legend goes below."""
    for number, (_, date, site, _title) in enumerate(events, start=1):
        for i, ax in enumerate(axes):
            ax.axvline(date, color=colours[site], ls="--", lw=0.9, alpha=0.8, zorder=1)
            if i == 0:
                ax.annotate(
                    str(number),
                    xy=(date, 1.0),
                    xycoords=("data", "axes fraction"),
                    xytext=(0, 2),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    color=colours[site],
                    fontweight="bold",
                )
    fig.supxlabel(event_legend(events), fontsize=7, x=0.01, ha="left", color="#444444", wrap=True)


def by_key(rows: Sequence[Row], key: int, x: int, y: int) -> dict[Any, tuple[list, list]]:
    """Series per key: {key: (xs, ys)}."""
    series: dict[Any, tuple[list, list]] = defaultdict(lambda: ([], []))
    for row in rows:
        series[row[key]][0].append(row[x])
        series[row[key]][1].append(None if row[y] is None else float(row[y]))
    return dict(series)


_WEEKLY = "select avg(absent) from ("


def grouped_sql(
    metric_id: str, filters: truth.Filters, groups: Sequence[str], exclude: Any = ()
) -> str:
    """The glossary metric's SQL (hr_datagen.truth) with a leading group-by."""
    sql = truth.metric_sql(metric_id, filters, tuple(exclude))
    lead = ", ".join(groups)
    order = ", ".join(str(i + 1) for i in range(len(groups)))
    if not sql.startswith("select ") or " from (" in sql:
        raise ValueError(f"cannot group {metric_id}")
    return f"select {lead}, " + sql[len("select ") :] + f" group by {order} order by {order}"


def weekly_absence_sql(metric_id: str, filters: truth.Filters) -> str:
    """The glossary's person-weeks, but one rate per week (the Monday's date)."""
    sql = truth.metric_sql(metric_id, filters)
    if not sql.startswith(_WEEKLY):
        raise ValueError(f"{metric_id} is not a weekly rate")
    return (
        "select week_start_date, avg(absent) from ("
        + sql[len(_WEEKLY) :]
        + " group by week_start_date order by week_start_date"
    )


def month_mean(weeks: Sequence[Row]) -> list[tuple[dt.date, float]]:
    """Average of the weekly rates by the month of each week's Monday."""
    buckets: dict[dt.date, list[float]] = defaultdict(list)
    for week, value in weeks:
        buckets[week.replace(day=1)].append(float(value))
    return [(m, sum(v) / len(v)) for m, v in sorted(buckets.items())]


def chart_r1(plt: Any, cur: Any, events: list[Row], colours: dict[str, str]) -> None:
    rows = rows_of(
        cur,
        "select month_start_date, site_id,"
        " sum(case when is_active_at_month_end then 1 else 0 end),"
        " sum(case when is_hired_this_month then 1 else 0 end),"
        " sum(case when is_exited_this_month then 1 else 0 end)"
        " from mart_fct_employee_month group by month_start_date, site_id order by 1, 2",
    )
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, layout="constrained")
    totals: dict[dt.date, int] = defaultdict(int)
    for r in rows:
        totals[r[0]] += int(r[2])
    for site in SITE_ORDER:
        xs = [r[0] for r in rows if r[1] == site]
        ys = [int(r[2]) for r in rows if r[1] == site]
        top.plot(xs, ys, color=colours[site], lw=2, label=site.replace("_", " "))
    top.plot(list(totals), list(totals.values()), color=NEUTRAL, lw=2, ls=":", label="company")
    top.set_title("R1  Headcount at month end, by site", pad=14)
    top.set_ylabel("people")
    top.set_ylim(bottom=0)
    top.legend(ncols=5, loc="center left", fontsize=8)
    months = sorted({r[0] for r in rows})
    pos: dict[dt.date, int] = defaultdict(int)
    neg: dict[dt.date, int] = defaultdict(int)
    for site in SITE_ORDER:
        hires = {r[0]: int(r[3]) for r in rows if r[1] == site}
        exits = {r[0]: int(r[4]) for r in rows if r[1] == site}
        up = [hires.get(m, 0) for m in months]
        down = [-exits.get(m, 0) for m in months]
        bottom.bar(months, up, bottom=[pos[m] for m in months], width=22, color=colours[site])
        bottom.bar(
            months, down, bottom=[-neg[m] for m in months], width=22, color=colours[site], alpha=0.5
        )
        for m, u, d in zip(months, up, down, strict=True):
            pos[m] += u
            neg[m] -= d
    bottom.axhline(0, color=NEUTRAL, lw=0.8)
    headroom(bottom)
    bottom.set_title("Hires (up, solid) and exits (down, faded) per month, stacked by site")
    bottom.set_ylabel("people")
    time_axis(bottom)
    mark_events([top, bottom], events, colours, fig)
    save(plt, fig, "r1_headcount_hires_exits.png")


def chart_r1_turnover(plt: Any, cur: Any, events: list[Row], colours: dict[str, str]) -> None:
    window = {"month_start_date": truth.ALL_MONTHS["month_start_date"]}
    by_site = rows_of(
        cur, grouped_sql("voluntary_turnover_rate", window, ["month_start_date", "site_id"])
    )
    team = rows_of(
        cur,
        grouped_sql(
            "voluntary_turnover_rate", {**window, "manager_employee_id": 4012}, ["month_start_date"]
        ),
    )
    fig, ax = plt.subplots(figsize=(11, 5), layout="constrained")
    for site, (xs, ys) in by_key(by_site, 1, 0, 2).items():
        ax.plot(
            xs, [y * 100 for y in ys], color=colours[site], lw=1.8, label=site.replace("_", " ")
        )
    ax.plot(
        [r[0] for r in team if r[1] is not None],
        [float(r[1]) * 100 for r in team if r[1] is not None],
        color=NEUTRAL,
        lw=1.4,
        ls=":",
        marker="o",
        ms=3,
        label="employee 4012's direct reports (about 40 people)",
    )
    ax.axhspan(2.2, 3.0, color=GREY, alpha=0.25, label="G1 band, hourly quits (2.2 to 3.0)")
    ax.set_title(
        "R1  Voluntary turnover rate by month (resignations as % of average headcount)", pad=14
    )
    ax.set_ylabel("% per month")
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=8, loc="upper left", ncols=2)
    time_axis(ax)
    mark_events([ax], events, colours, fig)
    save(plt, fig, "r1_voluntary_turnover.png")


def chart_r2(plt: Any, cur: Any, events: list[Row], colours: dict[str, str]) -> None:
    rows = rows_of(
        cur,
        "select d.department_id, d.department_name, d.site_id, m.month_start_date,"
        " m.headcount_at_month_end from mart_fct_department_month as m"
        " join mart_dim_department as d on d.department_id = m.department_id"
        " order by d.site_id, d.department_id, m.month_start_date",
    )
    names: dict[str, tuple[str, str]] = {}
    series: dict[str, tuple[list, list]] = defaultdict(lambda: ([], []))
    for dep, name, site, month, count in rows:
        names[dep] = (name, site)
        series[dep][0].append(month)
        series[dep][1].append(int(count))
    order = sorted(names, key=lambda d: (SITE_ORDER.index(names[d][1]), d))
    fig, axes = plt.subplots(5, 3, figsize=(12, 13), sharex=True, layout="constrained")
    flat = list(axes.flat)
    for ax, dep in zip(flat, order, strict=False):
        name, site = names[dep]
        ax.plot(*series[dep], color=colours[site], lw=2)
        ax.set_title(name, fontsize=9, color=colours[site])
        ax.set_ylim(bottom=0)
        time_axis(ax)
        for _, date, _s, _t in events:
            ax.axvline(date, color=GREY, ls="--", lw=0.6, alpha=0.6)
    for ax in flat[len(order) :]:
        ax.set_visible(False)
    fig.suptitle("R2  Headcount at month end, by department (colour = site)")
    fig.supxlabel(
        event_legend(events, numbered=False),
        fontsize=7,
        x=0.01,
        ha="left",
        color="#444444",
        wrap=True,
    )
    save(plt, fig, "r2_headcount_by_department.png")

    span = (
        "count_if(is_active_at_month_end and manager_employee_id is not null)"
        " / nullif(count(distinct case when is_active_at_month_end"
        " then manager_employee_id end), 0)"
    )
    by_site = rows_of(
        cur,
        f"select month_start_date, site_id, {span} from mart_fct_employee_month"
        " group by month_start_date, site_id order by 1, 2",
    )
    overall = rows_of(
        cur,
        f"select month_start_date, {span} from mart_fct_employee_month"
        " group by month_start_date order by 1",
    )
    fig, ax = plt.subplots(figsize=(11, 4.8), layout="constrained")
    for site, (xs, ys) in by_key(by_site, 1, 0, 2).items():
        ax.plot(xs, ys, color=colours[site], lw=2, label=site.replace("_", " "))
    ax.plot(
        [r[0] for r in overall],
        [float(r[1]) for r in overall],
        color=NEUTRAL,
        ls=":",
        lw=2,
        label="company",
    )
    ax.set_title(
        "R2  Average span of control: people with a manager, per manager, at month end",
        pad=14,
    )
    ax.set_ylabel("direct reports per manager")
    ax.set_ylim(bottom=0)
    ax.legend(ncols=5, fontsize=8, loc="upper center")
    time_axis(ax)
    mark_events([ax], events, colours, fig)
    save(plt, fig, "r2_span_of_control.png")


def chart_r3(plt: Any, cur: Any, events: list[Row], colours: dict[str, str]) -> None:
    filters = {"site_id": ["north", "south"], **truth.ALL_MONTHS}
    rows = rows_of(
        cur, grouped_sql("avg_weekly_overtime_hours", filters, ["month_start_date", "site_id"])
    )
    fig, ax = plt.subplots(figsize=(11, 5), layout="constrained")
    for site, (xs, ys) in by_key(rows, 1, 0, 2).items():
        ax.plot(xs, ys, color=colours[site], lw=2, label=site)
    ax.axhspan(
        3.6, 3.8, color=GREY, alpha=0.3, label="G1 band for the Jan-Oct average (3.6 to 3.8)"
    )
    ax.set_title("R3  Average weekly overtime hours per hourly worker, by month", pad=14)
    ax.set_ylabel("overtime hours per worker per week")
    ax.set_ylim(bottom=0)
    ax.legend(ncols=3, fontsize=8, loc="upper right")
    time_axis(ax)
    mark_events([ax], events, colours, fig)
    save(plt, fig, "r3_overtime_by_site.png")

    weekly = rows_of(
        cur,
        grouped_sql(
            "missing_clock_out_rate",
            {
                "site_id": ["north", "south"],
                "work_date": {"from": dt.date(2024, 10, 7), "to": dt.date(2025, 6, 29)},
            },
            ["date_trunc('week', work_date)", "site_id"],
        ),
    )
    fig, ax = plt.subplots(figsize=(11, 4.8), layout="constrained")
    for site, (xs, ys) in by_key(weekly, 1, 0, 2).items():
        ax.plot(xs, [y * 100 for y in ys], color=colours[site], lw=2, marker="o", ms=3, label=site)
    ax.axvspan(dt.date(2025, 3, 10), dt.date(2025, 4, 20), color=colours["south"], alpha=0.1)
    ax.axvline(dt.date(2025, 3, 10), color=colours["south"], ls="--", lw=1)
    ax.set_ylim(bottom=0)
    ax.text(
        dt.date(2025, 3, 3),
        ax.get_ylim()[1] * 0.97,
        "South clocks replaced, 10 March 2025 (shaded to 20 April)",
        fontsize=8,
        va="top",
        ha="right",
        color=colours["south"],
    )
    ax.set_title("R3  Missing clock-out rate by week, North and South (week starting Monday)")
    ax.set_ylabel("% of clocked-in days")
    ax.legend(fontsize=8, loc="center left")
    save(plt, fig, "r3_south_missing_clock_outs.png")


def chart_r4(plt: Any, cur: Any, events: list[Row], colours: dict[str, str]) -> None:
    sick = rows_of(
        cur,
        grouped_sql(
            "sick_days_per_employee_month",
            {"month_start_date": truth.ALL_MONTHS["month_start_date"]},
            ["month_start_date", "site_id"],
        ),
    )
    absence = rows_of(
        cur, weekly_absence_sql("absence_rate_weekly", {**truth.HOURLY_FC, **truth.ROSTER_WEEKS})
    )
    illness = rows_of(
        cur,
        weekly_absence_sql(
            "illness_absence_rate_weekly",
            {"site_id": ["north", "south", "support"], **truth.ROSTER_WEEKS},
        ),
    )
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, layout="constrained")
    for site, (xs, ys) in by_key(sick, 1, 0, 2).items():
        top.plot(xs, ys, color=colours[site], lw=1.8, label=site.replace("_", " "))
    top.set_title("R4  Sick-leave days per employee per month, by site", pad=14)
    top.set_ylabel("days per employee")
    top.set_ylim(bottom=0)
    top.legend(ncols=4, fontsize=8, loc="upper right")
    a, i = month_mean(absence), month_mean(illness)
    bottom.plot([m for m, _ in a], [v * 100 for _, v in a], color=ORANGE, lw=2, label="absence")
    bottom.plot([m for m, _ in i], [v * 100 for _, v in i], color=SKY, lw=2, label="illness")
    bottom.axhspan(3.2, 3.4, color=ORANGE, alpha=0.25, label="G1 band, absence (3.2 to 3.4)")
    bottom.axhspan(2.2, 2.6, color=SKY, alpha=0.25, label="G1 band, illness (2.2 to 2.6)")
    bottom.set_title(
        "Weekly absence rate (hourly, North and South) and illness rate (North, South, support), "
        "monthly mean"
    )
    bottom.set_ylabel("% of workers absent in a week")
    bottom.set_ylim(bottom=0)
    bottom.legend(ncols=2, fontsize=8, loc="upper right")
    time_axis(bottom)
    mark_events([top, bottom], events, colours, fig)
    save(plt, fig, "r4_sick_leave_and_absence.png")


def chart_r5(plt: Any, cur: Any, events: list[Row], colours: dict[str, str]) -> None:
    kinds = (
        ("promotion", ORANGE),
        ("transfer, support to AI team", SKY),
        ("transfer, other to AI team", NAVY),
        ("transfer, elsewhere", GREY),
    )
    rows = rows_of(
        cur,
        "select event_month_start_date,"
        " case when event_type = 'promotion' then 'promotion'"
        " when from_department_id = 'customer_support' and to_department_id = 'ai_automation'"
        " then 'transfer, support to AI team'"
        " when to_department_id = 'ai_automation' then 'transfer, other to AI team'"
        " else 'transfer, elsewhere' end as kind, count(*)"
        " from mart_fct_lifecycle_event where event_type in ('promotion', 'transfer')"
        " group by 1, 2 order by 1, 2",
    )
    months = sorted({r[0] for r in rows})
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, layout="constrained")
    count = {(r[0], r[1]): int(r[2]) for r in rows}
    top.bar(months, [count.get((m, "promotion"), 0) for m in months], width=22, color=ORANGE)
    headroom(top)
    top.set_title("R5  Promotions per month", pad=14)
    top.set_ylabel("people")
    base: dict[dt.date, int] = defaultdict(int)
    for kind, colour in kinds[1:]:
        values = [count.get((m, kind), 0) for m in months]
        bottom.bar(
            months, values, bottom=[base[m] for m in months], width=22, color=colour, label=kind
        )
        for m, v in zip(months, values, strict=True):
            base[m] += v
    headroom(bottom)
    bottom.set_title("Transfers per month")
    bottom.set_ylabel("people")
    bottom.legend(fontsize=8, loc="upper right")
    time_axis(bottom)
    mark_events([top, bottom], events, colours, fig)
    save(plt, fig, "r5_promotions_and_transfers.png")

    pays = rows_of(
        cur,
        "select case when event_type = 'transfer' and coalesce(" + AI_TEAM + ", false)"
        " then 'transfer into the AI team' when event_type = 'transfer' then 'other transfer'"
        " else event_type end as kind, cast(pay_change_pct as double), event_month_start_date"
        f" from mart_fct_lifecycle_event where pay_change_pct is not null and {EVENT_PERIOD}"
        " order by 1, 3, lifecycle_event_id",
    )
    types = ["salary_adjustment", "promotion", "transfer into the AI team", "other transfer"]
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(13, 5.4), gridspec_kw={"width_ratios": [1, 1.4]}, layout="constrained"
    )
    data = [[r[1] * 100 for r in pays if r[0] == t] for t in types]
    left.boxplot(
        data, tick_labels=[t.replace(" ", "\n", 1) for t in types], showmeans=True, widths=0.5
    )
    for k, values in enumerate(data, start=1):
        left.text(k, left.get_ylim()[1] * 0.97, f"n={len(values):,}", ha="center", fontsize=8)
    left.set_title("R5  Pay change per event, by event type\n(events 1 Jan 2023 to 30 Nov 2026)")
    left.set_ylabel("% of old annual pay (triangle = mean)")
    months = sorted({r[2] for r in pays})
    base: dict[dt.date, int] = defaultdict(int)
    for t, colour in zip(types[1:], (ORANGE, SKY, GREY), strict=True):
        values = [sum(1 for r in pays if r[0] == t and r[2] == m and r[1] > 0) for m in months]
        right.bar(months, values, bottom=[base[m] for m in months], width=22, color=colour, label=t)
        for m, v in zip(months, values, strict=True):
            base[m] += v
    yearly = {
        year: sum(1 for r in pays if r[0] == "salary_adjustment" and r[1] > 0 and r[2].year == year)
        for year in range(2023, 2027)
    }
    review_months = {r[2].month for r in pays if r[0] == "salary_adjustment"}
    when = "all in April" if review_months == {4} else "spread over the year"
    headroom(right, 0.25)
    right.set_title("Raises per month from promotions and transfers (pay increase only)", pad=14)
    right.set_ylabel("events")
    right.legend(fontsize=8, loc="upper left")
    right.text(
        0.99,
        0.97,
        f"Not shown: salary_adjustment raises ({when}), per year\n"
        + ", ".join(f"{y}: {n}" for y, n in yearly.items()),
        transform=right.transAxes,
        ha="right",
        va="top",
        fontsize=8,
        color="#444444",
    )
    time_axis(right)
    mark_events([right], events, colours, fig)
    save(plt, fig, "r5_raises_by_event_type.png")


def rate_series(cur: Any, rate_id: str) -> tuple[list[dt.date], list[float]]:
    """One rate by month, from the same metric and filters as the gate's check."""
    check = truth.RATE_CHECKS[rate_id]
    filters = dict(check.filters)
    scale = 1.0
    if rate_id == "overtime_hours_weekly":
        filters["month_start_date"] = truth.ALL_MONTHS["month_start_date"]  # show the peaks too
    if rate_id == "promotion_rate_annual":
        scale = 12.0  # one month's promotions over its headcount, made yearly
    if check.metric in ("absence_rate_weekly", "illness_absence_rate_weekly"):
        series = month_mean(rows_of(cur, weekly_absence_sql(check.metric, filters)))
        return [m for m, _ in series], [v for _, v in series]
    month = "event_month_start_date" if check.metric == "avg_pay_change_pct" else "month_start_date"
    rows = rows_of(cur, grouped_sql(check.metric, filters, [month], check.exclude))
    pairs = [(r[0], float(r[1]) * scale) for r in rows if r[1] is not None]
    return [m for m, _ in pairs], [v for _, v in pairs]


def chart_rates(plt: Any, cur: Any, conn: Any, events: list[Row]) -> None:
    rates = load(ROOT / "spec" / "scenario.yml")["rates"]
    fig, axes = plt.subplots(5, 2, figsize=(13, 17), layout="constrained")
    for ax, rate in zip(axes.flat, rates, strict=True):
        rid = rate["id"]
        xs, ys = rate_series(cur, rid)
        low, high = rate["benchmark"]["low"], rate["benchmark"]["high"]
        average = truth.rate_value(conn, rid)
        ax.axhspan(low, high, color=GREY, alpha=0.3, label=f"G1 band {low} to {high}")
        if rid == "salary_increase_budget":
            ax.plot(xs, ys, color=NEUTRAL, marker="o", lw=0, label="by month (April only)")
        else:
            ax.plot(xs, ys, color=NEUTRAL, lw=1.4, label="by month")
        ax.axhline(average, color=ORANGE, lw=1.8, label=f"whole-history average {average:.4f}")
        verdict = "inside" if truth.rate_passes(average, rate) else "OUTSIDE"
        title = f"{rid}  [{rate['area']}]  {verdict} its band"
        if rid == "overtime_hours_weekly":
            title += "\n(average is Jan-Oct only; Nov-Dec peaks sit outside it)"
        ax.set_title(title, fontsize=9)
        ax.set_ylabel(rate["unit"], fontsize=7)
        ax.margins(y=0.15)
        ax.legend(fontsize=7, loc="best")
        time_axis(ax)
        for _, date, _s, _t in events:
            ax.axvline(date, color=GREY, ls="--", lw=0.6, alpha=0.5)
        if rid == "quits_hourly_monthly":
            ax.axvspan(dt.date(2025, 1, 1), dt.date(2025, 3, 31), color="#D55E00", alpha=0.08)
            ax.text(
                dt.date(2025, 4, 10),
                ax.get_ylim()[1],
                "South left out of the average (Jan-Mar 2025)",
                fontsize=6.5,
                va="top",
            )
    fig.suptitle(
        "Each rate by month against its G1 band; orange line = whole-history average "
        "(the number G5 checks); grey dashes = company events"
    )
    save(plt, fig, "rates.png")


def draw_all(cur: Any, conn: Any) -> None:
    plt = pyplot()
    colours = palette()
    events = rows_of(
        cur,
        "select company_event_id, event_date, site_id, event_title from mart_dim_company_event"
        " order by event_date, company_event_id",
    )
    chart_r1(plt, cur, events, colours)
    chart_r1_turnover(plt, cur, events, colours)
    chart_r2(plt, cur, events, colours)
    chart_r3(plt, cur, events, colours)
    chart_r4(plt, cur, events, colours)
    chart_r5(plt, cur, events, colours)
    chart_rates(plt, cur, conn, events)
