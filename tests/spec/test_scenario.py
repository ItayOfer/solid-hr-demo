"""Gate G1, the story (P1-T2): spec/scenario.yml validates, its planted facts can be checked
against the marts, and its rates sit inside public benchmark ranges. Format: spec/README.md."""

from __future__ import annotations

import datetime as dt
from typing import Any

from spec_files import AREAS, SCENARIO, SCHEMA, SNAKE, UNITS, as_date, load, number, report, text
from spec_files import marts as mart_tables

START, END = dt.date(2023, 1, 1), dt.date(2026, 11, 30)
SITES = {
    "head_office": "head_office",
    "north": "fulfilment_centre",
    "south": "fulfilment_centre",
    "support": "support_centre",
}
BEATS = ("growth", "rollout", "split", "cost", "fix", "clock_wrinkle")
TOP = ("seed", "company", "sites", "departments", "events", "rates", "planted_facts")

# ADR-002's dated beats, as company events: (kind, site, first day, last day).
STORY_EVENTS = (
    ("ai_shift_planner", "north", dt.date(2024, 5, 1), dt.date(2024, 8, 31)),
    ("support_copilot", "support", dt.date(2024, 5, 1), dt.date(2024, 8, 31)),
    ("team_formed", "head_office", dt.date(2024, 1, 1), dt.date(2024, 12, 31)),
    ("ai_shift_planner", "south", dt.date(2025, 6, 1), dt.date(2025, 6, 30)),
    ("time_clock_replacement", "south", dt.date(2025, 3, 1), dt.date(2025, 3, 31)),
)


def scenario() -> dict[str, Any]:
    data = load(SCENARIO)
    assert isinstance(data, dict), "spec/scenario.yml must be a mapping"
    return data


def check_ids(items: Any, what: str, errors: list[str]) -> list[str]:
    """Every item is a mapping with a unique snake_case id; returns the ids."""
    if not isinstance(items, list) or not items:
        errors.append(f"{what} must be a non-empty list")
        return []
    ids: list[str] = []
    for n, item in enumerate(items):
        ident = item.get("id") if isinstance(item, dict) else None
        if not isinstance(ident, str) or not SNAKE.match(ident):
            errors.append(f"{what}[{n}]: id {ident!r} is not snake_case")
        elif ident in ids:
            errors.append(f"{what}: duplicate id {ident}")
        else:
            ids.append(ident)
    return ids


def scalar(value: Any) -> bool:
    return isinstance(value, str | int | float | bool | dt.date)


def filter_value_ok(value: Any) -> bool:
    """A value, a non-empty list of values, or an inclusive range {from, to}."""
    if isinstance(value, list):
        return bool(value) and all(scalar(v) for v in value)
    if isinstance(value, dict):
        return set(value) == {"from", "to"} and all(scalar(v) for v in value.values())
    return scalar(value)


# The fields each list entry may have (spec/README.md).
FIELDS = {
    "sites": {"id", "name", "kind"},
    "departments": {"id", "name", "site", "parent", "headcount_start", "headcount_end"},
    "key_people": {"id", "employee_id", "department", "role", "direct_reports", "note"},
    "events": {"id", "date", "site", "kind", "title", "description"},
}


