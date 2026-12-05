"""The semantic-engineer's own tests for the Tableau input (P3-T9): reading a workbook and its data
source, mapping calculated fields in the draft, and the view-numbers check's pure parts (plans,
bands, reading a view, comparing). No Snowflake, Tableau or LLM: the workbook here is a small
made-up one, and the plans run on the committed layer and `tableau.json`."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from defusedxml import ElementTree
from semantic_mcp import draft, introspect, validate
from semantic_mcp import layer as layer_module
from semantic_mcp.introspect import tableau

ROOT = Path(__file__).resolve().parents[3]
LAYER = ROOT / "semantic" / "hr.semantic.yml"
TABLEAU_INPUT = ROOT / "semantic" / "inputs" / "tableau.json"

# --- a small made-up workbook --------------------------------------------------------------------

SOURCE_XML = """<?xml version='1.0' encoding='utf-8' ?>
<datasource inline='true' version='18.1'>
  <connection class='federated'>
    <cols>
      <map key='[dept_id]' value='[DIM_DEPT].[DEPT_ID]' />
      <map key='[site]' value='[DIM_DEPT].[SITE]' />
      <map key='[dept_id (fct_month)]' value='[FCT_MONTH].[DEPT_ID]' />
      <map key='[month]' value='[FCT_MONTH].[MONTH]' />
      <map key='[is_active]' value='[FCT_MONTH].[IS_ACTIVE]' />
      <map key='[is_exit]' value='[FCT_MONTH].[IS_EXIT]' />
      <map key='[streak]' value='[FCT_MONTH].[STREAK]' />
      <map key='[salary]' value='[FCT_MONTH].[SALARY]' />
    </cols>
  </connection>
  <column datatype='real' hidden='true' name='[salary]' role='measure' type='quantitative' />
  <object-graph>
    <objects>
      <object caption='DIM_DEPT' id='A' />
      <object caption='FCT_MONTH' id='B' />
    </objects>
    <relationships>
      <relationship>
        <expression op='='>
          <expression op='[dept_id]' />
          <expression op='[dept_id (fct_month)]' />
        </expression>
        <first-end-point object-id='A' />
        <second-end-point object-id='B' />
      </relationship>
    </relationships>
  </object-graph>
</datasource>
"""

DS = "sqlproxy.1"
BOOK_XML = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook version='18.1'>
  <datasources>
    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>
      <column caption='date_from' datatype='date' name='[Parameter 1]' param-domain-type='range'
              role='measure' type='quantitative' value='#2023-01-01#'>
        <calculation class='tableau' formula='#2023-01-01#' />
      </column>
    </datasource>
    <datasource caption='Marts' inline='true' name='{DS}' version='18.1'>
      <connection class='sqlproxy' server='secret.example.invalid' dbname='Marts' />
      <column caption='Headcount' datatype='integer' name='[Calculation_1]' role='measure'
              type='quantitative'>
        <calculation class='tableau'
          formula='// glossary: headcount&#10;SUM(IF [is_active] THEN 1 ELSE 0 END)' />
      </column>
      <column caption='streak band' datatype='string' name='[Calculation_2]' role='dimension'
              type='nominal'>
        <calculation class='tableau' formula='// band: streak&#10;IF [streak] = 0 THEN "0"
ELSE "1+" END' />
      </column>
      <column caption='date range' datatype='boolean' name='[Calculation_3]' role='dimension'
              type='nominal'>
        <calculation class='tableau'
          formula='// helper: date range&#10;[month] &gt;= [Parameters].[Parameter 1]' />
      </column>
      <column caption='Untyped' datatype='integer' name='[Calculation_4]' role='measure'
              type='quantitative'>
        <calculation class='tableau' formula='[Calculation_1] + 1' />
      </column>
    </datasource>
  </datasources>
  <worksheets>
    <worksheet name='by_site'>
      <table>
        <view>
          <datasource-dependencies datasource='{DS}'>
            <column name='[Calculation_1]' />
            <column name='[Calculation_3]' />
          </datasource-dependencies>
          <filter class='categorical' column='[{DS}].[none:site:nk]'>
            <groupfilter function='level-members' level='[none:site:nk]' />
          </filter>
          <filter class='categorical' column='[{DS}].[none:Calculation_3:nk]' context='true'>
            <groupfilter function='member' level='[none:Calculation_3:nk]' member='true' />
          </filter>
          <filter class='categorical' column='[{DS}].[none:dept_id (fct_month):nk]'>
            <groupfilter function='union'>
              <groupfilter function='member' member='"d2"' />
              <groupfilter function='member' member='"d1"' />
            </groupfilter>
          </filter>
        </view>
        <panes><pane><encodings>
          <color column='[{DS}].[none:site:nk]' />
          <tooltip column='[{DS}].[none:dept_id:nk]' />
        </encodings></pane></panes>
        <rows>[{DS}].[usr:Calculation_1:qk]</rows>
        <cols>[{DS}].[tmn:month:ok]</cols>
      </table>
    </worksheet>
    <worksheet name='bands'>
      <table>
        <view><datasource-dependencies datasource='{DS}'>
          <column name='[Calculation_2]' />
        </datasource-dependencies></view>
        <rows>[{DS}].[none:Calculation_2:nk]</rows>
        <cols />
      </table>
    </worksheet>
  </worksheets>
  <dashboards>
    <dashboard name='Board'>
      <zones>
        <zone type-v2='layout-basic'>
          <zone name='by_site' />
          <zone name='bands' />
          <zone type-v2='title' />
        </zone>
      </zones>
    </dashboard>
  </dashboards>
</workbook>
"""


