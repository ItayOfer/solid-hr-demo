"""P4-T3 unit tests (ADR-015): the layout preview (`scripts/tab/preview.py`, step 1) and the
generator (`scripts/tab/build.py`, step 2): its guard against a fake server, values never shown,
the field names of decision 2, and the dashboards' zones.

Everything here is offline: fake Tableau servers, fake sign-in values and fake Snowflake fields.
"""

from __future__ import annotations

import ast
import re
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from tab import build, preview

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = yaml.safe_load((ROOT / "tableau" / "layout.yml").read_text())
SPEC = yaml.safe_load((ROOT / "tableau" / "workbook.yml").read_text())
SKETCHES = sorted(LAYOUT["dashboards"])
SVG = "{http://www.w3.org/2000/svg}"


def zone_elements(root: ET.Element) -> dict[str, ET.Element]:
    return {g.attrib["data-item"]: g for g in root.iter(f"{SVG}g") if "data-item" in g.attrib}


@pytest.mark.parametrize("sketch", SKETCHES)
def test_preview_is_deterministic(sketch):
    assert preview.render(sketch) == preview.render(sketch)


@pytest.mark.parametrize("sketch", SKETCHES)
def test_preview_is_plain_svg_at_the_layout_size(sketch):
    text = preview.render(sketch)
    root = ET.fromstring(text)
    size = LAYOUT["dashboards"][sketch]["size"]
    assert root.tag == f"{SVG}svg"
    assert (int(root.attrib["width"]), int(root.attrib["height"])) == (
        size["width"],
        size["height"],
    )
    assert root.attrib["viewBox"] == f"0 0 {size['width']} {size['height']}"
    # Nothing external: no script, no font file, no link, no image.
    assert not re.search(r"<script|@import|@font-face|<image|<a |href=|url\(http", text)
    assert "http" not in text.replace("http://www.w3.org/2000/svg", "")


@pytest.mark.parametrize("sketch", SKETCHES)
def test_every_zone_is_drawn_once_inside_its_box_and_labelled(sketch):
    root = ET.fromstring(preview.render(sketch))
    drawn = zone_elements(root)
    zones = LAYOUT["dashboards"][sketch]["zones"]
    assert sorted(drawn) == sorted(z["item"] for z in zones)
    for zone in zones:
        group = drawn[zone["item"]]
        assert group.attrib["transform"] == f"translate({zone['x']} {zone['y']})"
        assert (group.find(f"{SVG}title").text or "").strip() == zone["item"]
        words = "".join(t.text or "" for t in group.iter(f"{SVG}text")).strip()
        assert words, f"{zone['item']} has no visible label"


@pytest.mark.parametrize("sketch", SKETCHES)
def test_title_headline_and_controls_read_from_the_spec(sketch):
    board = next(d for d in SPEC["workbook"]["dashboards"] if d["sketch"] == sketch)
    text = " ".join(t.text or "" for t in ET.fromstring(preview.render(sketch)).iter(f"{SVG}text"))
    assert board["title"] in text and board["headline"] in text
    for words in ("From month", "To month", "Site", "Department"):
        assert words in text


def test_tiles_show_their_title_and_the_guides_value_for_state_all():
    values = preview.guide_values()
    assert values["overtime_tile"] == "4.05" and values["headcount_tile"] == "899"
    assert values["exits_tile"] == "1,624"
    for sketch in SKETCHES:
        root = ET.fromstring(preview.render(sketch))
        drawn = zone_elements(root)
        for sheet in SPEC["workbook"]["worksheets"]:
            if sheet["name"] in values and sheet["name"] in drawn:
                words = [t.text for t in drawn[sheet["name"]].iter(f"{SVG}text")]
                assert sheet["title"] in " ".join(words), sheet["name"]  # long titles wrap
                assert values[sheet["name"]] in words, sheet["name"]


