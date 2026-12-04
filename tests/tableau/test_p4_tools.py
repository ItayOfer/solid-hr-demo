"""P4-T4 acceptance: the pure parts of `scripts/tab/` (docs/phases/P4.md, "The 14 checks",
"Reference SQL and parity", "Tableau sign-in"). Fakes only: no Tableau, no Snowflake. The parsed
workbook is built from the real `tableau/workbook.yml` by `model_from` below; `make tableau-check`
and `make tableau-parity` (T4.2, T4.3) run the same functions on the published workbook."""

from __future__ import annotations

import copy
import datetime as dt
from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = pytest.mark.xfail(strict=True)

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / "tableau" / "workbook.yml"
GLOSSARY = ROOT / "spec" / "glossary.yml"
PALETTE = ROOT / "tableau" / "sketches" / "palette.yml"
CHECKS = [
    "project",
    "dashboards",
    "data-source",
    "extract",
    "refreshed",
    "hidden-fields",
    "model",
    "parameters",
    "calculated-fields",
    "worksheets",
    "filters",
    "actions",
    "colours",
    "tooltips",
]
SITE = "mart_dim_department.site_id"
SENTINELS = {
    "TABLEAU_SERVER_URL": "https://xxserverxx.example",
    "TABLEAU_SITE_CONTENT_URL": "xxsitexx",
    "TABLEAU_PAT_NAME": "xxnamexx",
    "TABLEAU_PAT_SECRET": "xxsecretxx",
}
OVERTIME = {
    "worksheet": "overtime_by_month_site",
    "metric": "avg_weekly_overtime_hours",
    "unit": "hours",
    "columns": ["month_start_date", "site_id", "value"],
    "sql": "select ... where ({site} is null or site_id = {site})",
}
TURNOVER = {
    "worksheet": "turnover_tile",
    "metric": "voluntary_turnover_rate",
    "unit": "percent",
    "columns": ["value"],
    "sql": "select ... where ({site} is null or site_id = {site})",
}
HEADCOUNT = {
    "worksheet": "headcount_tile",
    "metric": "headcount",
    "unit": "count",
    "columns": ["value"],
    "sql": "",
}
DATA_AS_OF = {
    "worksheet": "data_as_of",
    "metric": None,
    "unit": "date",
    "columns": ["value"],
    "sql": "",
}
RISK = {
    "worksheet": "risk_matrix",
    "metric": "voluntary_turnover_rate",
    "unit": "percent",
    "columns": ["overtime_streak_band", "promotion_gap_band", "pay_basis", "value"],
    "sql": "",
}
MANAGERS = {
    "worksheet": "turnover_by_manager",
    "metric": "voluntary_turnover_rate",
    "unit": "percent",
    "columns": ["manager_employee_id", "value"],
    "sql": "",
}


def load(path: Path) -> Any:
    assert path.exists(), f"{path.relative_to(ROOT)} does not exist"
    return yaml.safe_load(path.read_text())


