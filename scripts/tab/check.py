"""The 14 checks of `make tableau-check` (docs/phases/P4.md, "The 14 checks").

`check(model, spec, glossary, palette)` compares a parsed workbook (`parse`, below, builds it from
the site's REST records, the downloaded workbook and data source, and Snowflake's information
schema) with `tableau/workbook.yml`. It is pure: no Tableau and no Snowflake. `main` is
`make tableau-check`.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any
from xml.etree.ElementTree import Element

import yaml

from tab import settings, xmlmodel

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / "tableau" / "workbook.yml"
GLOSSARY = ROOT / "spec" / "glossary.yml"
PALETTE = ROOT / "tableau" / "sketches" / "palette.yml"

Result = tuple[str, bool, str]


def _lines(formula: str) -> list[str]:
    """A formula as its trimmed, non-empty lines (the comparison the checks use)."""
    return [line.strip() for line in formula.splitlines() if line.strip()]


def _words(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _diff(name: str, want: list[Any], got: list[Any]) -> str:
    """What is missing and what is extra, for a detail line."""
    missing = [x for x in want if x not in got]
    extra = [x for x in got if x not in want]
    parts = []
    if missing:
        parts.append(f"missing {_few(missing)}")
    if extra:
        parts.append(f"extra {_few(extra)}")
    return f"{name}: " + "; ".join(parts) if parts else ""


def _few(items: list[Any], limit: int = 5) -> str:
    """A list for a detail line: the first few items, then how many more."""
    shown = ", ".join(str(item) for item in items[:limit])
    return f"[{shown}]" if len(items) <= limit else f"[{shown}, and {len(items) - limit} more]"


def _same(name: str, want: list[Any], got: list[Any]) -> str:
    """A detail line when two lists differ as sets or in how often an item occurs, else ''."""
    if sorted(map(repr, want)) == sorted(map(repr, got)):
        return ""
    return _diff(name, want, got) or f"{name}: expected {want}, found {got}"


def _check_project(model, spec, glossary, palette) -> tuple[bool, str]:
    wanted_book, wanted_source = spec["workbook"]["name"], spec["data_source"]["name"]
    problems = [
        _same("workbooks", [wanted_book], model["project"]["workbooks"]),
        _same("data sources", [wanted_source], model["project"]["data_sources"]),
    ]
    problems = [p for p in problems if p]
    return not problems, "; ".join(problems) or "one workbook and one data source"


def _check_dashboards(model, spec, glossary, palette) -> tuple[bool, str]:
    wanted = [(d["name"], d["title"]) for d in spec["workbook"]["dashboards"]]
    found = [(d["name"], d["title"]) for d in model["workbook"]["dashboards"]]
    problem = _same("dashboards", wanted, found)
    return not problem, problem or f"{len(found)} dashboards, as specified"


def _check_data_source(model, spec, glossary, palette) -> tuple[bool, str]:
    problem = _same(
        "data sources", [spec["data_source"]["name"]], model["workbook"]["data_sources"]
    )
    return not problem, problem or "the workbook uses only the published data source"


def _check_extract(model, spec, glossary, palette) -> tuple[bool, str]:
    source = model["data_source"]
    if source.get("kind") != "snowflake":
        return False, f"the connection is {source.get('kind')!r}, not snowflake"
    if not source.get("has_extract"):
        return False, "the data source is not stored as an extract"
    return True, "a Snowflake connection, stored as an extract"


def _when(text: str | None) -> dt.datetime | None:
    if not text:
        return None
    moment = dt.datetime.fromisoformat(text)
    return moment if moment.tzinfo else moment.replace(tzinfo=dt.UTC)


def _check_refreshed(model, spec, glossary, palette) -> tuple[bool, str]:
    """Check 5. `refreshed_at` is the extract's own record in the downloaded data source: the end
    of its latest successful refresh event, else the `update-time` of its connection
    (`xmlmodel.extract_refreshed_at`). The site's `updated_at` is not used: a republish or a
    connection edit moves it. The site's job list does not name the data source of a job."""
    refreshed, built = (
        _when(model["data_source"].get("refreshed_at")),
        _when(model.get("warehouse_built_at")),
    )
    if refreshed is None:
        return False, "the extract has no refresh time"
    if built is None:
        return False, "the marts have no build time"
    if refreshed <= built:
        return False, "the extract was last refreshed before the marts were last built"
    return True, "the extract is newer than the marts"


def _check_hidden_fields(model, spec, glossary, palette) -> tuple[bool, str]:
    want, got = spec["data_source"]["visible_columns"], model["data_source"]["visible_columns"]
    problems = []
    for table in sorted(set(want) | set(got)):
        problem = _same(table, sorted(want.get(table, [])), sorted(got.get(table, [])))
        if problem:
            problems.append(problem)
    return not problems, "; ".join(problems) or "exactly the specified columns are visible"