def test_site_coloured_charts_use_the_palette():
    palette = yaml.safe_load((ROOT / "tableau" / "sketches" / "palette.yml").read_text())["sites"]
    for sketch, sheet, sites in [
        ("attendance_anomalies", "overtime_by_month_site", ["north", "south"]),
        ("attendance_anomalies", "missing_clock_outs_by_week_site", ["north", "south", "support"]),
        ("retention_risk", "turnover_by_month_site", list(palette)),
    ]:
        group = zone_elements(ET.fromstring(preview.render(sketch)))[sheet]
        strokes = {e.attrib.get("stroke") for e in group.iter() if e.tag == f"{SVG}polyline"}
        assert {palette[s] for s in sites} <= strokes, (sheet, strokes)
        others = {palette[s] for s in palette if s not in sites}
        assert not (others & strokes), (sheet, "a site outside the chart's filter is drawn")


def test_committed_previews_are_current():
    for sketch in SKETCHES:
        path = ROOT / "tableau" / "layout" / f"{sketch}.svg"
        assert path.exists(), "run `make tableau-preview`"
        assert path.read_text() == preview.render(sketch), (
            f"{path.name} is stale: run `make tableau-preview`"
        )


def test_text_that_cannot_fit_is_an_error():
    with pytest.raises(ValueError):
        preview.fit_lines("a very long label that cannot fit", 30, 12, False, 1)


# ------------------------------------------------------------------- the generator (step 2)

PROJECT = SPEC["project"]
SOURCE = SPEC["data_source"]["name"]
BOOK = SPEC["workbook"]["name"]
# Fake values only: each must vanish from everything the build prints.
SENTINELS = {
    "server_url": "https://xxtableauhostxx.example",
    "site": "xxsitecontentxx",
    "token_name": "xxtokennamexx",
    "token_secret": "xxtokensecretxx",
}
CONNECTION = {
    "server": "xxsfaccountxx.snowflakecomputing.example",
    "warehouse": "XXWAREHOUSEXX",
    "role": "XXROLEXX",
    "user": "XXUSERXX",
}
HIDDEN = [*SENTINELS.values(), *CONNECTION.values(), "xxtableauhostxx"]
SITE_KEY = "mart_dim_department.site_id"


class FakeEndpoint:
    """A REST endpoint of the fake server: lists its items, records every change."""

    def __init__(self, server: FakeServer, kind: str, items: list):
        self.server, self.kind, self.items = server, kind, items
        self.baseurl = f"https://fake.example/api/3.30/sites/s/{kind}"

    def get(self, req_options=None):
        page = SimpleNamespace(page_number=1, page_size=1000, total_available=len(self.items))
        return list(self.items), page

    def _record(self, operation, *args):
        self.server.calls.append((self.kind, operation, *args))

    def create(self, item, samples=False):
        self._record("create", item.name)
        made = SimpleNamespace(id=f"id-{item.name}", name=item.name, parent_id=item.parent_id)
        self.items.append(made)
        return made

    def publish(self, item, file, mode, **kwargs):
        self._record("publish", item.name, item.project_id, mode, Path(file).suffix)
        if self.server.fail:
            raise RuntimeError(" ".join(HIDDEN))  # a server error naming everything
        return SimpleNamespace(name=item.name, content_url=item.name.replace(" ", ""))

    def create_extract(self, item, encrypt=False):
        self._record("create_extract", item.name, item.project_id)
        return SimpleNamespace(id="job-1")

    def refresh(self, item, incremental=False):
        self._record("refresh", item.name, item.project_id)
        return SimpleNamespace(id="job-1")

    def delete(self, item_id):  # exists on the real server; the build must never reach it
        self._record("delete", item_id)


class FakeServer:
    def __init__(self, projects=(), sources=(), fail=False):
        self.calls: list[tuple] = []
        self.fail = fail
        self.auth_token = "xxsessiontokenxx"
        self.projects = FakeEndpoint(self, "projects", list(projects))
        self.datasources = FakeEndpoint(self, "datasources", list(sources))
        self.workbooks = FakeEndpoint(self, "workbooks", [])
        self.jobs = FakeEndpoint(self, "jobs", [SimpleNamespace(id="job-1", status="Success")])