def model_from(spec: dict[str, Any], palette: dict[str, Any]) -> dict[str, Any]:
    """The parsed workbook a perfect build would give (docs/phases/P4.md, "The parsed workbook")."""
    source, book = spec["data_source"], spec["workbook"]
    boards = book["dashboards"]
    stems = {d["sketch"]: d["name"] for d in boards}
    sheets = []
    for sheet in book["worksheets"]:
        colours = {sheet["colour"]: dict(palette["sites"])} if sheet["colour"] == SITE else {}
        sheets.append(
            {
                "name": sheet["name"],
                "filters": list(sheet["filters"]),
                "context": list(sheet["context"]),
                "chart_filters": copy.deepcopy(sheet["chart_filters"]),
                "colours": colours,
                "tooltip": sheet["tooltip"],
            }
        )
    on_board = {
        stems[stem]: [w["name"] for w in book["worksheets"] if stem in w["dashboards"]]
        for stem in stems
    }
    return {
        "project": {"workbooks": [book["name"]], "data_sources": [source["name"]]},
        "data_source": {
            "name": source["name"],
            "kind": "snowflake",
            "has_extract": True,
            "refreshed_at": "2026-12-05T09:00:00+00:00",
            "root": source["root"],
            "relationships": copy.deepcopy(source["relationships"]),
            "visible_columns": copy.deepcopy(source["visible_columns"]),
        },
        "warehouse_built_at": "2026-12-04T10:00:00+00:00",
        "workbook": {
            "name": book["name"],
            "data_sources": [source["name"]],
            "views": [w["name"] for w in book["worksheets"]] + [d["name"] for d in boards],
            "parameters": [
                {"name": p["name"], "default": str(p["default"])} for p in book["parameters"]
            ],
            "calculated_fields": [
                {"caption": f["caption"], "formula": f["formula"]}
                for f in book["calculated_fields"]
            ],
            "worksheets": sheets,
            "dashboards": [
                {
                    "name": d["name"],
                    "title": d["title"],
                    "worksheets": on_board[d["name"]],
                    "controls": list(d["controls"]),
                    "actions": [
                        {k: copy.deepcopy(a[k]) for k in ("source", "targets", "kind", "fields")}
                        for a in d["actions"]
                    ],
                }
                for d in boards
            ],
        },
    }


def inputs() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    spec, glossary, palette = load(WORKBOOK), load(GLOSSARY), load(PALETTE)
    return model_from(spec, palette), spec, glossary, palette


def results(
    model: dict[str, Any], spec: dict[str, Any], glossary: Any, palette: Any
) -> dict[str, bool]:
    from tab import check

    found = check.check(model, spec, glossary, palette)
    assert [name for name, _, _ in found] == CHECKS
    return {name: ok for name, ok, _ in found}


def failing(model, spec, glossary, palette) -> list[str]:
    return [name for name, ok in results(model, spec, glossary, palette).items() if not ok]


def test_check_passes_a_matching_workbook():
    model, spec, glossary, palette = inputs()
    assert failing(model, spec, glossary, palette) == []


def test_check_finds_each_problem():
    model, spec, glossary, palette = inputs()
    book = model["workbook"]

    def broken(change):
        copy_ = copy.deepcopy(model)
        change(copy_)
        return copy_

    first_formula = book["calculated_fields"][0]["formula"]
    table = next(iter(model["data_source"]["visible_columns"]))
    hidden = "is_weekend" if table == "mart_dim_date" else "zz_unused_column"
    cases = {
        "project": lambda m: m["project"]["workbooks"].append("Another workbook"),
        "dashboards": lambda m: m["workbook"]["dashboards"].append(
            {"name": "Extra", "title": "Extra", "worksheets": [], "controls": [], "actions": []}
        ),
        "data-source": lambda m: m["workbook"]["data_sources"].append("Another source"),
        "extract": lambda m: m["data_source"].update(has_extract=False),
        "refreshed": lambda m: m["data_source"].update(refreshed_at="2026-12-04T09:59:00+00:00"),
        "hidden-fields": lambda m: m["data_source"]["visible_columns"][table].append(hidden),
        "model": lambda m: m["data_source"]["relationships"][0].update(
            child="mart_fct_lifecycle_event.department_id"
        ),
        "parameters": lambda m: m["workbook"]["parameters"][0].update(default="2024-01-01"),
        "calculated-fields": lambda m: m["workbook"]["calculated_fields"][0].update(
            formula=first_formula.replace("1", "2", 1)
            if "1" in first_formula
            else first_formula + "+"
        ),
        "worksheets": lambda m: m["workbook"]["views"].remove(
            m["workbook"]["worksheets"][0]["name"]
        ),
        "filters": lambda m: m["workbook"]["worksheets"][0]["filters"].append("extra filter"),
        "actions": lambda m: m["workbook"]["dashboards"][0]["actions"].pop(),
        "colours": lambda m: next(w for w in m["workbook"]["worksheets"] if w["colours"])[
            "colours"
        ][SITE].update(south="#000000"),
        "tooltips": lambda m: next(
            w for w in m["workbook"]["worksheets"] if w["name"] == "headcount_tile"
        ).update(tooltip="Headcount"),
    }
    assert list(cases) == CHECKS
    for name, change in cases.items():
        assert failing(broken(change), spec, glossary, palette) == [name], name


