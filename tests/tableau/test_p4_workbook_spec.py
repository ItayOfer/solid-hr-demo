"""P4-T2 acceptance: `tableau/workbook.yml`, everything the build produces in Tableau Cloud
(docs/phases/P4.md, "tableau/workbook.yml"; ADR-014). No Tableau: `make tableau-check` (P4-T4)
compares the published workbook with this file."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / "tableau" / "workbook.yml"
SKETCHES = ROOT / "tableau" / "sketches"
GLOSSARY = ROOT / "spec" / "glossary.yml"
SCHEMA = ROOT / "spec" / "schema.yml"
SCENARIO = ROOT / "spec" / "scenario.yml"

PROJECT = "Parcelo HR"
DATA_SOURCE = "Parcelo HR marts"
WORKBOOK_NAME = "Parcelo HR dashboards"
ROOT_TABLE = "mart_dim_department"
EMPLOYEE_MONTH = "mart_fct_employee_month"
EMPLOYEE_DAY = "mart_fct_employee_day"
DEPARTMENT_MONTH = "mart_fct_department_month"
DATE = "mart_dim_date"
RELATIONSHIPS = {
    (f"{ROOT_TABLE}.department_id", f"{EMPLOYEE_MONTH}.department_id"),
    (f"{ROOT_TABLE}.department_id", f"{EMPLOYEE_DAY}.department_id"),
    (f"{ROOT_TABLE}.department_id", f"{DEPARTMENT_MONTH}.department_id"),
    (f"{EMPLOYEE_DAY}.work_date", f"{DATE}.calendar_date"),
}
# Data source order: the root first, then the children in the order the guide adds them. A plain
# field name in a formula belongs to the first of these tables that has the column; a later one's
# is written `name (table)`, as Tableau names it.
TABLE_ORDER = [ROOT_TABLE, EMPLOYEE_MONTH, EMPLOYEE_DAY, DEPARTMENT_MONTH, DATE]
SITE = f"{ROOT_TABLE}.site_id"
DEPARTMENT = f"{ROOT_TABLE}.department_id"
CONTROLS = {"date_from", "date_to", SITE, DEPARTMENT}
PARAMETERS = {"date_from": ("From month", "2023-01-01"), "date_to": ("To month", "2026-11-01")}
DATE_HELPERS = {  # decision 5: the date-range helper each worksheet's metric table takes
    EMPLOYEE_MONTH: "date range (month)",
    EMPLOYEE_DAY: "date range (day)",
    DEPARTMENT_MONTH: "date range (department month)",
}
WEEK_HELPER = "date range (week)"
BAND_CAPTIONS = {
    "current_overtime_streak_weeks": "overtime streak band",
    "months_since_last_promotion": "promotion gap band",
}
KINDS = {"glossary", "band", "helper"}
PURPOSES = {"date range", "min_team_size", "data as of"}
FORMATS = {"percent_2", "number_2", "number_0", "date", "none"}
UNIT_FORMAT = {"percent": "percent_2", "hours": "number_2", "days": "number_2", "count": "number_0"}
FIRST_LINE = {
    "glossary": re.compile(r"^// glossary: (\S+)$"),
    "band": re.compile(r"^// band: (\S+)$"),
    "helper": re.compile(r"^// helper: (date range|min_team_size|data as of)$"),
}
TOKEN = re.compile(r"\[([^\[\]]+)\]")
QUALIFIED = re.compile(r"^(\S+) \((mart_[a-z_]+)\)$")
# A sketch's dimension, as the workbook names it.
DIMENSION = {
    "month_start_date": f"{EMPLOYEE_MONTH}.month_start_date",
    "site_id": SITE,
    "department_id": DEPARTMENT,
    "manager_employee_id": f"{EMPLOYEE_MONTH}.manager_employee_id",
    "pay_basis": f"{EMPLOYEE_MONTH}.pay_basis",
}
EXTRA = {"absence_sparkline": "absence_tile", "data_as_of": None}


def load(path: Path) -> Any:
    assert path.exists(), f"{path.relative_to(ROOT)} does not exist yet"
    return yaml.safe_load(path.read_text())


def spec() -> dict[str, Any]:
    data = load(WORKBOOK)
    assert isinstance(data, dict) and data.get("version") == 1
    return data


def glossary() -> dict[str, dict[str, Any]]:
    return {m["id"]: m for m in load(GLOSSARY)["metrics"]}


def sketches() -> dict[str, dict[str, Any]]:
    files = sorted(p for p in SKETCHES.glob("*.yml") if p.name != "palette.yml")
    assert len(files) == 2
    return {p.stem: load(p) for p in files}


def elements(sketch: dict[str, Any]) -> list[dict[str, Any]]:
    return [*sketch["kpi_tiles"], sketch["main_chart"], *sketch["supporting_charts"]]


def metric_of(element: dict[str, Any]) -> str:
    return element.get("metric") or element["metrics"][0]


def schema_columns() -> dict[str, dict[str, dict[str, Any]]]:
    return {
        t["name"]: {c["name"]: c for c in t["columns"]}
        for t in load(SCHEMA)["tables"]
        if t["name"].startswith("mart_")
    }


def fields(data: dict[str, Any]) -> list[dict[str, Any]]:
    items = data["workbook"]["calculated_fields"]
    assert items, "no calculated fields"
    return items


def worksheets(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    items = data["workbook"]["worksheets"]
    assert items, "no worksheets"
    return {w["name"]: w for w in items}


def band_fields(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Band fields by their source column."""
    return {f["column"]: f for f in fields(data) if f["kind"] == "band"}