def _check_model(model, spec, glossary, palette) -> tuple[bool, str]:
    source, wanted = model["data_source"], spec["data_source"]
    key = lambda r: f"{r['parent']} -> {r['child']}"  # noqa: E731
    problems = []
    if source.get("root") != wanted["root"]:
        problems.append(f"root: expected {wanted['root']}, found {source.get('root')}")
    problem = _same(
        "relationships",
        [key(r) for r in wanted["relationships"]],
        [key(r) for r in source["relationships"]],
    )
    if problem:
        problems.append(problem)
    return not problems, "; ".join(problems) or "the root and relationships are as specified"


def _check_parameters(model, spec, glossary, palette) -> tuple[bool, str]:
    want = [(p["name"], str(p["default"])) for p in spec["workbook"]["parameters"]]
    got = [(p["name"], str(p["default"])) for p in model["workbook"]["parameters"]]
    problem = _same("parameters", want, got)
    return not problem, problem or "date_from and date_to, with their defaults"


def _check_calculated_fields(model, spec, glossary, palette) -> tuple[bool, str]:
    want = {f["caption"]: _lines(f["formula"]) for f in spec["workbook"]["calculated_fields"]}
    got: dict[str, list[str]] = {}
    for field in model["workbook"]["calculated_fields"]:
        got[field["caption"]] = _lines(field["formula"])
    problems = []
    problem = _same("calculated fields", sorted(want), sorted(got))
    if problem:
        problems.append(problem)
    for caption in sorted(set(want) & set(got)):
        if want[caption] != got[caption]:
            problems.append(f"the formula of {caption!r} differs")
    return not problems, "; ".join(problems) or f"{len(want)} calculated fields, as specified"


def _check_worksheets(model, spec, glossary, palette) -> tuple[bool, str]:
    book = model["workbook"]
    problems = []
    in_book = {w["name"] for w in book["worksheets"]}
    absent = [w["name"] for w in spec["workbook"]["worksheets"] if w["name"] not in in_book]
    if absent:
        problems.append(f"worksheets not in the workbook: {_few(absent)}")
    # a worksheet with `published: false` is hidden (P6-T4): only the dashboards are views
    views = [d["name"] for d in spec["workbook"]["dashboards"]]
    views += [
        w["name"] for w in spec["workbook"]["worksheets"] if w.get("published", True) is not False
    ]
    problem = _same("published views", views, list(book["views"]))
    if problem:
        problems.append(problem)
    found = {d["name"]: d for d in book["dashboards"]}
    on_board: dict[str, list[str]] = {d["name"]: [] for d in spec["workbook"]["dashboards"]}
    for sheet in spec["workbook"]["worksheets"]:
        for board in spec["workbook"]["dashboards"]:
            if board["sketch"] in sheet["dashboards"]:
                on_board[board["name"]].append(sheet["name"])
    for name, wanted in on_board.items():
        if name not in found:
            problems.append(f"dashboard {name!r} not found")
            continue
        problem = _same(f"worksheets on {name!r}", wanted, found[name]["worksheets"])
        if problem:
            problems.append(problem)
    return not problems, "; ".join(problems) or "the published views are as the spec says"


def _check_filters(model, spec, glossary, palette) -> tuple[bool, str]:
    book = model["workbook"]
    sheets = {w["name"]: w for w in book["worksheets"]}
    problems = []
    absent = [w["name"] for w in spec["workbook"]["worksheets"] if w["name"] not in sheets]
    if absent:
        problems.append(f"worksheets not found: {_few(absent)}")
    for want in spec["workbook"]["worksheets"]:
        got = sheets.get(want["name"])
        if got is None:
            continue
        for label, key in (("filters", "filters"), ("context filters", "context")):
            problem = _same(f"{want['name']} {label}", list(want[key]), list(got[key]))
            if problem:
                problems.append(problem)
        wanted_chart = {k: sorted(map(str, v)) for k, v in want["chart_filters"].items()}
        found_chart = {k: sorted(map(str, v)) for k, v in got["chart_filters"].items()}
        if wanted_chart != found_chart:
            problems.append(
                f"{want['name']} chart filters: expected {wanted_chart}, found {found_chart}"
            )
    boards = {d["name"]: d for d in book["dashboards"]}
    for want_board in spec["workbook"]["dashboards"]:
        board = boards.get(want_board["name"])
        if board is None:
            problems.append(f"dashboard {want_board['name']!r} not found")
            continue
        problem = _same(
            f"{want_board['name']} controls", list(want_board["controls"]), list(board["controls"])
        )
        if problem:
            problems.append(problem)
    return not problems, "; ".join(problems) or "filters and controls are as specified"