def test_check_ignores_formula_whitespace():
    model, spec, glossary, palette = inputs()
    for field in model["workbook"]["calculated_fields"]:
        lines = field["formula"].strip().splitlines()
        field["formula"] = "\n\n".join("   " + line.strip() + "  " for line in lines) + "\n\n"
    assert failing(model, spec, glossary, palette) == []


def test_compare_reads_tableau_text():
    from tab import parity

    csv_text = "Month of month_start_date,site_id,Average weekly overtime per hourly worker\n"
    csv_text += 'January 2023,north,"1,234.50"\n1/2/2023,south,3.2\n'
    csv_text += '2023-03-01,north,\n"March 4, 2023",south,2\n'
    rows = parity.read_view(csv_text, OVERTIME, "Average weekly overtime per hourly worker")
    assert rows == [
        {"month_start_date": dt.date(2023, 1, 1), "site_id": "north", "value": 1234.5},
        {"month_start_date": dt.date(2023, 1, 2), "site_id": "south", "value": 3.2},
        {"month_start_date": dt.date(2023, 3, 1), "site_id": "north", "value": None},
        {"month_start_date": dt.date(2023, 3, 4), "site_id": "south", "value": 2.0},
    ]
    tile = parity.read_view(
        "Voluntary turnover rate (monthly)\n2.64%\n", TURNOVER, "Voluntary turnover rate (monthly)"
    )
    assert tile[0]["value"] == pytest.approx(0.0264)
    managers = parity.read_view(
        'manager_employee_id,Voluntary turnover rate (monthly)\n"4,012",6.10%\n',
        MANAGERS,
        "Voluntary turnover rate (monthly)",
    )
    assert managers[0]["manager_employee_id"] == 4012
    assert managers[0]["value"] == pytest.approx(0.061)
    as_of = parity.read_view("data as of\n30 November 2026\n", DATA_AS_OF, "data as of")
    assert as_of == [{"value": dt.date(2026, 11, 30)}]
    view = parity.read_view(
        "overtime streak band,promotion gap band,pay_basis,Voluntary turnover rate (monthly)\n"
        "0,24+,hourly,5.00%\n",
        RISK,
        "Voluntary turnover rate (monthly)",
    )
    ref = [
        {
            "overtime_streak_band": "0",
            "promotion_gap_band": "24+",
            "pay_basis": "hourly",
            "value": 0.05,
        }
    ]
    assert parity.compare(view, ref, RISK)[0] is True


def test_compare_matches_columns_by_name():
    from tab import parity

    csv_text = (
        "Number of Records,Week of month_start_date,Site Id (mart_fct_employee_month),"
        "AVERAGE WEEKLY OVERTIME PER HOURLY WORKER\n12,2023-01-01,north,4.1\n"
    )
    rows = parity.read_view(csv_text, OVERTIME, "Average weekly overtime per hourly worker")
    assert rows == [{"month_start_date": dt.date(2023, 1, 1), "site_id": "north", "value": 4.1}]
    with pytest.raises(ValueError, match="site_id"):
        parity.read_view(
            "Month of month_start_date,Average weekly overtime per hourly worker\n2023-01-01,4.1\n",
            OVERTIME,
            "Average weekly overtime per hourly worker",
        )


