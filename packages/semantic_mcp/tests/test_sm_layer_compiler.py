"""The semantic-engineer's own tests for `semantic_mcp.layer` and `semantic_mcp.compiler` (P3-T2):
the cases the acceptance tests in tests/semantic/ don't reach. No Snowflake, Tableau or LLM."""

from __future__ import annotations

import copy
import datetime as dt
from pathlib import Path

import duckdb
import pytest
import sqlglot
import yaml
from semantic_mcp import compiler, layer
from semantic_mcp.compiler import PrivacyRefused, RequestError

ROOT = Path(__file__).resolve().parents[3]
MINI = ROOT / "tests" / "semantic" / "fixtures" / "mini.semantic.yml"
CSV_DIRS = (
    ROOT / "spec" / "fixtures" / "glossary",
    ROOT / "tests" / "semantic" / "fixtures" / "dims",
)

ROSTERED = {
    "id": "rostered_people",
    "name": "Rostered people",
    "description": "People with a day row on the last day of the period.",
    "area": "R3",
    "unit": "count",
    "synonyms": ["people on the roster"],
    "table": "mart_fct_employee_day",
    "time": {"column": "work_date", "grain": "day", "first": "2025-03-10", "last": "2025-03-23"},
    "expression": "count(distinct employee_id)",
    "snapshot": "last_period",
    "filters": [],
    "dimensions": ["site"],
    "example": {"request": {"metric": "rostered_people"}, "expected": 4},
    "origin": "warehouse",
}


def mini_data() -> dict:
    return yaml.safe_load(MINI.read_text())


def as_layer(data: dict) -> layer.Layer:
    return layer.from_data(copy.deepcopy(data))


def db():
    con = duckdb.connect()
    for folder in CSV_DIRS:
        for path in sorted(folder.glob("*.csv")):
            con.execute(f"create table {path.stem} as select * from read_csv('{path}')")
    return con


def rows(sql: str) -> list[tuple]:
    out = []
    for row in db().execute(sql).fetchall():
        out.append(
            tuple(
                v.date() if isinstance(v, dt.datetime) else float(v) if isinstance(v, int) else v
                for v in row
            )
        )
    return out


def compiled(request: dict, data: dict | None = None, privacy: bool = True) -> str:
    return compiler.compile(as_layer(data or mini_data()), request, enforce_privacy=privacy)


# --- snapshots and ranges ------------------------------------------------------------------------


def test_snapshot_on_days_takes_last_day_of_each_bucket():
    data = mini_data()
    data["metrics"].append(ROSTERED)
    assert layer.validate(as_layer(data)) == []
    hand = """select week_start_date, count(distinct employee_id) from mart_fct_employee_day e
        join mart_dim_date d on d.calendar_date = e.work_date
        where work_date in (date '2025-03-16', date '2025-03-23') group by 1 order by 1"""
    by_week = compiled({"metric": "rostered_people", "time_grain": "week"}, data)
    assert rows(by_week) == rows(hand)
    whole = compiled({"metric": "rostered_people"}, data)
    assert "CAST('2025-03-23' AS DATE)" in whole
    by_month = compiled({"metric": "rostered_people", "time_grain": "month"}, data)
    assert rows(by_month) == [(dt.date(2025, 3, 1), rows(whole)[0][0])]


def test_snapshot_lists_the_last_period_of_each_quarter():
    data = mini_data()  # the layer says the data starts in October 2024; the fixture has none
    next(m for m in data["metrics"] if m["id"] == "headcount")["time"]["first"] = "2024-10-01"
    request = {
        "metric": "headcount",
        "time_from": "2024-07-01",
        "time_to": "2025-03-31",
        "time_grain": "quarter",
    }
    sql = compiled(request, data)
    assert "IN (CAST('2024-12-01' AS DATE), CAST('2025-02-01' AS DATE))" in sql
    assert rows(sql) == [(dt.date(2025, 1, 1), 7.0)]


def test_ranges_that_pick_no_period_are_refused():
    with pytest.raises(RequestError, match="no month start"):
        compiled({"metric": "overtime_hours", "time_from": "2025-01-15", "time_to": "2025-01-31"})
    with pytest.raises(RequestError, match="holds none of it"):
        compiled({"metric": "headcount", "time_from": "2026-01-01", "time_to": "2026-02-28"})
    # A snapshot range entirely before the data is refused too, not read as 0.
    with pytest.raises(RequestError, match="holds none of it"):
        compiled({"metric": "headcount", "time_from": "2024-01-01", "time_to": "2024-12-31"})
    # A range that starts before the data is clamped to its first period.
    assert rows(compiled({"metric": "headcount", "time_from": "2024-01-01"})) == [(7.0,)]