def _project(name=PROJECT):
    return SimpleNamespace(id=f"id-{name}", name=name, parent_id=None)


def _source(project_id=f"id-{PROJECT}", name=SOURCE, extract=False):
    return SimpleNamespace(
        name=name, project_id=project_id, has_extracts=extract, content_url="ParceloHRmarts"
    )


def _post(url, **kwargs):
    assert url.endswith("/workbooks/validateWorkbook"), url  # validate-only, never "and upload"
    body = {"warnings": [{"severity": "WARNING", "message": " ".join(HIDDEN), "elementName": "x"}]}
    return SimpleNamespace(status_code=200, content=b"{}", json=lambda: body)


@pytest.fixture
def pager(monkeypatch):
    """tableauserverclient's Pager over the fake endpoints."""
    import tableauserverclient as tsc

    monkeypatch.setattr(tsc, "Pager", lambda endpoint: iter(endpoint.get()[0]))


def test_guard_allows_exactly_the_adr_operations(pager, tmp_path):
    server = FakeServer()
    guard = build.Guard(server, SPEC, post=_post)
    file = tmp_path / "source.tds"
    file.write_text("<datasource />")
    assert guard.publish_source(file).name == SOURCE
    server.datasources.items.append(_source())
    guard.publish_workbook(tmp_path / "workbook.twb")
    assert guard.extract() == "Success"
    server.datasources.items[:] = [_source(extract=True)]
    guard.extract()
    assert guard.validate_workbook("<workbook />")["status"] == 200
    overwrite = "Overwrite"
    assert server.calls == [
        ("projects", "create", PROJECT),  # the project was missing: created once
        ("datasources", "publish", SOURCE, f"id-{PROJECT}", overwrite, ".tds"),
        ("workbooks", "publish", BOOK, f"id-{PROJECT}", overwrite, ".twb"),
        ("datasources", "create_extract", SOURCE, f"id-{PROJECT}"),
        ("datasources", "refresh", SOURCE, f"id-{PROJECT}"),
    ]


def _item(name, project_id=f"id-{PROJECT}", parent_id=None):
    return SimpleNamespace(name=name, project_id=project_id, parent_id=parent_id)


@pytest.mark.parametrize(
    "operation, item",
    [
        ("delete_datasource", _item(SOURCE)),
        ("delete_workbook", _item(BOOK)),
        ("update_permissions", _item(BOOK)),
        ("validate_workbook_and_upload", _item(BOOK)),
        ("publish_datasource", _item("Another source")),
        ("publish_datasource", _item(SOURCE, project_id="id-default")),
        ("publish_datasource", _item(SOURCE, project_id="id-nested")),
        ("publish_workbook", _item("Another workbook")),
        ("publish_workbook", _item(BOOK, project_id="id-Samples")),
        ("publish_workbook", _item(SOURCE)),
        ("create_project", _item("Samples")),
        ("create_project", _item(PROJECT)),  # the top-level project exists already
        ("create_project", _item(PROJECT, parent_id="id-default")),  # never a nested one
        ("create_extract", _item("Superstore Datasource", project_id="id-Samples")),
        ("refresh_extract", _item(SOURCE, project_id="id-Samples")),
        ("refresh_extract", _item(BOOK)),
    ],
)
def test_guard_refuses_anything_else(pager, operation, item):
    """Name and project are the item's own, checked against the top-level project's id."""
    server = FakeServer(projects=[_project(), _project("default"), _nested()])
    with pytest.raises(build.Refused) as caught:
        build.Guard(server, SPEC, post=_post).change(operation, item, path=Path("x"))
    assert not server.calls
    assert str(caught.value) == operation


def _nested():
    """A project named like ours, but inside another project: it never counts."""
    return SimpleNamespace(id="id-nested", name=PROJECT, parent_id="id-default")