def parsed() -> dict:
    return tableau.parse(
        ElementTree.fromstring(BOOK_XML),
        ElementTree.fromstring(SOURCE_XML),
        workbook="Book",
        project="Project",
    )


def test_parse_reads_fields_kinds_and_worksheets():
    data = parsed()
    fields = {f["name"]: (f["table"], f["column"]) for f in data["data_source"]["fields"]}
    assert fields["dept_id (fct_month)"] == ("fct_month", "dept_id")
    assert "salary" not in fields  # hidden
    assert data["data_source"]["relationships"] == [
        {"parent": "dim_dept.dept_id", "child": "fct_month.dept_id"}
    ]
    assert data["parameters"] == [{"name": "date_from", "type": "date", "default": "2023-01-01"}]
    calcs = {c["caption"]: c for c in data["calculated_fields"]}
    assert calcs["Headcount"]["kind"] == "glossary"
    assert calcs["Headcount"]["glossary_id"] == "headcount"
    assert calcs["Headcount"]["reads"] == ["fct_month.is_active"]
    assert calcs["Headcount"]["used_by"] == ["by_site"]
    assert calcs["streak band"]["kind"] == "band"
    assert calcs["streak band"]["band_column"] == "streak"
    assert calcs["date range"]["kind"] == "helper"
    assert calcs["date range"]["purpose"] == "date range"
    assert "[date_from]" in calcs["date range"]["formula"]  # the parameter by its caption
    assert calcs["Untyped"]["kind"] is None
    assert calcs["Untyped"]["reads"] == ["fct_month.is_active"]  # through Headcount
    assert calcs["Untyped"]["formula"] == "[Headcount] + 1"
    sheet = next(s for s in data["worksheets"] if s["name"] == "by_site")
    assert [(f["field"], f["derivation"]) for f in sheet["fields"]] == [
        ("Headcount", "User"),
        ("month", "Month-Trunc"),
        ("site", "None"),
    ]
    kinds = {f["field"]: (f["kind"], f["values"], f["context"]) for f in sheet["filters"]}
    assert kinds == {
        "site": ("all", [], False),
        "date range": ("values", ["true"], True),
        "dept_id (fct_month)": ("values", ["d1", "d2"], False),
    }
    assert data["dashboards"] == [{"name": "Board", "worksheets": ["bands", "by_site"]}]


def test_parse_leaves_out_connection_details():
    text = json.dumps(parsed())
    assert "secret.example.invalid" not in text
    for key in ("server", "dbname", "connection"):
        assert f'"{key}"' not in text


def test_parse_is_deterministic():
    assert json.dumps(parsed(), sort_keys=True) == json.dumps(parsed(), sort_keys=True)


def test_read_settings_takes_only_the_four_keys(tmp_path):
    env = tmp_path / "env"
    env.write_text(
        "OTHER=not-kept\n"
        "export TABLEAU_SERVER_URL='https://a.invalid'\n"
        "TABLEAU_SITE_CONTENT_URL=site\n"
        "TABLEAU_PAT_NAME=name\n"
        'TABLEAU_PAT_SECRET="s3cret"\n'
    )
    settings = tableau.read_settings(env)
    assert settings.server_url == "https://a.invalid"
    assert settings.token_secret == "s3cret"
    assert "s3cret" not in repr(settings) and "a.invalid" not in repr(settings)
    assert "OTHER" not in tableau._values(env)


def test_missing_setting_names_only_the_key(tmp_path):
    env = tmp_path / "env"
    env.write_text("TABLEAU_SERVER_URL=https://a.invalid\nTABLEAU_PAT_SECRET=s3cret\n")
    with pytest.raises(tableau.MissingSetting) as caught:
        tableau.read_settings(env)
    assert str(caught.value) == "the env file has no TABLEAU_SITE_CONTENT_URL"