def test_scenario_validates() -> None:
    s = scenario()
    missing = [key for key in TOP if key not in s]
    assert not missing, f"spec/scenario.yml is missing {missing}"
    errors: list[str] = []

    if not (number(s["seed"]) and isinstance(s["seed"], int)):
        errors.append("seed must be an integer")

    company = s["company"] if isinstance(s["company"], dict) else {}
    for key in ("name", "industry"):
        if not text(company.get(key)):
            errors.append(f"company.{key} is missing")
    target = company.get("headcount_target")
    if not (isinstance(target, int) and number(target) and 800 <= target <= 1000):
        errors.append(f"company.headcount_target must be an integer from 800 to 1000: {target!r}")
    if as_date(company.get("start_date")) != START:
        errors.append(f"company.start_date must be {START}")
    if as_date(company.get("end_date")) != END:
        errors.append(f"company.end_date must be {END}")

    site_ids = check_ids(s["sites"], "sites", errors)
    if set(site_ids) != set(SITES):
        errors.append(f"sites must be exactly {sorted(SITES)}: {sorted(site_ids)}")
    for site in s["sites"] if isinstance(s["sites"], list) else []:
        if not isinstance(site, dict):
            continue
        if not text(site.get("name")):
            errors.append(f"site {site.get('id')}: name is missing")
        if site.get("id") in SITES and site.get("kind") != SITES[site["id"]]:
            errors.append(f"site {site.get('id')}: kind must be {SITES[site['id']]}")

    departments = s["departments"] if isinstance(s["departments"], list) else []
    dept_ids = check_ids(s["departments"], "departments", errors)
    parent_of: dict[str, Any] = {}
    for dept in departments:
        if not isinstance(dept, dict):
            continue
        ident = dept.get("id")
        if not text(dept.get("name")):
            errors.append(f"department {ident}: name is missing")
        if dept.get("site") not in site_ids:
            errors.append(f"department {ident}: unknown site {dept.get('site')!r}")
        parent = dept.get("parent")
        if parent is not None and parent not in dept_ids:
            errors.append(f"department {ident}: unknown parent {parent!r}")
        parent_of[ident] = parent
    for start in parent_of:
        seen, node = set(), start
        while node is not None and node in parent_of:
            if node in seen:
                errors.append(f"department {start}: its parents form a cycle")
                break
            seen.add(node)
            node = parent_of[node]
    for site in site_ids:
        if not any(isinstance(d, dict) and d.get("site") == site for d in departments):
            errors.append(f"site {site} has no department")
    ai = [d for d in departments if isinstance(d, dict) and d.get("id") == "ai_automation"]
    if not ai or ai[0].get("site") != "head_office":
        errors.append("department ai_automation must exist, at head_office")

    check_ids(s["events"], "events", errors)
    for event in s["events"] if isinstance(s["events"], list) else []:
        if not isinstance(event, dict):
            continue
        ident = event.get("id")
        day = as_date(event.get("date"))
        if day is None or not START <= day <= END:
            errors.append(f"event {ident}: date {event.get('date')!r} is outside {START}..{END}")
        if event.get("site") is not None and event.get("site") not in site_ids:
            errors.append(f"event {ident}: unknown site {event.get('site')!r}")
        for key in ("kind", "title", "description"):
            if not text(event.get(key)):
                errors.append(f"event {ident}: {key} is missing")

    check_ids(s["rates"], "rates", errors)
    check_ids(s["planted_facts"], "planted_facts", errors)

    # Only the documented fields (spec/README.md). A plain value holding a comma inside {…} is
    # cut there by YAML, and the rest of it turns into a stray key: this catches that too.
    for section, fields in FIELDS.items():
        items = s.get(section)
        if section in s and not isinstance(items, list):
            errors.append(f"{section} must be a list")
            continue
        for item in items or []:
            if isinstance(item, dict) and set(item) - fields:
                stray = sorted(str(k) for k in set(item) - fields)
                errors.append(f"{section} {item.get('id')}: unknown fields {stray}")
    assert not errors, report(errors)


def test_scenario_story_events() -> None:
    events = [e for e in scenario().get("events") or [] if isinstance(e, dict)]
    errors = []
    for kind, site, first, last in STORY_EVENTS:
        found = [
            e
            for e in events
            if e.get("kind") == kind
            and e.get("site") == site
            and (day := as_date(e.get("date"))) is not None
            and first <= day <= last
        ]
        if not found:
            errors.append(f"no {kind} event at {site} dated {first}..{last}")
    assert not errors, report(errors)


def facts() -> list[Any]:
    items = scenario().get("planted_facts")
    assert isinstance(items, list) and items, "planted_facts must be a non-empty list"
    return items


def test_facts_have_target_and_tolerance() -> None:
    errors = []
    for n, fact in enumerate(facts()):
        if not isinstance(fact, dict):
            errors.append(f"planted_facts[{n}] is not a mapping")
            continue
        ident = fact.get("id", f"planted_facts[{n}]")
        if not (isinstance(fact.get("id"), str) and SNAKE.match(fact["id"])):
            errors.append(f"{ident}: id must be a snake_case name")
        if fact.get("beat") not in BEATS:
            errors.append(f"{ident}: beat {fact.get('beat')!r} is not one of {BEATS}")
        if not text(fact.get("statement")):
            errors.append(f"{ident}: statement is missing")
        for key in ("metric", "table"):
            if not (isinstance(fact.get(key), str) and SNAKE.match(fact[key])):
                errors.append(f"{ident}: {key} must be a snake_case name")
        if fact.get("unit") not in UNITS:
            errors.append(f"{ident}: unit {fact.get('unit')!r} is not one of {UNITS}")
        filters = fact.get("filters")
        if not isinstance(filters, dict):
            errors.append(f"{ident}: filters must be a mapping (empty if none)")
        else:
            for key, value in filters.items():
                if not filter_value_ok(value):
                    errors.append(f"{ident}: filter {key} must be a value, a list or from/to")
        if not number(fact.get("target")):
            errors.append(f"{ident}: target must be a number")
        tolerance = fact.get("tolerance")
        if not (
            isinstance(tolerance, dict)
            and len(tolerance) == 1
            and set(tolerance) <= {"abs", "rel"}
            and number(next(iter(tolerance.values())))
            and next(iter(tolerance.values())) > 0
        ):
            errors.append(f"{ident}: tolerance must be exactly one of abs or rel, above 0")
    assert not errors, report(errors)


