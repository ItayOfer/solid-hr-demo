"""P4-T3 acceptance, the build by script (ADR-015; docs/phases/P4.md, "P4-T3" and
"`tableau/layout.yml`").

Offline: the real `tableau/workbook.yml` and `tableau/layout.yml`, a fake Snowflake connection
(with a sentinel secret the generator must drop) and a fake Tableau site. The workbook is validated
against Tableau's XSD here, independently of the generator's own `validate`. The generated files are
read by T4's `tab.check.parse`, the same parser that reads the published ones, and must pass all 14
checks before anything is published. Check 5 reads the refresh time from the extract's own record,
which the site adds to the data source, so the test adds one to the generated file first."""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / "tableau" / "workbook.yml"
LAYOUT = ROOT / "tableau" / "layout.yml"
XSD = ROOT / "tableau" / "xsd" / "2026_3" / "twb_2026.3.0.xsd"  # vendored by the lead
XSD_SHA256 = "0379da3a9c6e2d035be5112aad0d08b0c9d0476ef36917189a31ae4f7e76eac1"
USER_STUB = ROOT / "tableau" / "xsd" / "user_stub.xsd"
USER_NS = "http://www.tableausoftware.com/xml/user"
GLOSSARY = ROOT / "spec" / "glossary.yml"
PALETTE = ROOT / "tableau" / "sketches" / "palette.yml"
CONTROLS = {
    "date_from",
    "date_to",
    "mart_dim_department.site_id",
    "mart_dim_department.department_id",
}
SECRET = "xxsecretxx"  # in the fake connection, as the real one holds the token; it must vanish
CONNECTION = {  # a fake Snowflake connection: never a real one in a test
    "server": "xxaccountxx.snowflakecomputing.example",
    "warehouse": "XXWAREHOUSEXX",
    "role": "XXROLEXX",
    "user": "XXUSERXX",
    "password": SECRET,
    "token": SECRET,
}
SITE = {  # a fake Tableau site, and the content URL Tableau gave the published data source
    "server": "https://xxtableauxx.example",
    "site": "xxsitexx",
    "datasource_url": "ParceloHRmarts",
}
SECRET_NAME = re.compile(r"password|token|secret", re.IGNORECASE)
GENERATE = """
import sys, yaml
from tab import build
spec = yaml.safe_load(open(sys.argv[1]))
layout = yaml.safe_load(open(sys.argv[2]))
connection = {"server": "s", "warehouse": "w", "role": "r", "user": "u"}
site = {"server": "https://t.example", "site": "x", "datasource_url": "d"}
sys.stdout.write(build.datasource_xml(spec, connection))
sys.stdout.write("\\n===\\n")
sys.stdout.write(build.workbook_xml(spec, layout, site))
"""


def load(path: Path) -> Any:
    assert path.exists(), f"{path.relative_to(ROOT)} does not exist yet"
    return yaml.safe_load(path.read_text())


def generated() -> tuple[str, str]:
    from tab import build

    spec, layout = load(WORKBOOK), load(LAYOUT)
    return build.datasource_xml(spec, CONNECTION), build.workbook_xml(spec, layout, SITE)


def overlap(a: dict[str, int], b: dict[str, int]) -> bool:
    return (
        a["x"] < b["x"] + b["w"]
        and b["x"] < a["x"] + a["w"]
        and a["y"] < b["y"] + b["h"]
        and b["y"] < a["y"] + a["h"]
    )


def test_layout_places_everything():
    spec, layout = load(WORKBOOK), load(LAYOUT)
    assert layout.get("version") == 1
    boards = {d["sketch"]: d for d in spec["workbook"]["dashboards"]}
    assert set(layout["dashboards"]) == set(boards)
    for stem, board in layout["dashboards"].items():
        width, height = board["size"]["width"], board["size"]["height"]
        assert isinstance(width, int) and isinstance(height, int) and width > 0 and height > 0
        zones = board["zones"]
        items = [z["item"] for z in zones]
        sheets = set(boards[stem]["worksheets"])
        legends = [i for i in items if i.startswith("legend:")]
        assert all(i[len("legend:") :] in sheets for i in legends), (stem, legends)
        want = sheets | CONTROLS | {"title", "headline"} | set(legends)
        assert sorted(items) == sorted(want), (stem, sorted(set(items) ^ want))
        for zone in zones:
            box = {k: zone[k] for k in ("x", "y", "w", "h")}
            assert all(isinstance(v, int) for v in box.values()), zone
            assert box["x"] >= 0 and box["y"] >= 0 and box["w"] > 0 and box["h"] > 0, zone
            assert box["x"] + box["w"] <= width and box["y"] + box["h"] <= height, zone
        for i, a in enumerate(zones):
            for b in zones[i + 1 :]:
                assert not overlap(a, b), (stem, a["item"], b["item"])


