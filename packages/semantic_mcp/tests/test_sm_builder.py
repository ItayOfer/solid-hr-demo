"""The semantic-engineer's own tests for introspection, the draft, the build and validate (P3-T5):
the rules on a small made-up schema, and the cases the acceptance tests in tests/semantic/ don't
reach. No Snowflake, Tableau or LLM."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest
import yaml
from semantic_mcp import build, draft, layer, validate
from semantic_mcp.introspect import dbt as introspect_dbt
from semantic_mcp.introspect import warehouse as introspect_warehouse

ROOT = Path(__file__).resolve().parents[3]

# --- a small made-up client ----------------------------------------------------------------------


def column(name, type_, comment, **extra):
    return {"name": name, "type": type_, "nullable": True, "comment": comment, **extra}


WAREHOUSE = {
    "version": 1,
    "tables": [
        {
            "name": "core_people",
            "kind": "table",
            "comment": "One row per person.",
            "columns": [
                column("person_id", "NUMBER(38,0)", "Person number."),
                column("first_name", "VARCHAR", "Given name."),
                column("contact", "VARCHAR", "Work email address."),
                column("dob", "DATE", "Date of birth."),
                column("salary_usd", "NUMBER(12,2)", "Yearly salary."),
                column("pay_plan_id", "NUMBER(38,0)", "The pay plan."),
            ],
        },
        {
            "name": "mart_dim_date",
            "kind": "table",
            "comment": "Calendar.",
            "row_count": 90,
            "columns": [
                column("calendar_date", "DATE", "The day.", first="2025-01-01", last="2025-03-31"),
                column("week_start_date", "DATE", "Monday.", first="2024-12-30", last="2025-03-31"),
            ],
        },
        {
            "name": "mart_dim_unit",
            "kind": "table",
            "comment": "Units.",
            "row_count": 2,
            "columns": [
                column("unit_id", "VARCHAR", "Unit id.", values=["east", "west"]),
                column("unit_name", "VARCHAR", "Unit name.", values=["East wing", "West wing"]),
                column("region", "VARCHAR", "Region.", values=["coast"]),
                column("floor_level", "NUMBER(38,0)", "Floor."),
            ],
            "rows": [
                {"unit_id": "east", "unit_name": "East wing", "region": "coast"},
                {"unit_id": "west", "unit_name": "West wing", "region": "coast"},
            ],
        },
        {
            "name": "mart_fct_person_month",
            "kind": "table",
            "comment": "One row per person per month.",
            "row_count": 10,
            "columns": [
                column("person_id", "NUMBER(38,0)", "Who."),
                column(
                    "month_start_date",
                    "DATE",
                    "Month.",
                    first="2025-01-01",
                    last="2025-02-01",
                    month_starts_only=True,
                ),
                column("unit_id", "VARCHAR", "Unit at month end.", values=["east", "west"]),
                column(
                    "pay_basis", "VARCHAR", "hourly or salaried.", values=["hourly", "salaried"]
                ),
                column("is_active_at_month_end", "BOOLEAN", "Employed at month end."),
                column("tenure_months", "NUMBER(38,0)", "Months since hire."),
                column("worked_hours", "NUMBER(8,2)", "Hours worked."),
                column("late_minutes", "NUMBER(38,0)", "Minutes late."),
                column("pay_usd", "NUMBER(12,2)", "Pay this month."),
                column("annualized_pay_usd", "NUMBER(12,2)", "Yearly pay."),
            ],
        },
        {
            "name": "mart_fct_unit_month",
            "kind": "table",
            "comment": "One row per unit per month.",
            "row_count": 4,
            "columns": [
                column("unit_id", "VARCHAR", "The unit.", values=["east", "west"]),
                column(
                    "month_start_date",
                    "DATE",
                    "Month.",
                    first="2025-01-01",
                    last="2025-02-01",
                    month_starts_only=True,
                ),
                column("pay_cost_usd", "NUMBER(12,2)", "Pay cost of the unit."),
            ],
        },
    ],
}


def model(name, columns, depends_on=(), tests=()):
    return {
        "name": name,
        "description": f"{name} from dbt.",
        "materialized": "table",
        "depends_on": list(depends_on),
        "sources": [],
        "columns": [{"name": c, "description": "", "tests": t} for c, t in columns],
        "tests": list(tests),
    }


def rel(to, field):
    return [{"name": "relationships", "to": to, "field": field}]


UNIQUE = [{"name": "unique"}]
DBT = {
    "version": 1,
    "models": [
        model("core_people", [("person_id", UNIQUE)]),
        model("mart_dim_date", [("calendar_date", UNIQUE)]),
        model("mart_dim_unit", [("unit_id", UNIQUE)]),
        model(
            "mart_fct_person_month",
            [
                ("person_id", []),
                ("month_start_date", []),
                ("unit_id", rel("mart_dim_unit", "unit_id")),
            ],
            depends_on=["core_people"],
            tests=[
                {
                    "name": "unique",
                    "column_name": "coalesce(to_varchar(person_id), '') || '|' || "
                    "coalesce(to_varchar(month_start_date), '')",
                }
            ],
        ),
        model(
            "mart_fct_unit_month",
            [("unit_id", rel("mart_dim_unit", "unit_id")), ("month_start_date", [])],
            depends_on=["mart_fct_person_month"],
        ),
    ],
    "singular_tests": [],
}

GLOSSARY = {
    "version": 1,
    "metrics": [
        {
            "id": "people",
            "name": "People",
            "area": "R1",
            "definition": "People employed on the last day of the month. For a period of several "
            "months, the last month's number.",
            "table": "mart_fct_person_month",
            "filters": ["Everyone counts."],
            "unit": "count",
            "worked_example": {
                "question": "How many people did the East wing have at the end of February?",
                "sql": "select count(*) from mart_fct_person_month "
                "where month_start_date = date '2025-02-01' and is_active_at_month_end "
                "and unit_id = 'east'",
                "expected": 1,
            },
        },
        {
            "id": "hourly_hours",
            "name": "Hours per hourly person",
            "area": "R3",
            "definition": "Hours an hourly person works in a month.",
            "table": "mart_fct_person_month",
            "filters": ["Hourly people only (pay_basis = 'hourly'), always."],
            "grain": "month, by unit or pay basis (month-end placement)",
            "unit": "hours",
            "worked_example": {
                "question": "How many hours did hourly people work in January?",
                "sql": "select sum(worked_hours) / count(*) from mart_fct_person_month "
                "where pay_basis = 'hourly' and month_start_date = date '2025-01-01'",
                "expected": 8,
            },
        },
        {
            "id": "average_pay",
            "name": "Average pay",
            "area": "R5",
            "definition": "Average monthly pay. Usually filtered to one unit.",
            "table": "mart_fct_person_month",
            "filters": [],
            "unit": "usd",
            "worked_example": {
                "question": "What was average pay?",
                "sql": "select avg(pay_usd) from mart_fct_person_month "
                "where unit_id = 'west' and tenure_months >= 12",
                "expected": 100,
            },
        },
    ],
}


@pytest.fixture
def config(tmp_path) -> build.Config:
    data = {
        "version": 1,
        "name": "made_up",
        "description": "A made-up client.",
        "warehouse": {
            "database": "DB",
            "schema": "SCHEMA",
            "queryable_prefix": "mart_",
            "calendar": {
                "table": "mart_dim_date",
                "date": "calendar_date",
                "week_start": "week_start_date",
            },
        },
        "layers": {"core": "core_", "mart": "mart_"},
        "fact_prefix": "mart_fct_",
        "dimension_prefix": "mart_dim_",
        "privacy": {"person_column": "person_id", "min_group_size": 5},
        "max_category_values": 50,
        "inputs": {"warehouse": "warehouse.json", "dbt": "dbt.json"},
        "glossary": "glossary.yml",
        "vocabularies": ["hr"],
        "corrections": "corrections.yml",
        "certifications": "certifications.yml",
        "output": {"layer": "out.semantic.yml", "review": "review.md"},
    }
    (tmp_path / "build.yml").write_text(yaml.safe_dump(data))
    (tmp_path / "warehouse.json").write_text(json.dumps(WAREHOUSE))
    (tmp_path / "dbt.json").write_text(json.dumps(DBT))
    (tmp_path / "glossary.yml").write_text(yaml.safe_dump(GLOSSARY))
    return build.load_config(tmp_path / "build.yml")


def drafted(config) -> draft.Draft:
    vocabulary = draft.load_vocabulary(["hr"])
    return draft.draft(config, WAREHOUSE, DBT, GLOSSARY, vocabulary)


def metric(data, metric_id):
    return next(m for m in data["metrics"] if m["id"] == metric_id)


# --- privacy -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "kind", "comment", "person", "want"),
    [
        ("first_name", "text", "Given name.", True, "personal"),
        ("dob", "date", "Date of birth.", True, "personal"),
        ("gender", "text", "Self-reported.", True, "personal"),
        ("contact", "text", "Work email address.", True, "contact"),
        ("phone_number", "text", "A number.", True, "contact"),
        ("salary_usd", "number", "", True, "pay"),
        ("hourly_rate_usd", "number", "", True, "pay"),
        ("pay_change_pct", "number", "", True, "pay"),
        ("pay_cost_usd", "number", "Pay cost of the unit.", False, "none"),
        ("pay_basis", "text", "hourly or salaried.", True, "none"),
        ("compensation_id", "number", "Id.", True, "none"),
        ("site_name", "text", "Display name.", False, "none"),
        ("turnover_rate", "number", "", True, "none"),
    ],
)
def test_column_privacy(name, kind, comment, person, want):
    assert draft.column_privacy(name, kind, comment, person) == want


# --- the draft -----------------------------------------------------------------------------------


def test_draft_tables_keys_lineage_and_privacy(config):
    data = drafted(config).data
    tables = {t["name"]: t for t in data["tables"]}
    assert tables["mart_fct_person_month"]["primary_key"] == ["person_id", "month_start_date"]
    assert tables["core_people"]["feeds"] == ["mart_fct_person_month"]
    assert tables["mart_fct_unit_month"]["built_from"] == ["mart_fct_person_month"]
    privacy = {(t["name"], c["name"]): c["privacy"] for t in data["tables"] for c in t["columns"]}
    assert privacy[("core_people", "first_name")] == "personal"
    assert privacy[("core_people", "contact")] == "contact"
    assert privacy[("core_people", "pay_plan_id")] == "none"
    assert privacy[("mart_fct_person_month", "pay_usd")] == "pay"
    assert privacy[("mart_fct_unit_month", "pay_cost_usd")] == "none"
    assert data["joins"] == [
        {"from": "mart_fct_person_month.unit_id", "to": "mart_dim_unit.unit_id"},
        {"from": "mart_fct_unit_month.unit_id", "to": "mart_dim_unit.unit_id"},
    ]
    assert data["warehouse"]["data_through"] == dt.date(2025, 2, 28)


def test_draft_dimensions(config):
    dimensions = {d["id"]: d for d in drafted(config).data["dimensions"]}
    unit = dimensions["unit"]
    assert unit["values"] == [
        {"value": "east", "label": "East wing"},
        {"value": "west", "label": "West wing"},
    ]
    assert dimensions["region"]["via"]["mart_fct_person_month"] == {
        "column": "unit_id",
        "attribute": "mart_dim_unit.region",
    }
    assert dimensions["tenure_months"]["kind"] == "number"
    assert dimensions["floor_level"]["kind"] == "number"
    assert dimensions["pay_basis"]["values"][0] == {"value": "hourly", "label": "hourly"}
    assert "person" not in dimensions and "person_id" not in dimensions
    assert "late_minutes" not in dimensions
    for dimension in dimensions.values():
        assert dimension["synonyms"], dimension["id"]


def test_draft_glossary_rules(config):
    data = drafted(config).data
    people = metric(data, "people")
    assert people["snapshot"] == "last_period"
    assert people["filters"] == ["is_active_at_month_end"]
    assert people["example"]["request"] == {
        "metric": "people",
        "filters": [{"dimension": "unit", "op": "eq", "values": ["east"]}],
        "time_from": dt.date(2025, 2, 1),
        "time_to": dt.date(2025, 2, 28),
    }
    # No grain given: the only flag lists every dimension as outside it.
    assert len(people["flags"]) == 1
    assert people["flags"][0].startswith("Dimensions outside the glossary's grain (none")

    hourly = metric(data, "hourly_hours")
    assert (hourly["numerator"], hourly["denominator"]) == ("sum(worked_hours)", "count(*)")
    assert hourly["filters"] == ["pay_basis = 'hourly'"]  # "always" beats the question
    assert "filters" not in hourly["example"]["request"]
    assert "snapshot" not in hourly

    pay = metric(data, "average_pay")
    # "Usually filtered to one unit" makes the unit a request filter; nothing mentions tenure,
    # so it is built in and flagged; the pay column gets its not-null filter.
    assert pay["example"]["request"]["filters"] == [
        {"dimension": "unit", "op": "eq", "values": ["west"]}
    ]
    assert pay["filters"] == ["tenure_months >= 12", "pay_usd is not null"]
    assert any("tenure_months" in flag for flag in pay["flags"])


def test_draft_flags_dimensions_outside_the_grain(config):
    result = drafted(config)
    hourly = metric(result.data, "hourly_hours")
    # Every reachable dimension stays allowed; the ones the grain doesn't name are flagged.
    assert {"unit", "pay_basis", "region", "tenure_months"} <= set(hourly["dimensions"])
    assert result.outside_grain["hourly_hours"] == ["floor_level", "region", "tenure_months"]
    assert any(
        f.startswith("Dimensions outside the glossary's grain") and "floor_level, region" in f
        for f in hourly["flags"]
    )
    # No grain names no breakdown: every dimension is outside it (fail safe).
    assert result.outside_grain["people"] == metric(result.data, "people")["dimensions"]


@pytest.mark.parametrize(
    ("grain", "outside"),
    [
        ("By unit or pay basis", ["floor_level", "region", "tenure_months"]),
        ("month, per unit", ["floor_level", "pay_basis", "region", "tenure_months"]),
        ("month", ["floor_level", "pay_basis", "region", "tenure_months", "unit"]),
        ("", ["floor_level", "pay_basis", "region", "tenure_months", "unit"]),
    ],
)
def test_grain_rule_fails_safe(config, grain, outside):
    drafter = draft.Drafter(
        config, draft.Schema(config, WAREHOUSE, DBT), GLOSSARY, draft.load_vocabulary(["hr"])
    )
    drafter.draft_dimensions()
    dimensions = drafter.dimensions_for("mart_fct_person_month")
    assert drafter.outside_grain({"grain": grain}, dimensions) == outside


def test_draft_flags_a_fact_with_earlier_history(config):
    warehouse = json.loads(json.dumps(WAREHOUSE))
    unit_month = next(t for t in warehouse["tables"] if t["name"] == "mart_fct_unit_month")
    unit_month["columns"][1]["first"] = "2020-01-01"
    result = draft.draft(config, warehouse, DBT, GLOSSARY, draft.load_vocabulary(["hr"]))
    flagged = metric(result.data, "sum_pay_cost_usd")["flags"]
    assert any(f.startswith("Data may be incomplete before 2025-01-01") for f in flagged)
    assert "mart_fct_unit_month" in result.table_notes
    assert not any("incomplete" in f for f in metric(result.data, "people")["flags"])


@pytest.mark.parametrize(
    ("definition", "formula", "snapshot", "flagged"),
    [
        (
            "People on the last day of the month; the last month's number for longer periods.",
            "",
            True,
            False,
        ),
        ("People at the end of the month.", "", True, True),
        ("People at the end of the month. Over several months it is the average.", "", True, True),
        ("The share who left. Over several months it is one ratio.", "", False, False),
        ("People employed.", "count where is_active_at_month_end", False, False),
    ],
)
def test_snapshot_words(config, definition, formula, snapshot, flagged):
    drafter = draft.Drafter(
        config,
        draft.Schema(config, WAREHOUSE, DBT),
        GLOSSARY,
        draft.load_vocabulary(["hr"]),
    )
    reader = draft.GlossaryReader(drafter)
    flags: list[str] = []
    item = {"definition": definition, "formula": formula}
    got = reader.snapshot(item, {"grain": "month"}, flags)
    assert (got, bool(flags)) == (snapshot, flagged)


def test_draft_warehouse_metrics(config):
    data = drafted(config).data
    ids = {m["id"] for m in data["metrics"] if m["origin"] == "warehouse"}
    assert {"sum_worked_hours", "sum_pay_usd", "sum_pay_cost_usd"} <= ids
    assert {"person_month_count", "unit_month_count"} <= ids
    assert "sum_annualized_pay_usd" not in ids and "sum_late_minutes" not in ids
    for metric_id in ids:
        assert metric(data, metric_id)["flags"][0].startswith("Not in the glossary")
    assert metric(data, "sum_pay_usd")["filters"] == ["pay_usd is not null"]


def test_draft_is_deterministic_and_valid(config):
    first = layer.dump(layer.from_data(drafted(config).data))
    second = layer.dump(layer.from_data(drafted(config).data))
    assert first == second
    assert layer.validate(layer.from_data(drafted(config).data)) == []


def test_vocabulary_prefers_longer_terms():
    vocabulary = draft.load_vocabulary(["hr"])
    found = vocabulary.synonyms("Overtime hours")
    assert "extra hours" in found
    assert not any("hours hours" in s for s in found)
    assert vocabulary.area("sum_unpaid_leave_days", "employee_month") == "R4"


# --- corrections and certifications --------------------------------------------------------------


def test_corrections_set_drop_add():
    data = {
        "metrics": [{"id": "a", "unit": "count", "synonyms": ["x"], "dimensions": ["d"]}],
        "dimensions": [{"id": "d", "name": "D"}],
    }
    build.apply_correction(
        data, {"target": "metrics.a.snapshot", "set": "last_period", "reason": "r"}
    )
    build.apply_correction(data, {"target": "metrics.a.synonyms", "add": "y", "reason": "r"})
    build.apply_correction(data, {"target": "dimensions.d", "drop": True, "reason": "r"})
    build.apply_correction(data, {"target": "metrics", "add": {"id": "b"}, "reason": "r"})
    assert data["metrics"][0]["snapshot"] == "last_period"
    assert data["metrics"][0]["synonyms"] == ["x", "y"]
    assert data["metrics"][0]["dimensions"] == []
    assert data["dimensions"] == []
    assert data["metrics"][1] == {"id": "b"}


@pytest.mark.parametrize(
    "correction",
    [
        {"target": "metrics.nope.unit", "set": "count", "reason": "r"},
        {"target": "metrics.a.unit", "set": "count", "reason": "r"},
        {"target": "metrics.a.synonyms", "add": "x", "reason": "r"},
        {"target": "metrics", "add": {"id": "a"}, "reason": "r"},
        {"target": "metrics.a.snapshot", "drop": True, "reason": "r"},
        {"target": "metrics.a.unit", "set": "days"},
        {"target": "metrics.a.unit", "set": "days", "drop": True, "reason": "r"},
        {"target": "nothing", "add": 1, "reason": "r"},
    ],
)
def test_corrections_refused(correction):
    data = {"metrics": [{"id": "a", "unit": "count", "synonyms": ["x"]}]}
    with pytest.raises(build.CorrectionError):
        build.apply_correction(data, correction)


def test_build_writes_checks_and_certifies(config, tmp_path):
    folder = config.folder
    assert build.main(["--config", str(folder / "build.yml")]) == 0
    assert build.main(["--config", str(folder / "build.yml"), "--check"]) == 0
    review = (folder / "review.md").read_text()
    assert "### `people`: People" in review and "## Privacy" in review
    loaded = layer.load(folder / "out.semantic.yml")
    hashed = layer.metric_hash(loaded, "people")
    (folder / "certifications.yml").write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "certifications": {"people": {"by": "T", "on": "2026-12-04", "hash": hashed}},
            }
        )
    )
    assert build.main(["--config", str(folder / "build.yml"), "--check"]) == 1
    assert build.main(["--config", str(folder / "build.yml")]) == 0
    assert layer.certified_metrics(layer.load(folder / "out.semantic.yml")) == ["people"]
    (folder / "corrections.yml").write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "corrections": [{"target": "metrics.people.unit", "set": "count", "reason": "r"}],
            }
        )
    )
    assert build.main(["--config", str(folder / "build.yml")]) == 1
    out = tmp_path / "out"
    assert (
        build.main(["--config", str(folder / "build.yml"), "--no-corrections", "--out", str(out)])
        == 0
    )
    assert (out / "out.semantic.yml").exists() and (out / "review.md").exists()


def test_build_refuses_a_missing_config(tmp_path):
    assert build.main(["--config", str(tmp_path / "missing.yml")]) == 1


# --- validate ------------------------------------------------------------------------------------


def test_fixture_backend_makes_a_calendar(tmp_path):
    (tmp_path / "facts.csv").write_text("work_date,n\n2025-03-09,1\n2025-03-10,2\n")
    loaded = layer.load(ROOT / "tests" / "semantic" / "fixtures" / "mini.semantic.yml")
    backend = validate.fixture_backend(loaded, [tmp_path])
    try:
        row = backend.connection.execute(
            "select week_start_date from mart_dim_date where calendar_date = date '2025-03-09'"
        ).fetchone()
    finally:
        backend.close()
    assert row[0] == dt.date(2025, 3, 3)


def test_validate_modes_on_the_mini_layer(capsys):
    mini = ROOT / "tests" / "semantic" / "fixtures" / "mini.semantic.yml"
    assert validate.main(["--layer", str(mini)]) == 0
    dirs = [
        ROOT / "spec" / "fixtures" / "glossary",
        ROOT / "tests" / "semantic" / "fixtures" / "dims",
    ]
    assert validate.main(["--layer", str(mini), "--fixture", *map(str, dirs)]) == 0
    assert capsys.readouterr().out.strip().splitlines()[-1] == "examples: 10 ok of 10"
    assert validate.main(["--layer", str(mini), "--certified"]) == 1
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines and all(line.startswith("not certified ") for line in lines)


def test_live_requests_cover_each_dimension():
    mini = layer.load(ROOT / "tests" / "semantic" / "fixtures" / "mini.semantic.yml")
    headcount = mini.metric("headcount")
    requests = validate.live_requests(headcount)
    assert requests[0] == {"metric": "headcount"}
    assert [r["group_by"][0] for r in requests[1:]] == headcount.dimensions


# --- introspection -------------------------------------------------------------------------------


def test_introspect_dbt_keeps_no_paths():
    manifest = {
        "metadata": {"generated_at": "2026-12-04T00:00:00Z", "user_id": "x"},
        "sources": {
            "source.p.raw.raw_people": {"source_name": "raw", "name": "raw_people"},
        },
        "nodes": {
            "model.p.mart_fct_x": {
                "resource_type": "model",
                "name": "mart_fct_x",
                "description": "X.",
                "config": {"materialized": "table"},
                "original_file_path": "/Users/someone/models/x.sql",
                "depends_on": {"nodes": ["model.p.mart_dim_y", "source.p.raw.raw_people"]},
                "columns": {"y_id": {"description": "The y."}},
            },
            "model.p.mart_dim_y": {
                "resource_type": "model",
                "name": "mart_dim_y",
                "description": "Y.",
                "config": {},
                "depends_on": {"nodes": []},
                "columns": {},
            },
            "test.p.rel": {
                "resource_type": "test",
                "name": "rel",
                "attached_node": "model.p.mart_fct_x",
                "column_name": "y_id",
                "test_metadata": {
                    "name": "relationships",
                    "kwargs": {
                        "column_name": "y_id",
                        "model": "{{ get_where_subquery(ref('mart_fct_x')) }}",
                        "arguments": {"to": "ref('mart_dim_y')", "field": "y_id"},
                    },
                },
                "depends_on": {"nodes": ["model.p.mart_dim_y", "model.p.mart_fct_x"]},
            },
            "test.p.assert_it": {
                "resource_type": "test",
                "name": "assert_it",
                "depends_on": {"nodes": ["model.p.mart_fct_x"]},
            },
        },
    }
    data = introspect_dbt.read_manifest(manifest)
    text = json.dumps(data)
    assert "/Users/" not in text and "generated_at" not in text and "user_id" not in text
    x = next(m for m in data["models"] if m["name"] == "mart_fct_x")
    assert x["depends_on"] == ["mart_dim_y"] and x["sources"] == ["raw.raw_people"]
    assert x["columns"][0]["tests"] == [
        {"name": "relationships", "to": "mart_dim_y", "field": "y_id"}
    ]
    assert data["singular_tests"] == [{"name": "assert_it", "reads": ["mart_fct_x"]}]


class FakeReader:
    """Answers the introspection's statements from canned rows."""

    def __init__(self):
        self.sql: list[str] = []

    def rows(self, sql, limit=0):
        self.sql.append(sql)
        if "information_schema.tables" in sql:
            return [("MART_DIM_K", "BASE TABLE", "Ks."), ("RAW_X", "BASE TABLE", None)]
        if "information_schema.columns" in sql:
            return [
                ("MART_DIM_K", "K_ID", 1, "TEXT", None, None, "YES", "Key."),
                ("MART_DIM_K", "K_NAME", 2, "TEXT", None, None, "YES", "Name."),
                ("MART_DIM_K", "SINCE", 3, "DATE", None, None, "YES", None),
                ("MART_DIM_K", "N", 4, "NUMBER", 38, 0, "NO", "Count."),
                ("RAW_X", "A", 1, "TEXT", None, None, "YES", None),
            ]
        if sql.startswith("select count(*)"):
            return [(2, 2, 1, 2, 3, dt.date(2025, 1, 1), dt.date(2025, 2, 1), 0)]
        if 'distinct "K_ID"' in sql:
            return [("a",), ("b",)]
        if 'distinct "K_NAME"' in sql:
            return [("A",), ("B",)]
        if sql.startswith('select "K_ID", "K_NAME"'):
            return [("a", "A"), ("b", "B")]
        raise AssertionError(sql)