def test_introspect_without_settings_fails_before_signing_in(tmp_path, capsys):
    env = tmp_path / "env"
    env.write_text("TABLEAU_SERVER_URL=https://a.invalid\n")
    code = introspect.main(
        [
            "tableau",
            "--config",
            str(ROOT / "semantic" / "build.yml"),
            "--workbook",
            "Book",
            "--env-file",
            str(env),
            "--out",
            str(tmp_path / "out.json"),
        ]
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "TABLEAU_SITE_CONTENT_URL" in out and "a.invalid" not in out
    assert not (tmp_path / "out.json").exists()


def test_error_text_never_carries_a_library_message():
    class Remote(Exception):
        code = "401002"

    assert tableau.error_text(Remote("https://a.invalid/api failed")) == "Remote 401002"
    assert tableau.error_text(ValueError("https://a.invalid")) == "ValueError"


# --- the draft's mapping -------------------------------------------------------------------------


def small_layer() -> dict:
    return {
        "metrics": [
            {
                "id": "headcount",
                "origin": "glossary",
                "table": "fct_month",
                "time": {"column": "month"},
                "expression": "count(*)",
                "filters": ["is_active"],
                "sources": {"glossary": "headcount", "tableau": []},
                "flags": [],
            },
            {
                "id": "exits",
                "origin": "glossary",
                "table": "fct_month",
                "time": {"column": "month"},
                "expression": "sum(case when is_exit then 1 else 0 end)",
                "filters": [],
                "sources": {"glossary": "exits", "tableau": []},
                "flags": [],
            },
        ],
        "dimensions": [
            {"id": "streak", "via": {"fct_month": {"column": "streak"}}},
            {"id": "site", "via": {"fct_month": {"column": "site"}}},
        ],
    }


def test_map_tableau_maps_glossary_and_band_fields_and_lists_helpers():
    data = small_layer()
    notes = draft.map_tableau(data, parsed(), "dim_date")
    headcount, exits = data["metrics"]
    assert headcount["sources"]["tableau"] == ["Headcount"]
    assert headcount["flags"] == []
    assert exits["sources"]["tableau"] == []
    assert data["dimensions"][0]["sources"] == {"tableau": ["streak band"]}
    assert "sources" not in data["dimensions"][1]
    text = " ".join(notes["fct_month"])
    assert "Tableau helper `date range` (date range): listed, not mapped." in text
    assert "Tableau flag: the calculated field `Untyped` has no" in text


def test_map_tableau_flags_a_formula_reading_other_columns():
    data = small_layer()
    workbook = parsed()
    for item in workbook["calculated_fields"]:
        if item["caption"] == "Headcount":
            item["reads"] = ["fct_month.is_active", "fct_month.is_exit", "fct_month.month"]
    draft.map_tableau(data, workbook, "dim_date")
    (flag,) = data["metrics"][0]["flags"]
    assert flag.startswith("The Tableau field `Headcount` reads fct_month.is_active, ")
    assert "Tableau" in flag  # so the acceptance test can find it


def test_map_tableau_notes_an_unknown_glossary_id():
    data = small_layer()
    workbook = parsed()
    for item in workbook["calculated_fields"]:
        if item["caption"] == "Headcount":
            item["glossary_id"] = "head_count"
    notes = draft.map_tableau(data, workbook, "dim_date")
    assert data["metrics"][0]["sources"]["tableau"] == []
    assert any("Tableau flag" in n and "'head_count'" in n for n in notes["fct_month"])


# --- the view-numbers check ----------------------------------------------------------------------


def test_band_follows_tableau():
    band = validate.parse_band(
        '// band: x\nIF [x] = 0 THEN "0"\nELSEIF [x] <= 5 THEN "1-5"\nELSE "6+"\nEND', "x"
    )
    assert [band.label(v) for v in (0, 1, 5, 6, None)] == ["0", "1-5", "1-5", "6+", "6+"]
    with pytest.raises(validate.PlanError):
        validate.parse_band('IF [y] = 0 THEN "0" ELSE "1" END', "x")
    with pytest.raises(validate.PlanError):
        validate.parse_band('IF ISNULL([x]) THEN "0" END', "x")


@pytest.mark.parametrize(
    ("text", "additive"),
    [
        ("sum(a)", True),
        ("count(*)", True),
        ("(sum(a) + sum(b)) / 2.0", True),
        ("sum(a) / 7.0", True),
        ("count(distinct a)", False),
        ("avg(a)", False),
        ("sum(a) / sum(b)", False),
    ],
)
def test_additive(text, additive):
    import sqlglot

    assert validate._additive(sqlglot.parse_one(text, read="snowflake")) is additive


def committed() -> tuple[layer_module.Layer, dict]:
    return layer_module.load(LAYER), json.loads(TABLEAU_INPUT.read_text())


def test_every_mapped_field_has_a_plan():
    layer, data = committed()
    checks = validate.tableau_checks(layer, data)
    assert checks
    assert [c for c in checks if isinstance(c[2], str)] == []
    plans = {(c[0], c[1]): c[2] for c in checks}
    matrix = plans[("Voluntary turnover rate (monthly)", "risk_matrix")]
    assert [c.kind for c in matrix.columns].count("band") == 2
    assert matrix.filters == [{"dimension": "pay_basis", "op": "in", "values": ["hourly"]}]
    managers = plans[("Voluntary turnover rate (monthly)", "turnover_by_manager")]
    assert managers.left_out == ["min_team_size"]
    request = plans[("Absence rate (weekly)", "absence_sparkline")].request(
        {"date_from": "2025-01-01", "date_to": "2025-03-01"}
    )
    assert request == {
        "metric": "absence_rate_weekly",
        "time_grain": "week",
        "time_from": "2025-01-01",
        "time_to": "2025-03-31",
    }


def test_a_chart_filter_with_no_dimension_has_no_plan():
    layer, data = committed()
    data = copy.deepcopy(data)
    sheet = next(s for s in data["worksheets"] if s["name"] == "overtime_tile")
    sheet["filters"].append(
        {"field": "leave_type_id", "calculated": False, "kind": "values", "values": ["sick"]}
    )
    checks = validate.tableau_checks(layer, data)
    reason = next(c[2] for c in checks if c[1] == "overtime_tile")
    assert isinstance(reason, str) and "leave_type_id" in reason


def plan_for(caption: str, worksheet: str) -> validate.Plan:
    layer, data = committed()
    return next(c[2] for c in validate.tableau_checks(layer, data) if c[:2] == (caption, worksheet))


def test_read_view_and_compare():
    plan = plan_for("Average weekly overtime per hourly worker", "overtime_by_month_site")
    text = (
        "﻿Month of month_start_date,site_id,Average weekly overtime per hourly worker\n"
        "January 2025,north,1.234\n"
        'January 2025,south,"2,000.5"\n'
    )
    view = validate.read_view(text, plan)
    import datetime as dt

    jan = dt.date(2025, 1, 1)
    assert view == {(jan, "north"): 1.234, (jan, "south"): 2000.5}
    layer = validate.layer_rows(
        ["SITE", "PERIOD", "VALUE"],
        [("north", jan, 1.236), ("south", jan, 2000.5), ("support", jan, 9.0)],
        plan,
    )
    assert validate.compare_view(view, layer, "hours") is None  # extra layer rows are fine
    layer[(jan, "north")] = 1.3
    assert "view 1.234, layer 1.3" in validate.compare_view(view, layer, "hours")
    del layer[(jan, "south")]
    assert "1 view rows have no layer row" in validate.compare_view(view, layer, "hours")
    assert validate.compare_view({}, layer, "hours") == "the view shows no rows"


def test_read_view_refuses_a_repeated_group_or_a_missing_column():
    plan = plan_for("Headcount", "headcount_tile")
    with pytest.raises(validate.PlanError):
        validate.read_view("Headcount\n10\n10\n", plan)
    with pytest.raises(validate.PlanError):
        validate.read_view("Hires\n10\n", plan)
    assert validate.read_view('Headcount\n"1,024"\n', plan) == {(): 1024.0}


def test_bands_add_up_numerators_and_denominators():
    plan = plan_for("Voluntary turnover rate (monthly)", "risk_matrix")
    order = [c.caption for c in plan.columns]
    assert order == ["overtime streak band", "pay_basis", "promotion gap band"]
    rows = [
        # streak, pay basis, months since promotion, value, numerator, denominator
        (0, "hourly", 3, 0.5, 1, 2.0),
        (0, "hourly", 11, 0.0, 0, 2.0),
        (7, "hourly", None, 1.0, 3, 3.0),
    ]
    columns = [
        "CURRENT_OVERTIME_STREAK_WEEKS",
        "PAY_BASIS",
        "MONTHS_SINCE_LAST_PROMOTION",
        "VALUE",
        "NUMERATOR",
        "DENOMINATOR",
    ]
    found = validate.layer_rows(columns, rows, plan)
    assert found == {("0", "hourly", "0-11"): 0.25, ("6+", "hourly", "24+"): 1.0}
    view = validate.read_view(
        "overtime streak band,pay_basis,promotion gap band,Voluntary turnover rate (monthly)\n"
        "0,hourly,0-11,25.00%\n",
        plan,
    )
    assert validate.compare_view(view, found, "percent") is None


def test_validate_tableau_without_settings_fails_before_connecting(tmp_path, capsys):
    env = tmp_path / "env"
    env.write_text("")
    code = validate.main(
        ["--layer", str(LAYER), "--tableau", "--tableau-input", str(TABLEAU_INPUT)]
        + ["--env-file", str(env), "--connection", "no_such_connection"]
    )
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert out[0] == "fail: the env file has no TABLEAU_SERVER_URL"
    assert out[-1].startswith("fields: 0 ok of ")
