"""Gate G4, dashboard sketches (P1-T5): exactly two dashboards in tableau/sketches/, laid out per
the dashboard checklist in docs/gates.md, every tile and chart on a glossary metric, one colour per
site, and a wireframe each. Format: spec/README.md."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any

import pytest
from spec_files import GLOSSARY, SCENARIO, SKETCHES, load, report, text

pytestmark = pytest.mark.xfail(strict=True, reason="P1-T5 writes tableau/sketches/")

PALETTE = "palette.yml"
COLOUR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def sketches() -> dict[str, dict[str, Any]]:
    """Every sketch by file stem. Requires exactly two, so no test passes on an empty folder."""
    files = sorted(p for p in SKETCHES.glob("*.yml") if p.name != PALETTE)
    assert len(files) == 2, f"expected exactly two sketches in tableau/sketches/: {len(files)}"
    result = {p.stem: load(p) for p in files}
    for stem, sketch in result.items():
        assert isinstance(sketch, dict), f"{stem}.yml must be a mapping"
    return result


def charts(sketch: dict[str, Any]) -> list[dict[str, Any]]:
    main = sketch.get("main_chart")
    rest = sketch.get("supporting_charts") or []
    return ([main] if isinstance(main, dict) else []) + [c for c in rest if isinstance(c, dict)]


def tiles(sketch: dict[str, Any]) -> list[dict[str, Any]]:
    return [t for t in sketch.get("kpi_tiles") or [] if isinstance(t, dict)]


def malformed(stem: str, sketch: dict[str, Any]) -> list[str]:
    """Tiles and charts written as anything but a mapping (a bare name, say) carry no metric,
    so they are errors, never skipped."""
    errors = []
    for key in ("kpi_tiles", "supporting_charts"):
        entries = sketch.get(key, [])
        if not isinstance(entries, list):
            errors.append(f"{stem}: {key} must be a list")
            continue
        errors += [
            f"{stem}: {key} entry {e!r} is not a mapping"
            for e in entries
            if not isinstance(e, dict)
        ]
    if not isinstance(sketch.get("main_chart"), dict):
        errors.append(f"{stem}: main_chart must be one mapping")
    return errors


def test_exactly_two_dashboards() -> None:
    titles = [s.get("title") for s in sketches().values()]
    assert all(text(t) for t in titles), "each sketch needs a title"
    assert len(set(titles)) == 2, f"the two dashboards need different titles: {titles}"


def test_every_tile_and_chart_maps_to_a_metric() -> None:
    the_sketches = sketches()
    known = {m.get("id") for m in (load(GLOSSARY) or {}).get("metrics") or []}
    errors = []
    for stem, sketch in the_sketches.items():
        errors += malformed(stem, sketch)
        if not tiles(sketch) or not charts(sketch):
            errors.append(f"{stem}: needs KPI tiles and charts to map")
        for tile in tiles(sketch):
            if tile.get("metric") not in known:
                errors.append(f"{stem}: tile {tile.get('id')}: {tile.get('metric')!r} unknown")
        for chart in charts(sketch):
            used = chart.get("metrics")
            if not isinstance(used, list) or not used:
                errors.append(f"{stem}: chart {chart.get('id')} names no metrics")
                continue
            for metric in used:
                if metric not in known:
                    errors.append(f"{stem}: chart {chart.get('id')}: {metric!r} unknown")
    assert not errors, report(errors)


def test_layout_follows_checklist() -> None:
    errors = []
    for stem, sketch in sketches().items():
        errors += malformed(stem, sketch)
        if not text(sketch.get("dashboard")):
            errors.append(f"{stem}: dashboard name is missing")
        title = sketch.get("title")
        if not (text(title) and title.strip().endswith("?")):
            errors.append(f"{stem}: the title states the question, ending with '?'")
        if not 3 <= len(tiles(sketch)) <= 5:
            errors.append(f"{stem}: 3 to 5 KPI tiles, found {len(tiles(sketch))}")
        if not isinstance(sketch.get("main_chart"), dict):
            errors.append(f"{stem}: exactly one main chart (a mapping)")
        supporting = sketch.get("supporting_charts", [])
        if not isinstance(supporting, list) or len(supporting) > 3:
            errors.append(f"{stem}: at most three supporting charts, as a list")
        for chart in charts(sketch):
            for key in ("id", "kind"):
                if not text(chart.get(key)):
                    errors.append(f"{stem}: a chart has no {key}")
            if not isinstance(chart.get("dimensions"), list):
                errors.append(f"{stem}: chart {chart.get('id')}: dimensions must be a list")
        filters = sketch.get("filters")
        if not isinstance(filters, list) or not {"date", "site", "department"} <= set(filters):
            errors.append(f"{stem}: filters must include date, site and department")
        ids = [t.get("id") for t in tiles(sketch)] + [c.get("id") for c in charts(sketch)]
        if len(ids) != len(set(ids)) or not all(text(i) for i in ids):
            errors.append(f"{stem}: every tile and chart needs a unique id")
        actions = sketch.get("click_actions")
        if not isinstance(actions, list) or len(actions) < 2:
            errors.append(f"{stem}: at least two click actions")
            actions = actions if isinstance(actions, list) else []
        for action in actions:
            source = action.get("source") if isinstance(action, dict) else None
            targets = action.get("targets") if isinstance(action, dict) else None
            if source not in ids:
                errors.append(f"{stem}: click action from unknown {source!r}")
            if not (isinstance(targets, list) and targets) or any(
                t not in ids or t == source for t in targets
            ):
                errors.append(f"{stem}: click action from {source!r} needs other tiles or charts")
            if not isinstance(action, dict) or action.get("kind") not in ("filter", "highlight"):
                errors.append(f"{stem}: click action from {source!r}: kind filter or highlight")
        if not any(c.get("event_markers") is True for c in charts(sketch)):
            errors.append(f"{stem}: at least one chart marks the company events")
        if sketch.get("data_as_of") is not True:
            errors.append(f"{stem}: data_as_of must be true")
        if sketch.get("metric_tooltips") != "glossary":
            errors.append(f"{stem}: metric_tooltips must be glossary")
    assert not errors, report(errors)


def test_sites_keep_one_colour() -> None:
    the_sketches = sketches()
    palette = load(SKETCHES / PALETTE)
    sites = palette.get("sites") if isinstance(palette, dict) else None
    assert isinstance(sites, dict), f"{PALETTE} needs a sites mapping"
    site_ids = [s.get("id") for s in (load(SCENARIO) or {}).get("sites") or []]
    errors = []
    for site in site_ids:
        if not (isinstance(sites.get(site), str) and COLOUR.match(sites[site])):
            errors.append(f"site {site}: needs a #RRGGBB colour")
    colours = [str(c).lower() for c in sites.values()]
    if len(colours) != len(set(colours)):
        errors.append("two sites share a colour")
    for stem, sketch in the_sketches.items():
        if sketch.get("palette") != PALETTE:
            errors.append(f"{stem}: palette must be {PALETTE}")
    assert not errors, report(errors)


def test_wireframes_exist() -> None:
    errors = []
    for stem in sketches():
        path = SKETCHES / f"{stem}.svg"
        if not path.exists():
            errors.append(f"{stem}: no wireframe {path.name}")
            continue
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            errors.append(f"{stem}: {path.name} is not valid XML: {exc}")
            continue
        if root.tag.rsplit("}", 1)[-1] != "svg":
            errors.append(f"{stem}: {path.name} has no svg root")
    assert not errors, report(errors)