def test_workbook_validates_against_tableau_schema():
    import xmlschema
    from tab import build

    assert XSD.exists() and USER_STUB.exists(), "the vendored Tableau XSD or its stub is missing"
    assert hashlib.sha256(XSD.read_bytes()).hexdigest() == XSD_SHA256, "the XSD is not upstream's"
    schema = xmlschema.XMLSchema(str(XSD), locations=[(USER_NS, str(USER_STUB))], allow="local")
    _, book = generated()
    errors = [str(e.reason) for e in schema.iter_errors(book)]
    assert not errors, errors[:5]
    assert build.validate(book) == []
    root = ET.fromstring(book)
    ET.SubElement(root, "zz-not-tableau")
    bad = ET.tostring(root, encoding="unicode")
    assert list(schema.iter_errors(bad)), "the XSD itself accepts the bad workbook: pick another"
    assert build.validate(bad), "validate passes a bad workbook"


def test_generated_workbook_hides_every_worksheet_window():
    """P6-T4 (#113): each `published: false` worksheet's window is hidden, no dashboard's is."""
    spec = load(WORKBOOK)
    _, book = generated()
    windows = {w.get("name"): w for w in ET.fromstring(book).iter("window")}
    for sheet in spec["workbook"]["worksheets"]:
        assert windows[sheet["name"]].get("class") == "worksheet"
        assert windows[sheet["name"]].get("hidden") == "true", sheet["name"]
    for board in spec["workbook"]["dashboards"]:
        assert windows[board["name"]].get("hidden") is None, board["name"]


def refreshed(source: str) -> ET.Element:
    """The generated data source as the site's copy reads after a refresh. The generated file has
    no extract; Tableau adds it, with the refresh record that check 5 reads (the form of the real
    download in tests/fixtures/tab/parcelo_hr_marts.tds)."""
    root = ET.fromstring(source)
    assert root.find("extract") is None, "the generated data source already holds an extract"
    extract = ET.SubElement(root, "extract", {"count": "-1", "enabled": "true", "units": "records"})
    event = {"refresh-type": "create", "timestamp-start": "2026-12-05 09:00:00.000"}
    ET.SubElement(ET.SubElement(extract, "refresh"), "refresh-event", event)
    return root


def test_generated_files_pass_the_checks():
    from tab import check, xmlmodel

    spec = load(WORKBOOK)
    source, book = generated()
    parsed = xmlmodel.parse_source(ET.fromstring(source))
    assert parsed.get("kind") == "snowflake", parsed.get("kind")
    values = {v for e in ET.fromstring(source).iter() for v in e.attrib.values()}
    assert {"TEST_SANDBOX", "ASSIGNMENT_ITAY"} <= values
    names = [d["name"] for d in spec["workbook"]["dashboards"]]  # the worksheets are hidden (P6-T4)
    records = {  # the REST facts of a published extract; its refresh time is in the XML
        "workbooks": [spec["workbook"]["name"]],
        "data_sources": [spec["data_source"]["name"]],
        "source": {
            "name": spec["data_source"]["name"],
            "kind": "snowflake",
            "has_extract": True,
            "content_url": SITE["datasource_url"],
        },
        "book": {"name": spec["workbook"]["name"]},
        "views": names,
        "built_at": "2026-12-04T10:00:00+00:00",
    }
    model = check.parse(records, refreshed(source), ET.fromstring(book))
    results = check.check(model, spec, load(GLOSSARY), load(PALETTE))
    assert len(results) == 14
    failed = [(name, detail) for name, ok, detail in results if not ok]
    assert not failed, failed
    # as generated, before the site refreshes it, only the refresh check fails
    model = check.parse(records, ET.fromstring(source), ET.fromstring(book))
    results = check.check(model, spec, load(GLOSSARY), load(PALETTE))
    assert [name for name, ok, _ in results if not ok] == ["refreshed"]


def test_generated_files_hold_no_secret():
    source, book = generated()
    assert CONNECTION["server"] in source, "the data source must use the given connection"
    for text in (source, book):
        assert SECRET not in text
        for element in ET.fromstring(text).iter():
            for key, value in element.attrib.items():
                if SECRET_NAME.search(key):
                    assert not value.strip(), (element.tag, key)
    for key in ("server", "warehouse", "role", "user"):
        assert CONNECTION[key] not in book, f"the workbook names the Snowflake {key}"
    classes = [e.get("class") for e in ET.fromstring(book).iter("connection")]
    assert classes and set(classes) == {"sqlproxy"}, classes  # only the published data source
    assert SITE["datasource_url"] in book


def test_build_is_deterministic():
    from tab import build  # noqa: F401 (the module must exist before the subprocesses run)

    outputs = []
    for seed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": str(ROOT / "scripts")}
        done = subprocess.run(
            [sys.executable, "-c", GENERATE, str(WORKBOOK), str(LAYOUT)],
            capture_output=True,
            text=True,
            env=env,
            cwd=ROOT,
            check=False,
        )
        assert done.returncode == 0, done.stderr[-500:]
        outputs.append(done.stdout)
    assert outputs[0] == outputs[1]
    assert "===" in outputs[0] and len(outputs[0]) > 1000