def map_dimension(text: str, data: dict[str, Any]) -> str:
    """A sketch dimension or action field, as the workbook names it."""
    if text in DIMENSION:
        return DIMENSION[text]
    if text.startswith("week"):
        return f"{DATE}.week_start_date"
    for column, field in band_fields(data).items():
        if f"(from {column})" in text:
            return field["caption"]
    raise AssertionError(f"no workbook field for sketch dimension {text!r}")


def owner(name: str, tables: list[str], columns: dict[str, dict[str, Any]]) -> str | None:
    """The table.column a formula's field name refers to, or None if none of `tables` has it."""
    match = QUALIFIED.match(name)
    if match:
        column, table = match.groups()
        return f"{table}.{column}" if table in tables and column in columns[table] else None
    for table in TABLE_ORDER:
        if name in columns.get(table, {}):
            return f"{table}.{name}" if table in tables else None
    return None


def body(formula: str) -> str:
    """The formula without its comment lines."""
    return "\n".join(line for line in formula.splitlines() if not line.strip().startswith("//"))


def first_sentence(text: str) -> str:
    head, dot, _ = text.partition(". ")
    return " ".join((head + "." if dot else head).split())


def expected_worksheets() -> dict[str, list[str]]:
    """Each expected worksheet and the dashboards (sketch stems) it sits on."""
    result: dict[str, list[str]] = {}
    for stem, sketch in sketches().items():
        for element in elements(sketch):
            result.setdefault(element["id"], []).append(stem)
    result["absence_sparkline"] = ["attendance_anomalies"]
    result["data_as_of"] = sorted(sketches())
    return result


def test_workbook_spec_format():
    data = spec()
    assert data["project"] == PROJECT
    source = data["data_source"]
    assert set(source) == {"name", "extract", "root", "relationships", "visible_columns"}
    assert isinstance(source["visible_columns"], dict) and source["visible_columns"]
    for rel in source["relationships"]:
        assert set(rel) == {"parent", "child"}, rel
    book = data["workbook"]
    assert set(book) == {"name", "parameters", "calculated_fields", "worksheets", "dashboards"}
    for parameter in book["parameters"]:
        assert set(parameter) == {"name", "title", "type", "default", "min", "max", "step_months"}
    for field in fields(data):
        assert field["kind"] in KINDS, field
        key = {"glossary": "glossary", "band": "column", "helper": "purpose"}[field["kind"]]
        assert set(field) == {"caption", "kind", key, "tables", "format", "formula"}, field
        assert field["format"] in FORMATS and field["tables"], field
        assert isinstance(field["formula"], str) and field["formula"].strip(), field
    keys = {
        "name",
        "dashboards",
        "sketch",
        "title",
        "field",
        "dimensions",
        "colour",
        "filters",
        "context",
        "chart_filters",
        "tooltip",
        "event_markers",
        "published",
    }
    for sheet in worksheets(data).values():
        assert set(sheet) == keys, sheet.get("name")
        assert isinstance(sheet["dimensions"], list) and isinstance(sheet["filters"], list)
        assert isinstance(sheet["chart_filters"], dict) and isinstance(sheet["tooltip"], str)
    for dashboard in book["dashboards"]:
        assert set(dashboard) == {
            "sketch",
            "name",
            "title",
            "headline",
            "worksheets",
            "controls",
            "actions",
        }
        for action in dashboard["actions"]:
            assert set(action) == {"name", "source", "targets", "kind", "fields"}, action
            assert action["kind"] in {"filter", "highlight"}, action
    assert set(data["colours"]) == {SITE}


