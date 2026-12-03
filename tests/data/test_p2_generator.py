"""P2-T2 acceptance: the generator's files follow the contract in docs/phases/P2.md.

The generator runs once per session (p2_helpers.generated_run), from inside the first test that
needs it. These tests need no Snowflake.
"""

import datetime as dt
import filecmp
import json
import re

import pytest
from hr_datagen import truth
from p2_helpers import (
    SCENARIO,
    declared,
    generate,
    generated,
    generated_run,
    load,
    read_csv,
    report,
    sources,
    temporary_folder,
)

pytestmark = pytest.mark.xfail(strict=True)

END = dt.date(2026, 11, 30)
DAILY_START = dt.date(2023, 1, 1)
NUMBER_PS = re.compile(r"^NUMBER\((\d+),\s*(\d+)\)$")
VARCHAR_N = re.compile(r"^VARCHAR\((\d+)\)$")
INTEGER = re.compile(r"^-?\d+$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME = re.compile(r"^\d{2}:\d{2}:\d{2}$")
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


def table(name: str) -> tuple[list[str], list[list[str]]]:
    return read_csv(generated() / f"{name}.csv")


def column(name: str, column_name: str) -> list[str]:
    header, rows = table(name)
    index = header.index(column_name)
    return [row[index] for row in rows]


def valid(spec_type: str, value: str) -> bool:
    """A non-empty value written as the CSV contract says for its spec type."""
    kind = spec_type.strip().upper()
    if kind in ("INTEGER", "NUMBER"):
        return bool(INTEGER.match(value))
    if match := NUMBER_PS.match(kind):
        precision, scale = int(match[1]), int(match[2])
        pattern = rf"^-?(\d+)\.\d{{{scale}}}$" if scale else r"^-?(\d+)$"
        found = re.match(pattern, value)
        return bool(found) and len(found[1].lstrip("0")) <= precision - scale
    if kind == "FLOAT":
        try:
            float(value)
        except ValueError:
            return False
        return True
    if kind == "BOOLEAN":
        return value in ("true", "false")
    try:
        if kind == "DATE":
            return bool(DATE.match(value)) and bool(dt.date.fromisoformat(value))
        if kind == "TIME":
            return bool(TIME.match(value)) and bool(dt.time.fromisoformat(value))
        if kind == "TIMESTAMP_NTZ":
            return bool(TIMESTAMP.match(value)) and bool(dt.datetime.fromisoformat(value))
    except ValueError:
        return False
    if match := VARCHAR_N.match(kind):
        return len(value) <= int(match[1])
    return kind == "VARCHAR"


def test_generator_writes_every_source_file() -> None:
    folder = generated()
    expected = {f"{s['name']}.csv" for s in sources()} | {"truth.json"}
    found = {p.name for p in folder.iterdir()}
    assert found == expected, f"missing {expected - found}, unexpected {found - expected}"
    errors = []
    for source in sources():
        header, rows = table(source["name"])
        if header != declared(source):
            errors.append(f"{source['name']}: header {header}, expected {declared(source)}")
            continue
        raw = (folder / f"{source['name']}.csv").read_bytes()
        if b"\r" in raw or raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{source['name']}: not plain UTF-8 with \\n line endings")
        types = {c["name"]: c["type"] for c in source["columns"]}
        key = [(header.index(c), types[c]) for c in source["primary_key"]]
        keys = [tuple(sort_key(row[i], kind) for i, kind in key) for row in rows]
        if keys != sorted(keys):
            errors.append(f"{source['name']}: rows are not sorted by primary key")
    assert not errors, report(errors)


def sort_key(value: str, spec_type: str) -> tuple:
    """How a primary-key value sorts: numbers as numbers, everything else as written (ISO dates
    and times sort as text)."""
    if spec_type.upper() in ("INTEGER", "NUMBER") and INTEGER.match(value):
        return (0, int(value), "")
    return (1, 0, value)


def test_generator_values_match_declared_types() -> None:
    errors = []
    for source in sources():
        header, rows = table(source["name"])
        specs = [(i, c) for i, c in enumerate(source["columns"])]
        for number, row in enumerate(rows, start=1):
            if len(row) != len(header):
                errors.append(f"{source['name']} row {number}: {len(row)} fields")
                continue
            for index, spec in specs:
                value = row[index]
                if value == "":
                    if spec.get("nullable", True) is False:
                        errors.append(f"{source['name']} row {number}: {spec['name']} is empty")
                elif not valid(spec["type"], value):
                    errors.append(
                        f"{source['name']} row {number}: {spec['name']}={value!r} "
                        f"is not {spec['type']}"
                    )
            if len(errors) > 200:
                break
    assert not errors, report(errors)


def test_generator_keys_unique_and_resolve() -> None:
    by_name = {s["name"]: s for s in sources()}
    errors = []
    for source in sources():
        header, rows = table(source["name"])
        key = [header.index(c) for c in source["primary_key"]]
        seen: set[tuple[str, ...]] = set()
        for row in rows:
            value = tuple(row[i] for i in key)
            if value in seen:
                errors.append(f"{source['name']}: primary key {value} repeats")
            seen.add(value)
        for spec in source["columns"]:
            if "references" not in spec:
                continue
            target, target_column = spec["references"].split(".")
            assert target in by_name, f"{spec['references']} is not a source"
            known = set(column(target, target_column))
            index = header.index(spec["name"])
            unknown = {row[index] for row in rows if row[index] and row[index] not in known}
            for value in sorted(unknown)[:5]:
                where = f"{source['name']}.{spec['name']}"
                errors.append(f"{where}={value} not in {spec['references']}")
    assert not errors, report(errors)


def test_generator_follows_the_scenario() -> None:
    scenario = load(SCENARIO)
    errors = []

    _, rows = table("hr_sites")
    sites = sorted((r[0], r[1], r[2]) for r in rows)
    want = sorted((s["id"], s["name"], s["kind"]) for s in scenario["sites"])
    if sites != want:
        errors.append(f"hr_sites {sites} != scenario {want}")

    _, rows = table("hr_departments")
    departments = sorted((r[0], r[1], r[2], r[3]) for r in rows)
    want = sorted(
        (d["id"], d["name"], d["site"], d["parent"] or "") for d in scenario["departments"]
    )
    if departments != want:
        errors.append("hr_departments differ from the scenario's departments")

    header, rows = table("operations_company_events")
    order = [
        "company_event_id",
        "event_date",
        "site_id",
        "event_kind",
        "event_title",
        "event_description",
    ]
    events = sorted(tuple(r[header.index(c)] for c in order) for r in rows)
    want = sorted(
        (
            e["id"],
            e["date"].isoformat(),
            e["site"] or "",
            e["kind"],
            e["title"],
            e["description"],
        )
        for e in scenario["events"]
    )
    if events != want:
        errors.append("operations_company_events differ from the scenario's events")

    if sorted(column("leave_types", "leave_type_id")) != ["sick", "unpaid", "vacation"]:
        errors.append("leave types are not exactly vacation, sick and unpaid")

    if "4012" not in column("hr_employees", "employee_id"):
        errors.append("employee 4012 (key person south_picking_manager) is missing")
    header, rows = table("hr_assignments")
    on_day = "2025-01-01"
    placed = [
        r
        for r in rows
        if r[header.index("employee_id")] == "4012"
        and r[header.index("effective_date")] <= on_day
        and (r[header.index("end_date")] or "9999-12-31") >= on_day
    ]
    if [r[header.index("department_id")] for r in placed] != ["south_picking"]:
        errors.append("employee 4012 is not assigned to south_picking on 1 January 2025")

    founded = scenario["company"]["founded_date"].isoformat()
    if min(column("hr_employees", "hire_date")) < founded:
        errors.append(f"a hire date is before the founding date {founded}")
    daily_starts = {
        ("operations_shifts", "shift_date"): 10,
        ("time_clock_punches", "punch_local_at"): 10,
        ("leave_requests", "start_date"): 10,
        ("finance_department_budgets", "month_start_date"): 10,
    }
    for (name, column_name), width in daily_starts.items():
        first = min(v[:width] for v in column(name, column_name))
        if first < DAILY_START.isoformat():
            errors.append(f"{name}.{column_name} starts on {first}, before 2023-01-01")
    for source in sources():
        header, rows = table(source["name"])
        for spec in source["columns"]:
            if spec["type"] not in ("DATE", "TIMESTAMP_NTZ"):
                continue
            index = header.index(spec["name"])
            values = [r[index][:10] for r in rows if r[index]]
            if values and max(values) > END.isoformat():
                errors.append(f"{source['name']}.{spec['name']} reaches {max(values)}")
    assert not errors, report(errors)


def test_generator_contact_details_are_fictional() -> None:
    emails = column("hr_employees", "email")
    errors = []
    if len(set(emails)) != len(emails):
        errors.append("emails repeat")
    errors += [f"email {e!r}" for e in emails if not e.endswith("@parcelo.example")][:10]
    phone = re.compile(r"^\+1-\d{3}-555-01\d{2}$")
    phones = column("hr_employees", "phone_number")
    errors += [f"phone {p!r}" for p in phones if p and not phone.match(p)][:10]
    assert not errors, report(errors)


def test_generator_same_seed_same_bytes() -> None:
    first = generated()
    second = temporary_folder("p2-generated-again-")
    generate(second)
    names = sorted(p.name for p in first.iterdir())
    assert names == sorted(p.name for p in second.iterdir())
    _, mismatch, errors = filecmp.cmpfiles(first, second, names, shallow=False)
    assert not mismatch and not errors, f"different bytes: {mismatch}; unreadable: {errors}"


def four_decimals(value: object) -> bool:
    """A JSON number (not a boolean) rounded to 4 decimals."""
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    return is_number and value == round(value, 4)


def test_generator_truth_file() -> None:
    folder, code = generated_run()
    scenario = load(SCENARIO)
    text = (folder / "truth.json").read_text(encoding="utf-8")
    data = json.loads(text)
    errors = []
    if text != json.dumps(data, indent=2, sort_keys=True) + "\n":
        errors.append("truth.json is not written with sorted keys, two-space indent, final newline")
    if set(data) != {"seed", "facts", "rates"} or data.get("seed") != scenario["seed"]:
        errors.append("truth.json needs exactly seed (the scenario's), facts and rates")
    facts = data.get("facts", [])
    if [f.get("id") for f in facts] != [f["id"] for f in scenario["planted_facts"]]:
        errors.append("facts are not the scenario's planted facts, in order")
    for fact, planned in zip(facts, scenario["planted_facts"], strict=False):
        value = fact.get("generated")
        if set(fact) != {"id", "target", "tolerance", "generated"}:
            errors.append(f"fact {fact.get('id')}: fields {sorted(fact)}")
        if fact.get("target") != planned["target"] or fact.get("tolerance") != planned["tolerance"]:
            errors.append(f"fact {planned['id']}: target or tolerance differs from the scenario")
        if not four_decimals(value):
            errors.append(f"fact {planned['id']}: generated {value!r} is not to 4 decimals")
        elif not truth.fact_passes(value, planned):
            errors.append(f"fact {planned['id']}: generated {value} misses {planned['target']}")
    rates = data.get("rates", [])
    if [r.get("id") for r in rates] != [r["id"] for r in scenario["rates"]]:
        errors.append("rates are not the scenario's rates, in order")
    for rate, planned in zip(rates, scenario["rates"], strict=False):
        value = rate.get("generated")
        want = {
            "id": planned["id"],
            "target": planned["target"],
            "low": planned["benchmark"]["low"],
            "high": planned["benchmark"]["high"],
        }
        if {k: rate.get(k) for k in want} != want or set(rate) != {*want, "generated"}:
            errors.append(f"rate {planned['id']}: fields or values differ from the scenario")
        if not four_decimals(value):
            errors.append(f"rate {planned['id']}: generated {value!r} is not to 4 decimals")
        elif not truth.rate_passes(value, planned):
            errors.append(f"rate {planned['id']}: generated {value} outside its range")
    if code != 0:
        errors.append(f"the generator exited {code}")
    assert not errors, report(errors)