def _action(item: dict[str, Any]) -> str:
    targets = ",".join(sorted(item["targets"]))
    fields = ",".join(sorted(item["fields"]))
    return f"{item['kind']} {item['source']} -> {targets} on {fields}"


def _check_actions(model, spec, glossary, palette) -> tuple[bool, str]:
    boards = {d["name"]: d for d in model["workbook"]["dashboards"]}
    problems = []
    for want in spec["workbook"]["dashboards"]:
        board = boards.get(want["name"])
        if board is None:
            problems.append(f"dashboard {want['name']!r} not found")
            continue
        problem = _same(
            f"{want['name']} actions",
            [_action(a) for a in want["actions"]],
            [_action(a) for a in board["actions"]],
        )
        if problem:
            problems.append(problem)
    return not problems, "; ".join(problems) or "every dashboard has its actions"


def _check_colours(model, spec, glossary, palette) -> tuple[bool, str]:
    site = "mart_dim_department.site_id"
    sites = {k: str(v).upper() for k, v in palette["sites"].items()}
    maps = [
        (w["name"], w["colours"][site])
        for w in model["workbook"]["worksheets"]
        if site in w["colours"]
    ]
    if not maps:
        return False, "no worksheet colours its marks by site"
    problems = []
    for name, colours in maps:
        for value, colour in sites.items():
            got = str(colours.get(value, "")).upper()
            if got != colour:
                problems.append(f"{name}: {value} is {got or 'unset'}, expected {colour}")
    return not problems, "; ".join(problems) or f"{len(maps)} worksheets use the site colours"


def _check_tooltips(model, spec, glossary, palette) -> tuple[bool, str]:
    metrics = {m["id"]: m for m in glossary["metrics"]}
    by_caption = {
        f["caption"]: metrics[f["glossary"]]
        for f in spec["workbook"]["calculated_fields"]
        if f["kind"] == "glossary"
    }
    sheets = {w["name"]: w for w in model["workbook"]["worksheets"]}
    problems, shown = [], 0
    for want in spec["workbook"]["worksheets"]:
        metric = by_caption.get(want["field"])
        if metric is None:
            continue
        shown += 1
        got = sheets.get(want["name"])
        tooltip = _words(got["tooltip"]) if got else ""
        first = _words(str(metric["definition"]).split(". ")[0])
        lacks = [
            label
            for label, part in (("name", _words(metric["name"])), ("definition", first))
            if part not in tooltip
        ]
        if lacks:
            problems.append(f"{want['name']} lacks the metric's {' and '.join(lacks)}")
    if problems:
        return False, f"tooltips: {_few(problems)}"
    return True, f"{shown} tooltips carry name and definition"


CHECKS: list[tuple[str, Callable[..., tuple[bool, str]]]] = [
    ("project", _check_project),
    ("dashboards", _check_dashboards),
    ("data-source", _check_data_source),
    ("extract", _check_extract),
    ("refreshed", _check_refreshed),
    ("hidden-fields", _check_hidden_fields),
    ("model", _check_model),
    ("parameters", _check_parameters),
    ("calculated-fields", _check_calculated_fields),
    ("worksheets", _check_worksheets),
    ("filters", _check_filters),
    ("actions", _check_actions),
    ("colours", _check_colours),
    ("tooltips", _check_tooltips),
]


def check(
    model: dict[str, Any], spec: dict[str, Any], glossary: dict[str, Any], palette: dict[str, Any]
) -> list[Result]:
    """The 14 checks, in order, as (name, ok, detail)."""
    results: list[Result] = []
    for name, run in CHECKS:
        try:
            ok, detail = run(model, spec, glossary, palette)
        except (KeyError, TypeError, ValueError) as exc:
            ok, detail = False, f"the parsed workbook lacks {type(exc).__name__}: {exc}"
        results.append((name, ok, detail))
    return results


# ---------------------------------------------------------------------------- the live parse