def test_a_nested_project_of_that_name_is_ignored(pager, tmp_path):
    server = FakeServer(projects=[_project("default"), _nested()], sources=[_source("id-nested")])
    guard = build.Guard(server, SPEC)
    assert guard.find_project() is None and guard.find_source() is None
    guard.publish_source(tmp_path / "source.tds")
    assert server.calls == [  # a new top-level project, and the data source in it
        ("projects", "create", PROJECT),
        ("datasources", "publish", SOURCE, f"id-{PROJECT}", "Overwrite", ".tds"),
    ]


def test_extract_only_on_the_projects_own_data_source(pager):
    sources = [_source(project_id="id-Samples"), _source(name="Other"), _source("id-nested")]
    server = FakeServer(projects=[_project(), _nested()], sources=sources)
    with pytest.raises(LookupError):
        build.Guard(server, SPEC).extract()
    assert not server.calls


def test_an_existing_project_is_used_not_created(pager, tmp_path):
    server = FakeServer(projects=[_project("default"), _project()])
    build.Guard(server, SPEC).publish_source(tmp_path / "source.tds")
    assert server.calls == [
        ("datasources", "publish", SOURCE, f"id-{PROJECT}", "Overwrite", ".tds")
    ]


# Calls on the server that only read. Any other call on it changes the site, and must sit inside
# `Guard.change`, after its checks.
READS = {"get", "get_by_id", "populate_views", "populate_connections", "download"}
READS |= {"populate_csv", "populate_image", "sign_in", "sign_out", "wait"}


def _rooted_at_server(node: ast.AST) -> bool:
    """Whether an expression is `server.x...` or `self.server.x...`."""
    while isinstance(node, ast.Attribute):
        if node.attr == "server":
            return True
        node = node.value
    return isinstance(node, ast.Name) and node.id == "server"


def test_only_the_guard_changes_the_site():
    """Read as code: every call on the server that isn't a read, and the validate request, sits
    inside `Guard.change`."""
    tree = ast.parse((ROOT / "scripts" / "tab" / "build.py").read_text())
    guard = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Guard")
    change = next(n for n in guard.body if isinstance(n, ast.FunctionDef) and n.name == "change")
    inside = {id(n) for n in ast.walk(change)}
    changing, outside = [], []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        on_server = isinstance(func, ast.Attribute) and _rooted_at_server(func.value)
        is_post = isinstance(func, ast.Name) and func.id == "post"
        # a direct HTTP call (requests.post, .put, .delete…) changes the site as surely as TSC does
        is_http = (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id == "requests"
            and func.attr not in {"get", "head", "Session"}
        )
        if (on_server and func.attr not in READS) or is_post or is_http:
            changing.append(node.lineno)
            if id(node) not in inside:
                outside.append((ast.unparse(func), node.lineno))
    assert not outside, outside
    assert len(changing) >= 6, "the guard's calls (create, publish x2, extract x2, validate)"


@contextmanager
def _fake_tableau(server):
    yield server, SimpleNamespace(**SENTINELS)


@pytest.mark.parametrize("action", ["dry-run", "publish-source", "extract", "publish-workbook"])
def test_build_never_shows_values(pager, tmp_path, action):
    server = FakeServer(projects=[_project()], sources=[_source()])
    lines: list[str] = []
    connection = {**CONNECTION, "token": "xxsftokenxx", "password": "xxsftokenxx"}
    code = build.run(
        action,
        tableau=lambda: _fake_tableau(server),
        snowflake=lambda: dict(connection),
        out=lines.append,
        folder=tmp_path,
        post=_post,
        replace=action == "publish-source",  # the fake site already holds the data source
    )
    printed = "\n".join(lines)
    assert code == 0, printed
    assert not any(value in printed for value in [*HIDDEN, "xxsftokenxx", "xxsessiontokenxx"])
    assert not list(tmp_path.iterdir()), "the generated files must be deleted after the run"
    if action == "publish-source":
        assert "Edit Connection" in printed and "ParceloHRmarts" in printed


