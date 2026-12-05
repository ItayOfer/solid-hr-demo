"""P4-T4: `tab.xmlmodel` and `tab.check.parse` on the real shapes Tableau writes.

The fixtures in `tests/fixtures/tab/` are a trimmed copy of the published data source and workbook
(8 of the 16 worksheets, the actions on them, no extract data), with the Tableau site and server and
the Snowflake server, user, role and warehouse replaced by placeholders. No Tableau, no Snowflake.
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest
import yaml
from tab import check, xmlmodel

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures" / "tab"
SOURCE = FIXTURES / "parcelo_hr_marts.tds"
BOOK = FIXTURES / "parcelo_hr_dashboards.twb"
SPEC = yaml.safe_load((ROOT / "tableau" / "workbook.yml").read_text())

SITE = "mart_dim_department.site_id"
SITE_COLOURS = {
    "head_office": "#0072B2",
    "north": "#009E73",
    "south": "#D55E00",
    "support": "#CC79A7",
}


@pytest.fixture(scope="module")
def source() -> dict[str, Any]:
    return xmlmodel.parse_source(xmlmodel.read_xml(SOURCE))


@pytest.fixture(scope="module")
def book(source: dict[str, Any]) -> dict[str, Any]:
    return xmlmodel.parse_workbook(xmlmodel.read_xml(BOOK), source["fields"])


def sheet(book: dict[str, Any], name: str) -> dict[str, Any]:
    return next(s for s in book["worksheets"] if s["name"] == name)


def board(book: dict[str, Any], name: str) -> dict[str, Any]:
    return next(d for d in book["dashboards"] if d["name"] == name)


# ----------------------------------------------------------------------------- the fixtures


def test_fixtures_hold_placeholders_for_every_host_and_account_name() -> None:
    """Only the database and schema survive: the hosts and the account's names are placeholders."""
    text = SOURCE.read_text() + BOOK.read_text()
    assert not re.search(r"(?i)snowflakecomputing|tableau\.com|xml:base|repository-location", text)
    connections: dict[str, set[str]] = {}
    for path in (SOURCE, BOOK):
        for element in ElementTree.parse(path).iter("connection"):
            for key in ("server", "username", "service", "warehouse"):
                if element.get(key):
                    connections.setdefault(key, set()).add(element.get(key) or "")
    assert connections == {
        "server": {"account.example", "tableau.example"},
        "username": {"user"},
        "service": {"role"},
        "warehouse": {"warehouse"},
    }
    assert 'dbname="TEST_SANDBOX"' in SOURCE.read_text()
    assert 'schema="ASSIGNMENT_ITAY"' in SOURCE.read_text()


# ---------------------------------------------------------------------------- the data source


def test_source_is_a_snowflake_extract(source: dict[str, Any]) -> None:
    assert source["kind"] == "snowflake"
    assert source["has_extract"] is True


def test_source_root_and_relationships(source: dict[str, Any]) -> None:
    assert source["root"] == "mart_dim_department"
    pairs = {(r["parent"], r["child"]) for r in source["relationships"]}
    assert pairs == {
        ("mart_fct_employee_day.work_date", "mart_dim_date.calendar_date"),
        ("mart_dim_department.department_id", "mart_fct_department_month.department_id"),
        ("mart_dim_department.department_id", "mart_fct_employee_day.department_id"),
        ("mart_dim_department.department_id", "mart_fct_employee_month.department_id"),
    }


def test_source_visible_columns_drop_hidden_ones_and_renamed_suffixes(
    source: dict[str, Any],
) -> None:
    visible = source["visible_columns"]
    assert sorted(visible) == sorted(SPEC["data_source"]["visible_columns"])
    for table, columns in SPEC["data_source"]["visible_columns"].items():
        assert sorted(visible[table]) == sorted(columns), table
    # `department_id (mart_fct_employee_day)` is the column `department_id` of that table
    assert "department_id" in visible["mart_fct_employee_day"]
    assert "calendar_year" not in visible["mart_dim_date"]  # hidden in the data source


def test_source_field_captions_map_to_table_and_column(source: dict[str, Any]) -> None:
    fields = source["fields"]
    assert fields["site_id"] == ("mart_dim_department", "site_id")
    assert fields["site_id (mart_fct_employee_month)"] == ("mart_fct_employee_month", "site_id")


# ---------------------------------------------------------------------------------- the workbook


def test_workbook_data_source_and_parameters(book: dict[str, Any]) -> None:
    assert book["data_sources"] == ["Parcelo HR marts"]
    assert book["parameters"] == [
        {"name": "date_from", "default": "2023-01-01"},
        {"name": "date_to", "default": "2026-11-01"},
    ]


def test_calculated_fields_use_captions_not_internal_names(book: dict[str, Any]) -> None:
    fields = {f["caption"]: f["formula"] for f in book["calculated_fields"]}
    want = {f["caption"]: f["formula"] for f in SPEC["workbook"]["calculated_fields"]}
    assert set(fields) == set(want)
    for caption, formula in fields.items():
        assert "Calculation_" not in formula, caption
        assert "[Parameters]" not in formula, caption
        assert check._lines(formula) == check._lines(want[caption]), caption
    assert "[date_from]" in fields["date range (month)"]