def parse(
    records: dict[str, Any],
    source_xml: Element | None,
    book_xml: Element | None,
) -> dict[str, Any]:
    """The parsed workbook (docs/phases/P4.md, "The parsed workbook") from what the site holds.

    `records` are the REST facts: `workbooks` and `data_sources` (names in the project),
    `source` (name, kind, has_extract and `content_url` of the published data source; its refresh
    time comes from the extract's own record in the downloaded XML, not from the site. When
    `content_url` is given, the workbook's `sqlproxy` connection must name it; without it that is
    not checked. With no `source` at all, nothing counts as the published data source), `book`
    (name),
    `views` (names) and `built_at` (the marts' latest build, UTC ISO). The XML is the downloaded
    data source and workbook, without their extract. A part that is missing from the site (no
    workbook, or no data source) parses as empty, so that its checks fail with a clear detail.
    """
    source = xmlmodel.parse_source(source_xml) if source_xml is not None else {}
    fields = source.get("fields", {})
    record = records.get("source")
    # no data source on the site: an empty content URL, which no `sqlproxy` names, so check 3
    # fails rather than skipping; fake records with a source but no content URL: not checked
    published = record.get("content_url") if record is not None else ""
    record = record or {}
    book = (
        xmlmodel.parse_workbook(book_xml, fields, published)
        if book_xml is not None
        else {
            "data_sources": [],
            "parameters": [],
            "calculated_fields": [],
            "worksheets": [],
            "dashboards": [],
        }
    )
    return {
        "project": {
            "workbooks": list(records["workbooks"]),
            "data_sources": list(records["data_sources"]),
        },
        "data_source": {
            "name": record.get("name"),
            "kind": record.get("kind") or source.get("kind"),
            "has_extract": bool(record.get("has_extract")),
            "refreshed_at": source.get("refreshed_at"),
            "root": source.get("root"),
            "relationships": source.get("relationships", []),
            "visible_columns": source.get("visible_columns", {}),
        },
        "warehouse_built_at": records.get("built_at"),
        "workbook": {
            "name": (records.get("book") or {}).get("name"),
            "views": list(records.get("views", [])),
            **book,
        },
    }


def _marts_built_at() -> str | None:
    """The latest `last_altered` of the schema's mart tables, in UTC (read-only)."""
    sys.path.insert(0, str(ROOT / "scripts" / "gates"))
    from sfconn import connect

    with connect() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "select max(last_altered) from TEST_SANDBOX.INFORMATION_SCHEMA.TABLES "
            "where table_schema = 'ASSIGNMENT_ITAY' and startswith(table_name, 'MART_')"
        )
        value = cursor.fetchone()[0]
    return value.astimezone(dt.UTC).isoformat() if value else None


def fetch(server: Any, spec: dict[str, Any], folder: Path) -> dict[str, Any]:
    """Lists the project, downloads the workbook and data source without their extracts into
    `folder`, and parses them. Read-only on Tableau and on Snowflake."""
    import tableauserverclient as tsc

    project = spec["project"]
    books = [b for b in tsc.Pager(server.workbooks) if b.project_name == project]
    sources = [d for d in tsc.Pager(server.datasources) if d.project_name == project]
    want_book, want_source = spec["workbook"]["name"], spec["data_source"]["name"]
    book = next((b for b in books if b.name == want_book), None)
    source = next((d for d in sources if d.name == want_source), None)
    records: dict[str, Any] = {
        "workbooks": [b.name for b in books],
        "data_sources": [d.name for d in sources],
        "views": [],
        "built_at": _marts_built_at(),
    }
    source_xml = book_xml = None
    if source is not None:
        target = str(folder / "source")
        path = server.datasources.download(source.id, filepath=target, include_extract=False)
        source_xml = xmlmodel.read_xml(Path(path))
        records["source"] = {
            "name": source.name,
            "kind": source.datasource_type,
            "has_extract": source.has_extracts,
            # never None here, so the `sqlproxy` check always runs on the site's records; an
            # empty one (the site gave none) fails check 3 rather than skipping it
            "content_url": source.content_url or "",
        }
    if book is not None:
        target = str(folder / "book")
        path = server.workbooks.download(book.id, filepath=target, include_extract=False)
        book_xml = xmlmodel.read_xml(Path(path))
        server.workbooks.populate_views(book)
        records["views"] = [v.name for v in book.views]
        records["book"] = {"name": book.name}
    return parse(records, source_xml, book_xml)


def main(argv: list[str] | None = None) -> int:
    """`make tableau-check`: `ok <name>` or `fail <name>: <detail>`, then `checks: N ok of 14`."""
    spec = yaml.safe_load(WORKBOOK.read_text())
    glossary = yaml.safe_load(GLOSSARY.read_text())
    palette = yaml.safe_load(PALETTE.read_text())
    try:
        with settings.connect() as server, tempfile.TemporaryDirectory(prefix="tab-") as folder:
            model = fetch(server, spec, Path(folder))
    except (settings.MissingSetting, settings.SignInFailed) as exc:
        print(f"cannot run: {exc}")
        print(f"checks: 0 ok of {len(CHECKS)}")
        return 1
    except Exception as exc:  # a message may name the server or the account: print the type only
        print(f"cannot run: {type(exc).__name__}")
        print(f"checks: 0 ok of {len(CHECKS)}")
        return 1
    results = check(model, spec, glossary, palette)
    for name, ok, detail in results:
        print(f"ok {name}" if ok else f"fail {name}: {detail}")
    passed = sum(1 for _, ok, _ in results if ok)
    print(f"checks: {passed} ok of {len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