@pytest.mark.parametrize("where", ["snowflake", "server"])
def test_errors_print_their_type_only(pager, tmp_path, where):
    server = FakeServer(projects=[_project()], sources=[_source()], fail=where == "server")

    def snowflake():
        if where == "snowflake":
            raise RuntimeError(" ".join(HIDDEN))
        return dict(CONNECTION)

    lines: list[str] = []
    code = build.run(
        "publish-source",
        tableau=lambda: _fake_tableau(server),
        snowflake=snowflake,
        out=lines.append,
        folder=tmp_path,
        post=_post,
        replace=True,
    )
    assert code == 1
    assert lines[-1] == "cannot run: RuntimeError", lines
    assert not any(value in "\n".join(lines) for value in HIDDEN)
    assert not list(tmp_path.iterdir())


def test_data_source_takes_only_four_connection_fields():
    extra = {
        **CONNECTION,
        "token": "xxsftokenxx",
        "password": "xxsftokenxx",
        "account": "xxaccountidxx",
        "authenticator": "xxauthxx",
        "private_key_file": "xxkeyfilexx",
    }
    text = build.datasource_xml(SPEC, extra)
    assert all(value in text for value in CONNECTION.values())
    assert not any(v in text for v in ("xxsftokenxx", "xxaccountidxx", "xxauthxx", "xxkeyfilexx"))
    assert text == build.datasource_xml(SPEC, CONNECTION)


def test_only_numbers_are_measures():
    """Tableau refuses to load a data source with a time column as a measure (5 December 2026)."""
    root = ET.fromstring(build.datasource_xml(SPEC, CONNECTION))
    columns = root.findall("column")
    assert len(columns) == 79
    for column in columns:
        if column.get("role") == "measure":
            assert column.get("datatype") in {"integer", "real"}, column.attrib
            assert column.get("type") == "quantitative", column.attrib
        else:
            assert column.get("type") in {"nominal", "ordinal"}, column.attrib
    times = [c for c in columns if c.get("datatype") == "datetime"]
    assert len(times) == 4 and all(c.get("hidden") == "true" for c in times)


def test_metadata_records_are_numbered_across_tables():
    """Tableau pairs tables and logical tables through these records: ordinals must not repeat,
    and each record names its own table and logical table (5 December 2026)."""
    root = ET.fromstring(build.datasource_xml(SPEC, CONNECTION))
    records = root.findall("connection/metadata-records/metadata-record")
    ordinals = [int(r.findtext("ordinal")) for r in records]
    assert ordinals == list(range(1, 80))
    for record in records:
        table = record.findtext("parent-name").strip("[]")
        assert record.findtext("object-id").startswith(f"[{table}_"), record.findtext("local-name")
    maps = {m.get("key"): m.get("value") for m in root.iter("map")}
    for record in records:
        parent, remote = record.findtext("parent-name"), record.findtext("remote-name")
        assert maps[record.findtext("local-name")] == f"{parent}.[{remote}]"


def test_the_connection_lists_tables_in_tableaus_tree_order():
    """Tableau pairs the connection's tables with the logical tables by position, walking the
    tree from the root, depth first, children alphabetically (5 December 2026: in the spec's
    order, three facts' columns landed in the wrong extract tables)."""
    walk = [
        "MART_DIM_DEPARTMENT",
        "MART_FCT_DEPARTMENT_MONTH",
        "MART_FCT_EMPLOYEE_DAY",
        "MART_DIM_DATE",
        "MART_FCT_EMPLOYEE_MONTH",
    ]
    assert [t.upper() for t in build.tree_order(SPEC)] == walk
    root = ET.fromstring(build.datasource_xml(SPEC, CONNECTION))
    collection = root.find("connection/relation")
    assert collection.get("type") == "collection"
    assert [r.get("name") for r in collection.findall("relation")] == walk
    parents = []
    for record in root.findall("connection/metadata-records/metadata-record"):
        parent = record.findtext("parent-name").strip("[]")
        if parent not in parents:
            parents.append(parent)
    assert parents == walk
    ids = {o.get("id"): o.get("caption") for o in root.iter("object")}
    children = [ids[r.find("second-end-point").get("object-id")] for r in root.iter("relationship")]
    assert children == walk[1:]  # listed in the walk's order too
    # the field names still follow the spec's data-source order (decision 2)
    assert build.table_order(SPEC)[1] == "mart_fct_employee_month"