def test_data_source_model():
    data = spec()
    source = data["data_source"]
    assert source["name"] == DATA_SOURCE and data["workbook"]["name"] == WORKBOOK_NAME
    assert source["extract"] is True and source["root"] == ROOT_TABLE
    found = {(r["parent"], r["child"]) for r in source["relationships"]}
    assert found == RELATIONSHIPS and len(source["relationships"]) == 4
    columns = schema_columns()
    assert set(source["visible_columns"]) <= set(TABLE_ORDER)
    for table, names in source["visible_columns"].items():
        for name in names:
            assert name in columns[table], f"{table}.{name}"
            assert not columns[table][name].get("pii"), f"{table}.{name} is personal or pay"


def test_calculated_fields_conventions():
    data = spec()
    metrics = glossary()
    columns = schema_columns()
    parameters = {p["name"] for p in data["workbook"]["parameters"]}
    found = {p["name"]: (p["title"], str(p["default"])) for p in data["workbook"]["parameters"]}
    assert found == PARAMETERS
    captions = [f["caption"] for f in fields(data)]
    assert len(captions) == len(set(captions)), "two fields share a caption"
    for field in fields(data):
        kind = field["kind"]
        first = field["formula"].strip().splitlines()[0].strip()
        match = FIRST_LINE[kind].match(first)
        assert match, (field["caption"], first)
        assert (
            match.group(1)
            == field[{"glossary": "glossary", "band": "column", "helper": "purpose"}[kind]]
        )
        assert set(field["tables"]) <= set(TABLE_ORDER), field["caption"]
        if kind == "glossary":
            metric = metrics[field["glossary"]]
            assert field["caption"] == metric["name"], field["caption"]
            assert field["format"] == UNIT_FORMAT[metric["unit"]], field["caption"]
        for token in TOKEN.findall(body(field["formula"])):
            if kind != "glossary" and (token in parameters or token in captions):
                continue
            assert owner(token, field["tables"], columns), (field["caption"], token)
    bands = band_fields(data)
    assert set(bands) == {"current_overtime_streak_weeks", "months_since_last_promotion"}
    sketch_bands = {}
    for sketch in sketches().values():
        for element in elements(sketch):
            sketch_bands.update(element.get("bands") or {})
    for column, field in bands.items():
        assert field["caption"] == BAND_CAPTIONS[column], column
        values = set(re.findall(r'"([^"]*)"', body(field["formula"])))
        assert values == set(sketch_bands[column]), (column, values)


def test_every_sketch_metric_has_one_field():
    data = spec()
    wanted = {metric_of(e) for s in sketches().values() for e in elements(s)}
    for metric in wanted:
        matches = [f for f in fields(data) if f["kind"] == "glossary" and f["glossary"] == metric]
        assert len(matches) == 1, (metric, len(matches))


def test_worksheets_match_sketches():
    data = spec()
    sheets = worksheets(data)
    expected = expected_worksheets()
    assert set(sheets) == set(expected) and len(sheets) == 17, sorted(set(sheets) ^ set(expected))
    by_caption = {f["caption"]: f for f in fields(data)}
    metrics = glossary()
    all_elements = {e["id"]: e for s in sketches().values() for e in elements(s)}
    helpers = {f["caption"]: f for f in fields(data) if f["kind"] == "helper"}
    date_helpers = {c for c, f in helpers.items() if f["purpose"] == "date range"}
    team_helpers = {c for c, f in helpers.items() if f["purpose"] == "min_team_size"}
    assert len(team_helpers) == 1
    for name, sheet in sheets.items():
        assert sorted(sheet["dashboards"]) == sorted(expected[name]), name
        source = EXTRA.get(name, name)
        assert sheet["sketch"] == source, name
        field = by_caption[sheet["field"]]
        if source is None:
            assert field["kind"] == "helper" and field["purpose"] == "data as of", name
            assert not sheet["filters"] and not sheet["chart_filters"], name
            continue
        element = all_elements[source]
        assert field["kind"] == "glossary" and field["glossary"] == metric_of(element), name
        if name == "absence_sparkline":
            assert sheet["dimensions"] == [f"{DATE}.week_start_date"], name
        else:
            want = {map_dimension(d, data) for d in element.get("dimensions") or []}
            assert set(sheet["dimensions"]) == want, (name, sheet["dimensions"])
        table = metrics[field["glossary"]]["table"]
        want_filters = {
            f"{table}.{k}": v if isinstance(v, list) else [v]
            for k, v in (element.get("chart_filters") or {}).items()
        }
        assert sheet["chart_filters"] == want_filters, name
        dates = [f for f in sheet["filters"] if f in date_helpers]
        weekly = field["glossary"] == "absence_rate_weekly"
        assert dates == [WEEK_HELPER if weekly else DATE_HELPERS[table]], (name, sheet["filters"])
        others = set(sheet["filters"]) - set(dates)
        assert others == (team_helpers if name == "turnover_by_manager" else set()), name
        if name == "headcount_tile":
            assert sheet["context"] == dates, name  # decision 7
        else:
            assert set(sheet["context"]) <= set(dates), name
    assert date_helpers == {WEEK_HELPER, *DATE_HELPERS.values()}, sorted(date_helpers)
    assert helpers[WEEK_HELPER]["tables"] == [DATE]
    for table, caption in DATE_HELPERS.items():
        assert helpers[caption]["tables"] == [table], caption