def test_facts_cover_every_beat() -> None:
    covered = {f.get("beat") for f in facts() if isinstance(f, dict)}
    missing = [beat for beat in BEATS if beat not in covered]
    assert not missing, f"beats with no planted fact: {missing}"


def test_fact_filters_are_mart_columns() -> None:
    the_facts = facts()
    by_name = mart_tables(load(SCHEMA))
    errors = []
    for n, fact in enumerate(the_facts):
        if not isinstance(fact, dict):
            continue
        ident = fact.get("id", f"planted_facts[{n}]")
        table = by_name.get(fact.get("table"))
        if table is None:
            errors.append(f"{ident}: table {fact.get('table')!r} is not a mart in spec/schema.yml")
            continue
        names = {c.get("name") for c in table.get("columns") or [] if isinstance(c, dict)}
        for key in fact.get("filters") or {}:
            if key not in names:
                errors.append(f"{ident}: filter {key!r} is not a column of {fact['table']}")
    assert not errors, report(errors)


def rates() -> list[Any]:
    items = scenario().get("rates")
    assert isinstance(items, list) and items, "rates must be a non-empty list"
    return items


def test_rates_have_benchmark_and_source() -> None:
    errors = []
    for n, rate in enumerate(rates()):
        if not isinstance(rate, dict):
            errors.append(f"rates[{n}] is not a mapping")
            continue
        ident = rate.get("id", f"rates[{n}]")
        if not (isinstance(rate.get("id"), str) and SNAKE.match(rate["id"])):
            errors.append(f"{ident}: id must be a snake_case name")
        if rate.get("area") not in AREAS:
            errors.append(f"{ident}: area {rate.get('area')!r} is not one of {AREAS}")
        for key in ("description", "unit", "applies_to"):
            if not text(rate.get(key)):
                errors.append(f"{ident}: {key} is missing")
        if not number(rate.get("target")):
            errors.append(f"{ident}: target must be a number")
        bench = rate.get("benchmark")
        if not isinstance(bench, dict):
            errors.append(f"{ident}: benchmark is missing")
            continue
        low, high = bench.get("low"), bench.get("high")
        if not (number(low) and number(high) and low <= high):
            errors.append(f"{ident}: benchmark low and high must be numbers with low <= high")
        if not text(bench.get("source")):
            errors.append(f"{ident}: benchmark source is missing")
        if not (isinstance(bench.get("url"), str) and bench["url"].startswith("https://")):
            errors.append(f"{ident}: benchmark url must start with https://")
        if as_date(bench.get("retrieved")) is None:
            errors.append(f"{ident}: benchmark retrieved must be a date")
    covered = {r.get("area") for r in rates() if isinstance(r, dict)}
    for area in ("R1", "R3", "R4", "R5"):
        if area not in covered:
            errors.append(f"no rate for area {area}")
    assert not errors, report(errors)


def test_rate_targets_inside_benchmarks() -> None:
    errors = []
    for n, rate in enumerate(rates()):
        bench = rate.get("benchmark") if isinstance(rate, dict) else None
        target = rate.get("target") if isinstance(rate, dict) else None
        low = bench.get("low") if isinstance(bench, dict) else None
        high = bench.get("high") if isinstance(bench, dict) else None
        ident = rate.get("id", f"rates[{n}]") if isinstance(rate, dict) else f"rates[{n}]"
        if not (number(target) and number(low) and number(high)):
            errors.append(f"{ident}: target, low and high must all be numbers")
        elif not low <= target <= high:
            errors.append(f"{ident}: target {target} is outside its benchmark {low}..{high}")
    assert not errors, report(errors)