@pytest.mark.parametrize("extract", [False, True])  # without one: after N9, before --extract
@pytest.mark.parametrize("replace", [False, True])
def test_publish_source_keeps_an_existing_source_unless_told(pager, tmp_path, replace, extract):
    server = FakeServer(projects=[_project()], sources=[_source(extract=extract)])
    lines: list[str] = []
    code = build.run(
        "publish-source",
        tableau=lambda: _fake_tableau(server),
        snowflake=lambda: dict(CONNECTION),
        out=lines.append,
        folder=tmp_path,
        post=_post,
        replace=replace,
    )
    published = [c for c in server.calls if c[:2] == ("datasources", "publish")]
    if replace:
        assert code == 0 and len(published) == 1, lines
    else:
        assert code == 1 and not server.calls, lines
        assert len(lines) == 1 and "N9" in lines[0] and "wipes the embedded credential" in lines[0]


def _publish_workbook(server, tmp_path, post=_post):
    lines: list[str] = []
    code = build.run(
        "publish-workbook",
        tableau=lambda: _fake_tableau(server),
        snowflake=lambda: dict(CONNECTION),
        out=lines.append,
        folder=tmp_path,
        post=post,
    )
    return code, lines


def test_publish_workbook_runs_the_offline_checks_first(pager, tmp_path, monkeypatch):
    server = FakeServer(projects=[_project()], sources=[_source()])
    seen = []

    def checks(spec, source, book, datasource_url=None):
        seen.append(datasource_url)
        return [("data-source", False, "the workbook names another data source")]

    monkeypatch.setattr(build, "offline_checks", checks)
    code, lines = _publish_workbook(server, tmp_path)
    assert code == 1 and not server.calls, lines
    assert seen == ["ParceloHRmarts"]  # check 3 gets the site's content URL
    assert lines[-1] == "not published: the generated files fail offline"


def test_offline_check_3_compares_the_content_url():
    site = {"server": "https://t.example", "site": "x", "datasource_url": "ParceloHRmarts"}
    source = build.datasource_xml(SPEC, CONNECTION)
    book = build.workbook_xml(SPEC, LAYOUT, site)
    ok = {n: ok for n, ok, _ in build.offline_checks(SPEC, source, book, "ParceloHRmarts")}
    assert all(ok.values()), ok
    wrong = {n: ok for n, ok, _ in build.offline_checks(SPEC, source, book, "SomethingElse")}
    assert not wrong["data-source"]


@pytest.mark.parametrize("answer", ["raises", "unparseable"])
def test_validate_only_never_stops_a_publish(pager, tmp_path, answer):
    def post(url, **kwargs):
        if answer == "raises":
            raise ConnectionError(" ".join(HIDDEN))
        return SimpleNamespace(status_code=200, content=b"x", json=lambda: ["not", "a", "dict"])

    server = FakeServer(projects=[_project()], sources=[_source()])
    code, lines = _publish_workbook(server, tmp_path, post)
    printed = "\n".join(lines)
    assert code == 0, printed
    assert [c[:2] for c in server.calls] == [("workbooks", "publish")]
    if answer == "raises":
        assert "could not validate (ConnectionError)" in printed
    assert not any(value in printed for value in HIDDEN)


def test_replace_source_goes_with_publish_source_only():
    with pytest.raises(SystemExit):
        build.main(["--extract", "--replace-source"])


def test_field_names_follow_decision_2():
    model = build.model(SPEC)
    names = [c.name for c in model.columns]
    assert len(names) == len(set(names)) == 79 and len(model.visible) == 32
    assert model.tables == [
        "mart_dim_department",
        "mart_fct_employee_month",
        "mart_fct_employee_day",
        "mart_fct_department_month",
        "mart_dim_date",
    ]
    named = {c.qualified: c.name for c in model.columns}
    assert named["mart_dim_department.site_id"] == "site_id"
    assert named["mart_fct_employee_month.site_id"] == "site_id (mart_fct_employee_month)"
    assert named["mart_fct_employee_month.month_start_date"] == "month_start_date"
    assert named["mart_fct_department_month.pay_cost_usd"] == (
        "pay_cost_usd (mart_fct_department_month)"
    )
    assert named["mart_fct_employee_day.employee_id"] == "employee_id (mart_fct_employee_day)"
    assert not any(c.visible for c in model.columns if c.column.endswith("pay_usd"))