def test_filters_and_context_filters_are_the_calculated_ones(book: dict[str, Any]) -> None:
    assert sheet(book, "overtime_tile")["filters"] == ["date range (month)"]
    assert sheet(book, "headcount_tile")["context"] == ["date range (month)"]
    assert sheet(book, "turnover_by_manager")["filters"] == ["date range (month)", "min_team_size"]
    assert sheet(book, "missing_clock_outs_by_week_site")["filters"] == ["date range (day)"]


def test_chart_filters_hold_values_and_leave_out_the_global_ones(book: dict[str, Any]) -> None:
    assert sheet(book, "overtime_by_month_site")["chart_filters"] == {
        "mart_fct_employee_month.site_id": ["north", "south"]
    }
    assert sheet(book, "risk_matrix")["chart_filters"] == {
        "mart_fct_employee_month.pay_basis": ["hourly"]
    }
    # the root's site and department filters are global controls, not chart filters
    for item in book["worksheets"]:
        assert not any(k.startswith("mart_dim_department.") for k in item["chart_filters"])


def test_dashboards_hold_their_worksheets_title_and_controls(book: dict[str, Any]) -> None:
    first = board(book, "Attendance and overtime anomalies")
    assert first["title"] == (
        "Where and when do hours, overtime and clock-in behaviour look abnormal?"
    )
    assert first["worksheets"] == [
        "overtime_tile",
        "overtime_by_month_site",
        "overtime_heatmap",
        "missing_clock_outs_by_week_site",
    ]
    assert first["controls"] == [
        "date_from",
        "date_to",
        "mart_dim_department.site_id",
        "mart_dim_department.department_id",
    ]
    second = board(book, "Retention and turnover risk")
    assert second["title"] == "Who is leaving, from where, and what predicts it?"
    assert second["controls"] == first["controls"]


def test_actions_from_field_captions(book: dict[str, Any]) -> None:
    first = board(book, "Attendance and overtime anomalies")
    actions = {(a["kind"], a["source"]): a for a in first["actions"]}
    site = actions[("filter", "overtime_by_month_site")]
    assert site["fields"] == [SITE]
    assert site["targets"] == ["overtime_heatmap", "missing_clock_outs_by_week_site"]
    highlight = actions[("highlight", "missing_clock_outs_by_week_site")]
    assert highlight["fields"] == [SITE]
    assert highlight["targets"] == ["overtime_heatmap"]


def test_action_with_calculated_field_captions(book: dict[str, Any]) -> None:
    second = board(book, "Retention and turnover risk")
    matrix = next(a for a in second["actions"] if a["source"] == "risk_matrix")
    assert matrix["kind"] == "filter"
    assert matrix["targets"] == ["turnover_by_manager"]
    assert matrix["fields"] == [
        "overtime streak band",
        "promotion gap band",
        "mart_fct_employee_month.pay_basis",
    ]


def test_action_with_two_fields(book: dict[str, Any]) -> None:
    second = board(book, "Retention and turnover risk")
    action = next(a for a in second["actions"] if a["source"] == "turnover_by_month_site")
    assert action["fields"] == [SITE, "mart_fct_employee_month.month_start_date"]


def test_site_colours(book: dict[str, Any]) -> None:
    assert sheet(book, "overtime_by_month_site")["colours"] == {SITE: SITE_COLOURS}
    assert sheet(book, "overtime_tile")["colours"] == {}


def test_tooltips_carry_the_metric_name_and_definition(book: dict[str, Any]) -> None:
    tooltip = " ".join(sheet(book, "turnover_by_month_site")["tooltip"].split())
    assert "Voluntary turnover rate (monthly)" in tooltip
    assert "Of the people we had in an average month, the share who resigned that month" in tooltip
    assert "<" not in tooltip  # the field references are removed, the typed text stays


# --------------------------------------------------- actions in Tableau's real link-expression form


LINK = (
    "tsl:Board?%5Bsqlproxy.123%5D.%5Bsite_id%5D~s0=&lt;[site_id]~na&gt;"
    "&amp;%5Bsqlproxy.123%5D.%5Bsite_id%20(mart_fct_employee_day)%5D~s0="
    "&lt;[site_id (mart_fct_employee_day)]~na&gt;"
)
LINK_ONLY = f"""\
<workbook>
  <actions>
    <action caption="x" name="[Action1]">
      <source dashboard="Board" type="sheet" worksheet="source_sheet" />
      <link expression="{LINK}" />
      <command command="tsc:tsl-filter">
        <param name="exclude" value="other_sheet" />
        <param name="target" value="Board" />
      </command>
    </action>
  </actions>
</workbook>
"""
COLUMNS = {
    "site_id": ("mart_dim_department", "site_id"),
    "site_id (mart_fct_employee_day)": ("mart_fct_employee_day", "site_id"),
    "department_id": ("mart_dim_department", "department_id"),
}
BOARDS = {"Board": {"worksheets": ["source_sheet", "other_sheet", "third"]}}