def test_dashboards_match_sketches():
    data = spec()
    dashboards = {d["sketch"]: d for d in data["workbook"]["dashboards"]}
    assert set(dashboards) == set(sketches())
    expected = expected_worksheets()
    for stem, sketch in sketches().items():
        board = dashboards[stem]
        assert board["name"] == sketch["dashboard"], stem
        assert board["title"] == board["name"], stem  # on screen: the name, not the question
        assert board["headline"] == sketch["headline"], stem
        on_board = {name for name, stems in expected.items() if stem in stems}
        assert set(board["worksheets"]) == on_board, (
            stem,
            sorted(set(board["worksheets"]) ^ on_board),
        )
        assert set(board["controls"]) == CONTROLS, stem
        want = sorted(
            (
                a["source"],
                # the absence tile's weekly chart is a worksheet of its own: both are targets
                tuple(
                    sorted(a["targets"] + ["absence_sparkline"] * ("absence_tile" in a["targets"]))
                ),
                a["kind"],
                tuple(sorted(map_dimension(f, data) for f in a["fields"])),
            )
            for a in sketch["click_actions"]
        )
        found = sorted(
            (
                a["source"],
                tuple(sorted(a["targets"])),
                a["kind"],
                tuple(sorted(a["fields"])),
            )
            for a in board["actions"]
        )
        assert found == want, stem


def test_colours_tooltips_and_markers():
    data = spec()
    palette = load(SKETCHES / "palette.yml")["sites"]
    assert data["colours"] == {SITE: palette}
    metrics = glossary()
    by_caption = {f["caption"]: f for f in fields(data)}
    events = {e["id"]: e for e in load(SCENARIO)["events"]}
    charts = {}
    for sketch in sketches().values():
        for element in elements(sketch):
            if element.get("event_markers"):
                charts[element["id"]] = element["event_ids"]
    assert charts
    by_site = {
        "overtime_by_month_site",
        "missing_clock_outs_by_week_site",
        "turnover_by_month_site",
    }
    for name, sheet in worksheets(data).items():
        assert sheet["colour"] in (None, SITE), (name, sheet["colour"])
        if name in by_site:
            assert sheet["colour"] == SITE, name
        field = by_caption[sheet["field"]]
        if field["kind"] == "glossary":
            metric = metrics[field["glossary"]]
            tooltip = " ".join(sheet["tooltip"].split())
            assert metric["name"] in tooltip, name
            assert first_sentence(metric["definition"]) in tooltip, name
        markers = sheet["event_markers"] or []
        assert [m["event"] for m in markers] == list(charts.get(name, [])), name
        for marker in markers:
            assert str(marker["date"]) == str(events[marker["event"]]["date"]), (name, marker)
            assert marker["label"].strip(), (name, marker)


def test_visible_columns_are_exactly_used():
    data = spec()
    columns = schema_columns()
    captions = {f["caption"] for f in fields(data)}
    parameters = {p["name"] for p in data["workbook"]["parameters"]}
    used: set[str] = set()
    for rel in data["data_source"]["relationships"]:
        used |= {rel["parent"], rel["child"]}
    for field in fields(data):
        for token in TOKEN.findall(body(field["formula"])):
            if token in parameters or token in captions:
                continue
            ref = owner(token, field["tables"], columns)
            assert ref, (field["caption"], token)
            used.add(ref)
    for sheet in worksheets(data).values():
        names = [*sheet["dimensions"], *sheet["chart_filters"]]
        names += [sheet["colour"]] if sheet["colour"] else []
        used |= {n for n in names if n not in captions}
    for board in data["workbook"]["dashboards"]:
        used |= {c for c in board["controls"] if "." in c}
        for action in board["actions"]:
            used |= {f for f in action["fields"] if f not in captions}
    visible = {
        f"{t}.{c}" for t, cols in data["data_source"]["visible_columns"].items() for c in cols
    }
    assert visible == used, (sorted(visible - used), sorted(used - visible))