def _site():
    return {"server": SENTINELS["server_url"], "site": SENTINELS["site"], "datasource_url": "d"}


def test_dashboard_zones_are_the_layouts():
    root = ET.fromstring(build.workbook_xml(SPEC, LAYOUT, _site()))
    for board in SPEC["workbook"]["dashboards"]:
        layout = LAYOUT["dashboards"][board["sketch"]]
        width, height = layout["size"]["width"], layout["size"]["height"]
        element = next(d for d in root.iter("dashboard") if d.get("name") == board["name"])
        size = element.find("size")
        assert (size.get("minwidth"), size.get("minheight")) == (str(width), str(height))
        assert size.get("maxwidth") == size.get("minwidth")
        zones = element.find("zones/zone").findall("zone")  # every zone, floating at its place
        assert len(zones) == len(layout["zones"])
        for zone, want in zip(zones, layout["zones"], strict=True):
            for attr, total in (("x", width), ("w", width), ("y", height), ("h", height)):
                assert abs(int(zone.get(attr)) * total / 100000 - want[attr]) < 1, (zone, want)
        # the root zone's padding is the layout's margin, so Tableau keeps it (see build._margins)
        padding = {
            f.get("attr"): int(f.get("value"))
            for f in element.iter("format")
            if f.get("attr", "").startswith("padding-")
        }
        assert padding == {
            "padding-left": min(z["x"] for z in layout["zones"]),
            "padding-top": min(z["y"] for z in layout["zones"]),
            "padding-right": width - max(z["x"] + z["w"] for z in layout["zones"]),
            "padding-bottom": height - max(z["y"] + z["h"] for z in layout["zones"]),
        }


def test_validate_names_paths_never_values():
    root = ET.fromstring(build.workbook_xml(SPEC, LAYOUT, _site()))
    next(root.iter("zone")).set("x", "xxnotanumberxx")
    problems = build.validate(ET.tostring(root, encoding="unicode"))
    assert problems and all("/workbook" in p for p in problems), problems
    assert not any("xxnotanumberxx" in p for p in problems)


def test_the_data_source_is_valid_as_a_workbooks_data_source():
    assert build.validate_source(build.datasource_xml(SPEC, CONNECTION)) == []


def test_formulas_use_the_parameters_and_the_names_of_decision_2():
    root = ET.fromstring(build.workbook_xml(SPEC, LAYOUT, _site()))
    proxy = next(d for d in root.iter("datasource") if d.get("caption") == SOURCE)
    formulas = {
        c.get("caption"): c.find("calculation").get("formula")
        for c in proxy.iter("column")
        if c.find("calculation") is not None
    }
    assert len(formulas) == len(SPEC["workbook"]["calculated_fields"])
    assert "[Parameters].[date_from]" in formulas["date range (month)"]
    assert "[site_id (mart_fct_employee_day)]" in formulas["Absence rate (weekly)"]
    assert re.search(r"(?<!\]\.)\[date_from\]", "".join(formulas.values())) is None


# ------------------------------------------------------------ the look reaches the workbook


def _book() -> ET.Element:
    return ET.fromstring(build.workbook_xml(SPEC, LAYOUT, _site()))


def _sheet(root: ET.Element, name: str) -> ET.Element:
    return next(w for w in root.iter("worksheet") if w.get("name") == name)


def _formats(element: ET.Element, attr: str) -> list[ET.Element]:
    return [f for f in element.iter("format") if f.get("attr") == attr]