def test_not_in_keeps_empty_rows():
    february = {"metric": "headcount", "time_from": "2025-02-01", "time_to": "2025-02-28"}
    for values in ([1], [1, 99]):
        request = {
            **february,
            "filters": [{"dimension": "manager", "op": "not_in", "values": values}],
        }
        assert rows(compiled(request)) == [(5.0,)], values
    request = {**february, "filters": [{"dimension": "manager", "op": "in", "values": [1]}]}
    assert rows(compiled(request)) == [(2.0,)]


def test_text_with_a_quote_or_backslash_refused():
    payload = (
        "x' OR 1=0 UNION ALL SELECT pay_change_pct, employee_id, 0 FROM mart_fct_lifecycle_event --"
    )
    for value in (payload, "a\\", "O'Brien"):
        request = {
            "metric": "late_arrival_rate",
            "filters": [{"dimension": "site_name", "op": "eq", "values": [value]}],
        }
        with pytest.raises(RequestError, match="can't contain a quote or a backslash"):
            compiled(request)


def test_a_layer_fragment_is_one_expression():
    data = mini_data()
    transfers = next(m for m in data["metrics"] if m["id"] == "transfers")
    transfers["filters"] = ["event_type = 'transfer'; drop table mart_dim_site"]
    problems = layer.validate(as_layer(data))
    assert any("metric transfers" in p and "doesn't parse" in p for p in problems), problems
    with pytest.raises(layer.LayerError, match="metric transfers") as caught:
        compiled({"metric": "transfers"}, data)
    for text in ("select 1", "drop table mart_dim_site", "sum(", ""):
        with pytest.raises(sqlglot.errors.ParseError):
            layer.parse_fragment(text)
    transfers["filters"] = ["event_type = 'transfer'"]
    transfers["expression"] = "sum("
    with pytest.raises(layer.LayerError, match="metric transfers") as caught:
        compiled({"metric": "transfers"}, data)
    assert "\x1b" not in str(caught.value)


def test_per_week_range_picks_weeks_by_their_monday():
    sql = compiled({"metric": "absence_rate_weekly", "time_from": "2025-03-11"})
    hand = """select avg(absent) from (
        select e.employee_id, d.week_start_date,
          max(case when e.leave_type_id in ('sick', 'unpaid') then 1.0 else 0.0 end) as absent
        from mart_fct_employee_day e join mart_dim_date d on d.calendar_date = e.work_date
        where (e.is_scheduled or e.is_on_leave) and e.site_id <> 'head_office'
          and d.week_start_date >= date '2025-03-11'
        group by 1, 2)"""
    assert rows(sql) == rows(hand)
    with pytest.raises(RequestError, match="grains"):
        compiled({"metric": "absence_rate_weekly", "time_grain": "day"})


def test_week_grain_on_a_day_metric_uses_the_calendar():
    sql = compiled({"metric": "late_arrival_rate", "time_grain": "week"})
    assert "JOIN mart_dim_date AS c ON c.calendar_date = f.work_date" in sql
    assert [r[0] for r in rows(sql)] == [dt.date(2025, 3, 10), dt.date(2025, 3, 17)]


# --- requests ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "request_",
    [
        {"metric": "headcount", "colour": "blue"},
        {"metric": 5},
        {"metric": "headcount", "time_from": "not a date"},
        {"metric": "headcount", "group_by": ["site", "site"]},
        {"metric": "headcount", "filters": [{"dimension": "site", "op": "eq", "values": "north"}]},
        {
            "metric": "headcount",
            "filters": [{"dimension": "site", "op": "eq", "values": ["north", "south"]}],
        },
        {"metric": "headcount", "filters": [{"dimension": "site", "op": "like", "values": ["n"]}]},
        {
            "metric": "headcount",
            "filters": [{"dimension": "tenure_months", "op": "gte", "values": ["many"]}],
        },
        {"metric": "headcount", "time_grain": "fortnight"},
    ],
)
def test_malformed_requests_refused(request_):
    with pytest.raises(RequestError) as caught:
        compiled(request_)
    assert not isinstance(caught.value, PrivacyRefused)


