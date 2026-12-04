"""P4-T3 unit tests (ADR-015). Step 1 so far: the layout preview, `scripts/tab/preview.py`.

The generator's own tests (the guard, never shown, and so on) arrive with step 2.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml
from tab import preview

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