def test_single_series_marks_take_the_neutral_colour():
    look, root = LAYOUT["look"], _book()
    neutral = look["neutral_colour"]
    assert neutral.upper() not in {c.upper() for c in SPEC["colours"][SITE_KEY].values()}
    for name in ("absence_sparkline", "turnover_by_manager"):
        colours = [f.get("value") for f in _formats(_sheet(root, name), "mark-color")]
        assert colours == [neutral], name
    for name in ("overtime_by_month_site", "turnover_by_month_site"):  # site-coloured: no grey
        assert not _formats(_sheet(root, name), "mark-color"), name


def test_axis_ticks_take_the_tick_formats():
    ticks, root = LAYOUT["look"]["tick_formats"], _book()
    formats = {f["caption"]: f["format"] for f in SPEC["workbook"]["calculated_fields"]}
    for sheet in SPEC["workbook"]["worksheets"]:
        element = _sheet(root, sheet["name"])
        labels = [f for f in _formats(element, "text-format") if f.get("field", "").count("usr:")]
        if sheet["name"] in {"overtime_by_month_site", "absence_sparkline", "turnover_by_manager"}:
            assert [f.get("value") for f in labels] == [ticks[formats[sheet["field"]]]], sheet
    # the tiles keep their two decimals: no tick format on them
    assert not _formats(_sheet(root, "late_tile"), "text-format")


def test_the_department_list_follows_the_site():
    """The department cards offer only what the other filters leave, and so do both cards on
    attendance, read from the clock-out chart so that head office is not offered (#161)."""
    boards = list(_book().iter("dashboard"))
    seen = 0
    for board in boards:
        attendance = board.get("name") == "Attendance and overtime anomalies"
        for card in (z for z in board.iter("zone") if z.get("type-v2") == "filter"):
            seen += 1
            relevant = attendance or "department_id" in card.get("param")
            assert card.get("values") == ("relevant" if relevant else None), card.get("param")
            if attendance:
                assert card.get("name") == "missing_clock_outs_by_week_site"
    assert seen == 4  # site and department on each of the two dashboards


def test_controls_take_their_titles():
    controls, root = LAYOUT["look"]["controls"], _book()
    for dashboard in root.iter("dashboard"):
        shown = {
            z.get("param"): "".join(r.text or "" for r in z.iter("run"))
            for z in dashboard.iter("zone")
            if z.get("type-v2") in {"filter", "paramctrl"}
        }
        assert sorted(shown.values()) == sorted(
            [controls[k] for k in build.GLOBAL_FIELDS]
            + [p["title"] for p in SPEC["workbook"]["parameters"]]
        )
    titles = {f.get("value") for f in _formats(_sheet(root, "late_tile"), "title")}
    assert {controls[k] for k in build.GLOBAL_FIELDS} <= titles  # the filter cards' titles


def test_months_take_the_month_format():
    month, root = LAYOUT["look"]["month_format"], _book()
    proxy = next(d for d in root.iter("datasource") if d.get("caption") == SOURCE)
    column = next(c for c in proxy.iter("column") if c.get("name") == "[month_start_date]")
    assert column.get("default-format") == month
    params = next(d for d in root.iter("datasource") if d.get("name") == "Parameters")
    assert {c.get("default-format") for c in params.iter("column")} == {month}
    day = LAYOUT["look"]["day_format"]
    assert [f.get("value") for f in _formats(_sheet(root, "data_as_of"), "text-format")] == [day]


def test_event_markers_carry_the_scenario_titles():
    scenario = yaml.safe_load((ROOT / "spec" / "scenario.yml").read_text())
    titles = {e["id"]: e["title"] for e in scenario["events"]}
    root = _book()
    for sheet in SPEC["workbook"]["worksheets"]:
        lines = list(_sheet(root, sheet["name"]).iter("reference-line"))
        assert len(lines) == len(sheet["event_markers"]), sheet["name"]
        for line, marker in zip(lines, sheet["event_markers"], strict=True):
            assert line.get("label") == marker["label"]
            assert line.get("tooltip") == titles[marker["event"]]
            assert line.get("tooltip-type") == "custom"