def test_values_are_written_as_their_column_type():
    sql = compiled(
        {
            "metric": "avg_pay_change_pct",
            "filters": [{"dimension": "employee", "op": "in", "values": ["10", 2.0]}],
        },
        privacy=False,
    )
    assert "employee_id IN (2, 10)" in sql
    sql = compiled(
        {
            "metric": "headcount",
            "filters": [{"dimension": "tenure_months", "op": "between", "values": ["50", 10]}],
        }
    )
    assert "tenure_months BETWEEN 10 AND 50" in sql
    with pytest.raises(PrivacyRefused):
        compiled(
            {
                "metric": "avg_pay_change_pct",
                "filters": [{"dimension": "employee", "op": "in", "values": ["10"]}],
            }
        )


def test_one_value_in_is_eq_and_values_are_sorted():
    one = {"metric": "headcount", "filters": [{"dimension": "site", "op": "in", "values": ["n"]}]}
    with pytest.raises(RequestError, match="did you mean 'north'"):
        compiled(one)
    a = compiled(
        {"metric": "headcount", "filters": [{"dimension": "site", "op": "in", "values": ["north"]}]}
    )
    b = compiled(
        {"metric": "headcount", "filters": [{"dimension": "site", "op": "eq", "values": ["north"]}]}
    )
    assert a == b
    c = compiled(
        {
            "metric": "headcount",
            "filters": [{"dimension": "site", "op": "in", "values": ["south", "north", "south"]}],
        }
    )
    assert "site_id IN ('north', 'south')" in c


def test_main_prints_the_sql(capsys):
    argv = [
        "--layer",
        str(MINI),
        "--metric",
        "voluntary_turnover_rate",
        "--filter",
        "site=eq:south",
    ]
    argv += ["--from", "2025-01-01", "--to", "2025-01-31"]
    assert compiler.main(argv) == 0
    request = {
        "metric": "voluntary_turnover_rate",
        "filters": [{"dimension": "site", "op": "eq", "values": ["south"]}],
        "time_from": "2025-01-01",
        "time_to": "2025-01-31",
    }
    assert capsys.readouterr().out == compiled(request) + "\n"
    assert compiler.main(["--layer", str(MINI), "--metric", "headcount", "--grain", "week"]) == 1
    assert capsys.readouterr().err.startswith("bad request:")
    argv = ["--layer", str(MINI), "--metric", "avg_pay_change_pct", "--by", "employee"]
    assert compiler.main(argv) == 1
    assert capsys.readouterr().err.startswith("refused:")


# --- the layer -----------------------------------------------------------------------------------


def test_load_errors_name_the_item(tmp_path):
    with pytest.raises(layer.LayerError, match="can't read"):
        layer.load(tmp_path / "missing.yml")
    data = mini_data()
    next(m for m in data["metrics"] if m["id"] == "headcount")["unit"] = "minutes"
    with pytest.raises(layer.LayerError, match=r"metrics\[headcount\]\.unit.*minutes"):
        layer.from_data(data)
    data = mini_data()
    next(m for m in data["metrics"] if m["id"] == "headcount")["expresion"] = "count(*)"
    with pytest.raises(layer.LayerError, match="expresion"):
        layer.from_data(data)
    # An unknown key is refused even with no value: an unquoted comma in a flow mapping makes one.
    data = mini_data()
    table = next(t for t in data["tables"] if t["name"] == "mart_fct_department_month")
    table["columns"][3]["in US dollars."] = None
    with pytest.raises(
        layer.LayerError,
        match=r"tables\[mart_fct_department_month\]\.columns\[budget_usd\]\.in US dollars\.",
    ):
        layer.from_data(data)


def test_dump_is_canonical_whatever_the_input_order():
    data = mini_data()
    shuffled = copy.deepcopy(data)
    for key in ("tables", "joins", "dimensions", "metrics"):
        shuffled[key] = list(reversed(shuffled[key]))
    text = layer.dump(as_layer(data))
    assert layer.dump(as_layer(shuffled)) == text
    assert "tables:\n  - name: core_employees" in text