def test_introspect_warehouse_snapshot():
    reader = FakeReader()
    data = introspect_warehouse.snapshot(reader, "SCHEMA", "mart_", 50)
    assert [t["name"] for t in data["tables"]] == ["mart_dim_k", "raw_x"]
    k = data["tables"][0]
    assert k["row_count"] == 2
    columns = {c["name"]: c for c in k["columns"]}
    assert columns["k_id"]["values"] == ["a", "b"] and columns["k_id"]["type"] == "VARCHAR"
    assert columns["since"] == {
        "name": "since",
        "type": "DATE",
        "nullable": True,
        "comment": "",
        "first": "2025-01-01",
        "last": "2025-02-01",
        "month_starts_only": True,
    }
    assert columns["n"]["type"] == "NUMBER(38,0)" and columns["n"]["nullable"] is False
    assert k["rows"] == [{"k_id": "a", "k_name": "A"}, {"k_id": "b", "k_name": "B"}]
    assert "row_count" not in data["tables"][1]
    assert all(s.lstrip().lower().startswith("select") for s in reader.sql)


class PersonReader:
    """A small mart that holds people: a person column, a gender, an email and a team."""

    def __init__(self):
        self.sql: list[str] = []

    def rows(self, sql, limit=0):
        self.sql.append(sql)
        if "information_schema.tables" in sql:
            return [("MART_DIM_PERSON", "BASE TABLE", "People.")]
        if "information_schema.columns" in sql:
            return [
                ("MART_DIM_PERSON", "PERSON_ID", 1, "NUMBER", 38, 0, "YES", "Person."),
                ("MART_DIM_PERSON", "GENDER", 2, "TEXT", None, None, "YES", "Self-reported."),
                ("MART_DIM_PERSON", "WORK_CONTACT", 3, "TEXT", None, None, "YES", "Work email."),
                ("MART_DIM_PERSON", "TEAM", 4, "TEXT", None, None, "YES", "Team."),
                ("MART_DIM_PERSON", "BIRTH_DATE", 5, "DATE", None, None, "YES", "Born."),
            ]
        if sql.startswith("select count(*)"):
            assert "GENDER" not in sql and "WORK_CONTACT" not in sql
            assert "BIRTH_DATE" not in sql
            return [(3, 2, 4)]
        if 'distinct "TEAM"' in sql:
            return [("a",), ("b",)]
        raise AssertionError(sql)


def test_introspect_warehouse_never_reads_private_values():
    reader = PersonReader()
    data = introspect_warehouse.snapshot(reader, "SCHEMA", "mart_", 50, "person_id")
    (table,) = data["tables"]
    columns = {c["name"]: c for c in table["columns"]}
    assert "values" not in columns["gender"] and "values" not in columns["work_contact"]
    assert columns["team"]["values"] == ["a", "b"]
    assert set(columns["birth_date"]) == {"name", "type", "nullable", "comment"}
    assert "rows" not in table  # a table with the person column keeps no rows
    private = ("GENDER", "WORK_CONTACT", "BIRTH_DATE")
    assert not any(name in s for s in reader.sql[2:] for name in private)