def action_of(text: str) -> dict[str, Any] | None:
    root = ElementTree.fromstring(text)
    return xmlmodel._action(root.find("actions/action"), xmlmodel.Names(None, COLUMNS), BOARDS)


def test_filter_action_with_only_a_link_expression_reads_its_fields() -> None:
    """Tableau encodes the brackets of the link as `%5D.%5B`: the fields still parse."""
    item = action_of(LINK_ONLY)
    assert item is not None
    assert item["fields"] == ["mart_dim_department.site_id", "mart_fct_employee_day.site_id"]
    assert item["source"] == "source_sheet"
    assert item["targets"] == ["source_sheet", "third"]
    assert item["kind"] == "filter"


def test_link_expression_with_encoded_values_still_reads_its_fields() -> None:
    """The same expression as Superstore's, whose values are encoded too (`%3C...%3E`)."""
    text = LINK_ONLY.replace("&lt;[site_id]~na&gt;", "%3C%5Bsite_id%5D~na%3E").replace(
        "&lt;[site_id (mart_fct_employee_day)]~na&gt;", "%3C%5Bsite_id%20(x)%5D~na%3E"
    )
    item = action_of(text)
    assert item is not None
    assert item["fields"] == ["mart_dim_department.site_id", "mart_fct_employee_day.site_id"]


def test_field_captions_are_read_before_the_link() -> None:
    text = LINK_ONLY.replace(
        '<param name="target"',
        '<param name="field-captions" value="department_id" /><param name="target"',
    )
    item = action_of(text)
    assert item is not None
    assert item["fields"] == ["mart_dim_department.department_id"]


def test_action_on_another_dashboard_is_ignored() -> None:
    assert action_of(LINK_ONLY.replace('dashboard="Board"', 'dashboard="Other"')) is None


# -------------------------------------------------------------------------------- reading files


def test_read_xml_reads_the_one_member_of_a_package(tmp_path: Path) -> None:
    package = tmp_path / "marts.tdsx"
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("marts.tds", SOURCE.read_bytes())
        archive.writestr("Data/Extracts/extract.hyper", b"not xml")
    assert xmlmodel.read_xml(package).tag == "datasource"


def test_read_xml_refuses_a_package_with_two_xml_members(tmp_path: Path) -> None:
    package = tmp_path / "two.twbx"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("a.twb", "<workbook/>")
        archive.writestr("b.twb", "<workbook/>")
    package.write_bytes(buffer.getvalue())
    with pytest.raises(ValueError, match="one XML member"):
        xmlmodel.read_xml(package)


def test_read_xml_refuses_entities(tmp_path: Path) -> None:
    path = tmp_path / "bomb.twb"
    path.write_text('<!DOCTYPE x [<!ENTITY a "aaaa">]><workbook>&a;</workbook>')
    with pytest.raises(Exception, match="(?i)entit"):
        xmlmodel.read_xml(path)


# ------------------------------------------------------------------------------ parse() end to end


def test_parse_builds_the_model_the_checks_read() -> None:
    records = {
        "workbooks": ["Parcelo HR dashboards"],
        "data_sources": ["Parcelo HR marts"],
        "views": ["overtime_tile"],
        "built_at": "2026-12-04T00:00:00+00:00",
        "source": {
            "name": "Parcelo HR marts",
            "kind": "snowflake",
            "has_extract": True,
            "refreshed_at": "2026-12-05T00:04:00+00:00",
        },
        "book": {"name": "Parcelo HR dashboards"},
    }
    model = check.parse(records, xmlmodel.read_xml(SOURCE), xmlmodel.read_xml(BOOK))
    assert model["project"] == {
        "workbooks": ["Parcelo HR dashboards"],
        "data_sources": ["Parcelo HR marts"],
    }
    assert model["data_source"]["root"] == "mart_dim_department"
    assert model["data_source"]["has_extract"] is True
    assert model["warehouse_built_at"] == "2026-12-04T00:00:00+00:00"
    assert model["workbook"]["name"] == "Parcelo HR dashboards"
    assert len(model["workbook"]["dashboards"]) == 2
    glossary = yaml.safe_load((ROOT / "spec" / "glossary.yml").read_text())
    palette = yaml.safe_load((ROOT / "tableau" / "sketches" / "palette.yml").read_text())
    results = {name: ok for name, ok, _ in check.check(model, SPEC, glossary, palette)}
    # what the trimmed fixture still holds, the checks accept
    for name in (
        "project",
        "dashboards",
        "data-source",
        "extract",
        "refreshed",
        "hidden-fields",
        "model",
        "parameters",
        "calculated-fields",
        "colours",
    ):
        assert results[name], name
    assert not results["worksheets"]  # the fixture holds half of the worksheets