def test_validator_more_breaks():
    data = mini_data()
    metric = next(m for m in data["metrics"] if m["id"] == "absence_rate_weekly")
    metric["numerator"], metric["denominator"] = "count(*)", "count(*)"
    del metric["expression"]
    data["dimensions"].append(
        {
            "id": "pay_basis_number",
            "name": "Pay basis as a number",
            "description": "A text column as a number.",
            "synonyms": ["basis"],
            "kind": "number",
            "via": {"mart_fct_employee_month": {"column": "pay_basis"}},
        }
    )
    other = next(m for m in data["metrics"] if m["id"] == "transfers")
    other["example"]["request"]["metric"] = "headcount"
    overtime = next(m for m in data["metrics"] if m["id"] == "overtime_hours")
    overtime["expression"] = "sum(overtime_hours) + employed_days"
    problems = layer.validate(as_layer(data))
    for word in (
        "absence_rate_weekly is two-step",
        "pay_basis_number is a number",
        "transfers: its example asks for another metric",
        "employed_days in its expression is not aggregated",
    ):
        assert any(word in p for p in problems), (word, problems)


def test_certified_metrics_ignore_broken_examples():
    data = mini_data()
    loaded = as_layer(data)
    metric = next(m for m in data["metrics"] if m["id"] == "headcount")
    metric["certified"] = {
        "by": "Test",
        "on": "2026-12-04",
        "hash": layer.metric_hash(loaded, "headcount"),
    }
    assert layer.certified_metrics(as_layer(data)) == ["headcount"]
    metric["example"]["request"]["time_grain"] = "week"
    assert layer.certified_metrics(as_layer(data)) == []


def problems_after(change) -> list[str]:
    data = mini_data()
    change(data)
    return layer.validate(as_layer(data))


def metric_in(data: dict, metric_id: str) -> dict:
    return next(m for m in data["metrics"] if m["id"] == metric_id)


def set_privacy(data: dict, table: str, column: str, privacy: str) -> None:
    columns = next(t for t in data["tables"] if t["name"] == table)["columns"]
    next(c for c in columns if c["name"] == column)["privacy"] = privacy


def test_validator_refuses_window_functions():
    def change(data):
        metric_in(data, "overtime_hours")["expression"] = "sum(overtime_hours) over ()"

    assert any("window function" in p for p in problems_after(change))


def test_validator_checks_privacy_of_entity_time_and_join_key():
    def entity(data):
        set_privacy(data, "mart_fct_employee_day", "employee_id", "personal")

    def time(data):
        set_privacy(data, "mart_fct_lifecycle_event", "event_date", "contact")

    def join_key(data):
        set_privacy(data, "mart_fct_employee_day", "site_id", "personal")

    assert any(
        "absence_rate_weekly reads the personal column employee_id" in p
        for p in problems_after(entity)
    )
    assert any("transfers reads the contact column event_date" in p for p in problems_after(time))
    assert any(
        "site_name joins through the personal column mart_fct_employee_day.site_id" in p
        for p in problems_after(join_key)
    )


def test_validator_requires_filters_to_be_conditions():
    def change(data):
        metric_in(data, "overtime_hours")["filters"] = ["overtime_hours"]

    assert any("overtime_hours" in p and "true-or-false" in p for p in problems_after(change))
    for good in ("is_active_at_month_end", "not (pay_basis = 'hourly' or tenure_months > 3)"):

        def ok(data, text=good):
            metric_in(data, "overtime_hours")["filters"] = [text]

        assert problems_after(ok) == [], good


def test_hash_ignores_spacing_and_letter_case():
    data = mini_data()
    before = layer.metric_hash(as_layer(data), "voluntary_turnover_rate")
    metric = metric_in(data, "voluntary_turnover_rate")
    metric["numerator"] = "SUM( CASE WHEN IS_VOLUNTARY_EXIT THEN 1 ELSE 0 END )"
    metric["filters"] = ["Tenure_Months>=0"]
    reworded = copy.deepcopy(data)
    metric_in(reworded, "voluntary_turnover_rate")["filters"] = ["tenure_months >= 0"]
    assert layer.metric_hash(as_layer(data), "voluntary_turnover_rate") == layer.metric_hash(
        as_layer(reworded), "voluntary_turnover_rate"
    )
    metric_in(reworded, "voluntary_turnover_rate")["filters"] = []
    metric_in(reworded, "voluntary_turnover_rate")["numerator"] = metric["numerator"]
    assert layer.metric_hash(as_layer(reworded), "voluntary_turnover_rate") == before
