"""The SQL behind gate G5's planted-fact and rate checks (hr_datagen.truth; docs/phases/P2.md, T1).

Each metric's SQL must compute what the glossary defines. Run on the glossary's hand-made
fixture in DuckDB with its worked example's filters, it must return the worked example's
expected value. These tests need no Snowflake.
"""

import datetime as dt

import duckdb
from hr_datagen import truth
from p2_helpers import FIXTURES, GLOSSARY, SCENARIO, load, report

D = dt.date
JAN_FEB_MONTHS = {"from": D(2025, 1, 1), "to": D(2025, 2, 1)}
JAN_FEB_DAYS = {"from": D(2025, 1, 1), "to": D(2025, 2, 28)}

# Each worked example's WHERE clause in spec/glossary.yml, as filters. The weekly absence rates'
# examples keep every rostered-site row, which the metric's own condition already selects.
WORKED_EXAMPLE_FILTERS = {
    "headcount": {"month_start_date": D(2025, 2, 1)},
    "hires": {"month_start_date": JAN_FEB_MONTHS},
    "voluntary_turnover_rate": {"site_id": "south", "month_start_date": D(2025, 1, 1)},
    "involuntary_turnover_rate": {"month_start_date": JAN_FEB_MONTHS},
    "avg_weekly_overtime_hours": {
        "site_id": "north",
        "pay_basis": "hourly",
        "month_start_date": D(2025, 1, 1),
    },
    "missing_clock_out_rate": {"site_id": "south"},
    "sick_days_per_employee_month": {"month_start_date": D(2025, 1, 1)},
    "absence_rate_weekly": {},
    "illness_absence_rate_weekly": {},
    "vacation_days_per_employee_year": {"month_start_date": JAN_FEB_MONTHS},
    "promotion_rate": {"month_start_date": JAN_FEB_MONTHS},
    "transfers": {"to_department_id": "ai_automation", "event_date": JAN_FEB_DAYS},
    "avg_pay_change_pct": {
        "event_type": "transfer",
        "to_department_id": "ai_automation",
        "event_date": JAN_FEB_DAYS,
    },
}


def fixture_db() -> duckdb.DuckDBPyConnection:
    conn = duckdb.connect()
    for path in sorted(FIXTURES.glob("*.csv")):
        conn.execute(
            f"create table {path.stem} as select * from read_csv_auto('{path}', header=true)"
        )
    return conn


def test_metric_sql_reproduces_worked_examples() -> None:
    metrics = {m["id"]: m for m in load(GLOSSARY)["metrics"]}
    assert set(WORKED_EXAMPLE_FILTERS) == set(truth.METRICS), "every template needs its example"
    errors = []
    for metric_id, filters in WORKED_EXAMPLE_FILTERS.items():
        glossary = metrics[metric_id]
        if truth.METRICS[metric_id].table != glossary["table"]:
            errors.append(
                f"{metric_id}: computed on {truth.METRICS[metric_id].table}, "
                f"the glossary says {glossary['table']}"
            )
            continue
        conn = fixture_db()
        value = truth.run(conn, truth.metric_sql(metric_id, filters))
        expected = glossary["worked_example"]["expected"]
        if value is None or round(value, 4) != round(float(expected), 4):
            errors.append(f"{metric_id}: {value} on the fixture, worked example says {expected}")
    assert not errors, report(errors)


def test_every_fact_and_rate_has_a_check() -> None:
    scenario = load(SCENARIO)
    errors = []
    for fact in scenario["planted_facts"]:
        if fact["metric"] not in truth.METRICS:
            errors.append(f"fact {fact['id']}: no SQL for metric {fact['metric']}")
            continue
        try:
            sql = truth.fact_sql(fact)
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"fact {fact['id']}: {exc}")
            continue
        if not sql.lower().startswith("select ") or ";" in sql:
            errors.append(f"fact {fact['id']}: not one SELECT")
    rate_ids = [r["id"] for r in scenario["rates"]]
    if sorted(rate_ids) != sorted(truth.RATE_CHECKS):
        errors.append(
            f"rate checks {sorted(truth.RATE_CHECKS)} != scenario rates {sorted(rate_ids)}"
        )
    for rate_id, check in truth.RATE_CHECKS.items():
        if check.metric not in truth.METRICS:
            errors.append(f"rate {rate_id}: no SQL for metric {check.metric}")
    # The only planted departure left out of any rate is South's wave (docs/phases/P2.md).
    excluded = {r: c.exclude for r, c in truth.RATE_CHECKS.items() if c.exclude}
    if excluded != {"quits_hourly_monthly": (truth.SOUTH_WAVE,)}:
        errors.append(f"left-out slices differ from the phase spec: {excluded}")
    if len(truth.JAN_TO_OCT) != 40:
        errors.append(f"January to October of 2023-2026 is 40 months, not {len(truth.JAN_TO_OCT)}")
    assert not errors, report(errors)


def test_filters_render() -> None:
    assert truth.literal(D(2025, 3, 10)) == "date '2025-03-10'"
    assert truth.literal(True) == "true"
    assert truth.literal(4012) == "4012"
    assert truth.literal(0.5) == "0.5"
    assert truth.literal("o'brien") == "'o''brien'"
    assert truth.conditions(
        {
            "site_id": "south",
            "department_id": ["a", "b"],
            "month_start_date": {"from": D(2025, 1, 1), "to": D(2025, 2, 1)},
        }
    ) == [
        "site_id = 'south'",
        "department_id in ('a', 'b')",
        "month_start_date between date '2025-01-01' and date '2025-02-01'",
    ]
    metric = truth.METRICS["avg_weekly_overtime_hours"]
    where = truth.where(metric, {"site_id": "north"}, ({"site_id": "south", "pay_basis": "x"},))
    assert where == (
        "pay_basis = 'hourly' and site_id = 'north' and not (site_id = 'south' and pay_basis = 'x')"
    )
    for bad in ({"a": {"from": 1}}, {"a": []}):
        try:
            truth.conditions(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad} should be refused")
    # A left-out slice changes the result: on the fixture, South's January turnover is 0.2857;
    # leaving South out of January and February leaves no resignation at North in January.
    conn = fixture_db()
    sql = truth.metric_sql(
        "voluntary_turnover_rate",
        {"month_start_date": D(2025, 1, 1)},
        ({"site_id": "south"},),
    )
    assert truth.run(conn, sql) == 0.0


def test_tolerance_and_range_checks() -> None:
    fact = {"target": 0.075, "tolerance": {"abs": 0.012}}
    assert truth.fact_passes(0.087, fact) and truth.fact_passes(0.063, fact)
    assert not truth.fact_passes(0.0871, fact) and not truth.fact_passes(None, fact)
    relative = {"target": 200, "tolerance": {"rel": 0.1}}
    assert truth.fact_passes(220, relative) and not truth.fact_passes(221, relative)
    zero = {"target": 0, "tolerance": {"abs": 0.5}}
    assert truth.fact_passes(0, zero) and not truth.fact_passes(1, zero)
    rate = {"benchmark": {"low": 0.011, "high": 0.012}}
    assert truth.rate_passes(0.011, rate) and truth.rate_passes(0.012, rate)
    assert not truth.rate_passes(0.0121, rate) and not truth.rate_passes(None, rate)
    assert abs(truth.RATE_CHECKS["promotion_rate_annual"].scale - 12 / 47) < 1e-12