def test_compare_finds_wrong_rows():
    from tab import parity

    ref = [
        {"month_start_date": dt.date(2023, 1, 1), "site_id": "north", "value": 4.0},
        {"month_start_date": dt.date(2023, 1, 1), "site_id": "south", "value": 3.0},
    ]
    view = copy.deepcopy(ref)
    view[0]["value"] = 4.0099
    assert parity.compare(view, ref, OVERTIME)[0] is True
    view[0]["value"] = 4.0101
    assert parity.compare(view, ref, OVERTIME)[0] is False
    assert parity.compare(ref[:1], ref, OVERTIME)[0] is False  # a reference row the view lacks
    extra = [*ref, {"month_start_date": dt.date(2023, 2, 1), "site_id": "north", "value": 1.0}]
    assert parity.compare(extra, ref, OVERTIME)[0] is False  # a view row the reference lacks
    rate = [{"value": 0.02645}]
    assert parity.compare([{"value": 0.02654}], rate, TURNOVER)[0] is True
    assert parity.compare([{"value": 0.02656}], rate, TURNOVER)[0] is False
    assert parity.compare([{"value": 899}], [{"value": 899}], HEADCOUNT)[0] is True
    assert parity.compare([{"value": 898}], [{"value": 899}], HEADCOUNT)[0] is False
    for unit in ("days", "usd"):
        check = {**HEADCOUNT, "unit": unit}
        assert parity.compare([{"value": 10.0099}], [{"value": 10.0}], check)[0] is True, unit
        assert parity.compare([{"value": 10.0101}], [{"value": 10.0}], check)[0] is False, unit
    day = {**HEADCOUNT, "worksheet": "data_as_of", "metric": None, "unit": "date"}
    as_of = [{"value": dt.date(2026, 11, 30)}]
    assert parity.compare([{"value": dt.date(2026, 11, 30)}], as_of, day)[0] is True
    assert parity.compare([{"value": dt.date(2026, 11, 29)}], as_of, day)[0] is False
    assert parity.compare([{"value": None}], [{"value": None}], TURNOVER)[0] is True
    assert parity.compare([{"value": None}], [{"value": 0.0}], TURNOVER)[0] is False
    assert parity.compare([{"value": 0.0}], [{"value": None}], TURNOVER)[0] is False


def test_export_is_stable():
    from tab import parity

    rows = [
        {"month_start_date": dt.date(2023, 2, 1), "site_id": "north", "value": 4.123456789},
        {"month_start_date": dt.date(2023, 1, 1), "site_id": "south", "value": 3.0},
        {"month_start_date": dt.date(2023, 1, 1), "site_id": "north", "value": None},
    ]
    first = parity.export(rows, OVERTIME)
    assert first == parity.export(list(reversed(rows)), OVERTIME)
    assert first.splitlines() == [
        "month_start_date,site_id,value",
        "2023-01-01,north,",
        "2023-01-01,south,3.000000",
        "2023-02-01,north,4.123457",
    ]
    assert parity.export([{"value": 899}], HEADCOUNT) == "value\n899\n"


def test_settings_never_shown(tmp_path):
    from tab import settings

    env = tmp_path / ".env"
    lines = [f"{key}={value}" for key, value in SENTINELS.items()]
    env.write_text("\n".join(["SNOWFLAKE_SCHEMA=ASSIGNMENT_ITAY", *lines, "OTHER=1"]) + "\n")
    found = settings.read_settings(env)
    assert found.server_url == SENTINELS["TABLEAU_SERVER_URL"]
    assert found.site == SENTINELS["TABLEAU_SITE_CONTENT_URL"]
    assert found.token_name == SENTINELS["TABLEAU_PAT_NAME"]
    assert found.token_secret == SENTINELS["TABLEAU_PAT_SECRET"]
    for shown in (repr(found), str(found)):
        assert not any(value in shown for value in SENTINELS.values()), shown


def test_missing_setting_names_only_the_key(tmp_path):
    from tab import settings

    env = tmp_path / ".env"
    kept = {k: v for k, v in SENTINELS.items() if k != "TABLEAU_PAT_SECRET"}
    env.write_text("\n".join(f"{k}={v}" for k, v in kept.items()) + "\nTABLEAU_PAT_SECRET=\n")
    with pytest.raises(settings.MissingSetting) as caught:
        settings.read_settings(env)
    message = str(caught.value)
    assert "TABLEAU_PAT_SECRET" in message
    assert not any(value in message for value in SENTINELS.values()), message
    env.write_text("\n".join(f"{k}={v}" for k, v in kept.items()) + "\n")  # the key absent
    with pytest.raises(settings.MissingSetting) as caught:
        settings.read_settings(env)
    message = str(caught.value)
    assert "TABLEAU_PAT_SECRET" in message
    assert not any(value in message for value in SENTINELS.values()), message
