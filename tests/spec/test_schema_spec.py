"""Gate G2, the data model (P1-T3): spec/schema.yml lints clean, maps R1 to R5 to named columns,
feeds every core table into a planned mart, and docs/erd.md is rendered from it.
Format: spec/README.md; conventions: ADR-007; raw and staging derived from sources: ADR-011."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from spec_files import AREAS, ERD, ROOT, SCHEMA, SNAKE, column_names, load, report, tables, text

pytestmark = pytest.mark.xfail(strict=True, reason="P1-T3 writes spec/schema.yml and its ERD")

TYPE = re.compile(
    r"^(NUMBER\(\d+,\s*\d+\)|NUMBER|INTEGER|FLOAT|VARCHAR(\(\d+\))?|BOOLEAN|DATE|TIME|TIMESTAMP_NTZ)$"
)
SYSTEMS = ("hr", "time_clock", "leave", "finance", "operations")
HISTORY = ("none", "effective_dated", "event")
PII = ("contact", "personal", "pay")
CONTACT_WORDS = ("email", "phone", "address")


def schema() -> dict[str, Any]:
    data = load(SCHEMA)
    assert isinstance(data, dict), "spec/schema.yml must be a mapping"
    for key in ("requirements", "sources", "tables"):
        assert key in data, f"spec/schema.yml is missing {key}"
    assert isinstance(data["sources"], list) and data["sources"], "sources must be a list"
    assert isinstance(data["tables"], list) and data["tables"], "tables must be a list"
    return data


def declared(spec: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    """(table name, layer, table) for every table whose columns are written in the spec: each
    source as its stg_ table (declared columns and flags), then the core and mart tables. The
    raw_ tables are all text by rule and are not checked against ADR-007's conventions."""
    every = tables(spec)
    result = [
        (f"stg_{s.get('name')}", "stg", every[f"stg_{s.get('name')}"]) for s in spec["sources"]
    ]
    result += [(t.get("name"), t.get("layer"), t) for t in spec["tables"]]
    return result


def core_and_mart(spec: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {t.get("name"): t for t in spec["tables"] if t.get("layer") in ("core", "mart")}


def test_tables_have_grain_key_and_comment() -> None:
    spec = schema()
    errors = []
    names: list[str] = []
    for source in spec["sources"]:
        name = source.get("name")
        if not (isinstance(name, str) and SNAKE.match(name)):
            errors.append(f"source {name!r}: name is not snake_case")
            continue
        names += [f"raw_{name}", f"stg_{name}"]
        for key in ("comment", "grain"):
            if not text(source.get(key)):
                errors.append(f"source {name}: {key} is missing")
        key = source.get("primary_key")
        if not (isinstance(key, list) and key and set(key) <= set(column_names(source))):
            errors.append(f"source {name}: primary_key must list some of its columns")
    for table in spec["tables"]:
        name, layer = table.get("name"), table.get("layer")
        if not (isinstance(name, str) and SNAKE.match(name)):
            errors.append(f"table {name!r}: name is not snake_case")
            continue
        names.append(name)
        if layer == "core" and not name.startswith("core_"):
            errors.append(f"{name}: a core table's name starts with core_")
        elif layer == "mart" and not name.startswith(("mart_fct_", "mart_dim_")):
            errors.append(f"{name}: a mart's name starts with mart_fct_ or mart_dim_")
        elif layer not in ("core", "mart"):
            errors.append(f"{name}: layer must be core or mart (raw and stg come from sources)")
        for key in ("comment", "grain"):
            if not text(table.get(key)):
                errors.append(f"{name}: {key} is missing")
        key = table.get("primary_key")
        if not (isinstance(key, list) and key and set(key) <= set(column_names(table))):
            errors.append(f"{name}: primary_key must list some of its columns")
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if duplicates:
        errors.append(f"table names used twice: {duplicates}")
    assert not errors, report(errors)


def test_columns_have_type_and_comment() -> None:
    errors = []
    for name, _layer, table in declared(schema()):
        columns = table.get("columns") or []
        if not columns:
            errors.append(f"{name}: no columns")
        seen: set[str] = set()
        for column in columns:
            col, kind = column.get("name"), column.get("type")
            where = f"{name}.{col}"
            if not (isinstance(col, str) and SNAKE.match(col)):
                errors.append(f"{where}: name is not snake_case")
                continue
            if col in seen:
                errors.append(f"{where}: column listed twice")
            seen.add(col)
            if not (isinstance(kind, str) and TYPE.match(kind)):
                errors.append(f"{where}: type {kind!r} is not an allowed Snowflake type")
                continue
            if not text(column.get("comment")):
                errors.append(f"{where}: comment is missing")
            if "nullable" in column and not isinstance(column["nullable"], bool):
                errors.append(f"{where}: nullable must be true or false")
            if col.startswith("is_") != (kind == "BOOLEAN"):
                errors.append(f"{where}: names starting is_ are BOOLEAN, and the reverse")
            if col.startswith("is_"):
                continue  # a flag such as is_full_time: the suffix rules below don't apply
            if col.endswith("_date") != (kind == "DATE"):
                errors.append(f"{where}: names ending _date are DATE, and DATE names end _date")
            if col.endswith("_time") != (kind == "TIME"):
                errors.append(f"{where}: names ending _time are TIME, and the reverse")
            if col.endswith("_at") != (kind == "TIMESTAMP_NTZ"):
                errors.append(f"{where}: names ending _at are TIMESTAMP_NTZ, and the reverse")
    assert not errors, report(errors)


def test_foreign_keys_resolve() -> None:
    spec = schema()
    errors = []

    def resolve(where: str, column: dict[str, Any], targets: dict[str, Any], kind: str) -> None:
        ref = column.get("references")
        if not (isinstance(ref, str) and ref.count(".") == 1):
            errors.append(f"{where}: references must be <table>.<column>: {ref!r}")
            return
        table_name, col = ref.split(".")
        target = targets.get(table_name)
        if target is None:
            errors.append(f"{where}: references unknown {kind} {table_name!r}")
            return
        if target.get("primary_key") != [col]:
            errors.append(f"{where}: {ref} is not {table_name}'s single-column primary key")
            return
        theirs = next((c for c in target.get("columns") or [] if c.get("name") == col), {})
        if str(column.get("type")).replace(" ", "") != str(theirs.get("type")).replace(" ", ""):
            errors.append(f"{where}: type differs from {ref}")

    # Sources reference sources; core tables reference core tables; marts reference marts.
    groups = [("source", spec["sources"])] + [
        (layer, [t for t in spec["tables"] if t.get("layer") == layer])
        for layer in ("core", "mart")
    ]
    for kind, group in groups:
        targets = {t.get("name"): t for t in group}
        for table in group:
            for column in table.get("columns") or []:
                if "references" in column:
                    where = f"{table.get('name')}.{column.get('name')}"
                    resolve(where, column, targets, kind)
    assert not errors, report(errors)


def test_core_history_is_explicit() -> None:
    errors = []
    for table in schema()["tables"]:
        if table.get("layer") != "core":
            continue
        name, history = table.get("name"), table.get("history")
        columns = {c.get("name"): c for c in table.get("columns") or []}
        if history not in HISTORY:
            errors.append(f"{name}: history must be one of {HISTORY}")
        elif history == "effective_dated":
            start, end = columns.get("valid_from_date"), columns.get("valid_to_date")
            if not start or start.get("type") != "DATE" or start.get("nullable", True):
                errors.append(f"{name}: needs valid_from_date, a DATE, not nullable")
            if not end or end.get("type") != "DATE" or end.get("nullable", True) is not True:
                errors.append(f"{name}: needs valid_to_date, a nullable DATE (null = current)")
        elif history == "event":
            if not any(c.get("type") in ("DATE", "TIMESTAMP_NTZ") for c in columns.values()):
                errors.append(f"{name}: an event table needs a date or timestamp column")
    assert not errors, report(errors)


def test_contact_columns_are_tagged() -> None:
    errors = []
    for name, layer, table in declared(schema()):
        for column in table.get("columns") or []:
            col, pii = str(column.get("name")), column.get("pii")
            where = f"{name}.{col}"
            if pii is not None and pii not in PII:
                errors.append(f"{where}: pii must be one of {PII}")
            holds_details = any(w in col for w in CONTACT_WORDS) or col == "birth_date"
            if holds_details and column.get("type") != "BOOLEAN" and pii is None:
                errors.append(f"{where}: holds contact or personal details, so needs pii")
            if layer == "mart" and pii == "contact":
                errors.append(f"{where}: contact details never go into a mart")
    assert not errors, report(errors)


def test_sources_are_well_formed() -> None:
    spec = schema()
    feeding = {
        f for t in spec["tables"] if t.get("layer") == "core" for f in t.get("built_from") or []
    }
    errors = []
    for source in spec["sources"]:
        name = source.get("name")
        if source.get("system") not in SYSTEMS:
            errors.append(f"source {name}: system must be one of {SYSTEMS}")
        if source.get("file") != f"{name}.csv":
            errors.append(f"source {name}: file must be {name}.csv")
        if not source.get("columns"):
            errors.append(f"source {name}: no columns")
        flags = source.get("flags") or []
        if not isinstance(flags, list):
            errors.append(f"source {name}: flags must be a list")
            flags = []
        for flag in flags:
            flag_name = flag.get("name") if isinstance(flag, dict) else None
            if not (
                isinstance(flag_name, str)
                and SNAKE.match(flag_name)
                and flag_name.startswith("is_")
            ):
                errors.append(f"source {name}: flag {flag_name!r} must be snake_case, starting is_")
            if (
                not isinstance(flag, dict)
                or not text(flag.get("comment"))
                or not text(flag.get("rule"))
            ):
                errors.append(f"source {name}: flag {flag_name!r} needs a comment and a rule")
            if isinstance(flag, dict) and flag.get("type", "BOOLEAN") != "BOOLEAN":
                errors.append(f"source {name}: flag {flag_name!r} is a BOOLEAN")
        if f"stg_{name}" not in feeding:
            errors.append(f"source {name}: no core table is built from stg_{name}")
    assert not errors, report(errors)


def test_erd_is_up_to_date(monkeypatch: pytest.MonkeyPatch) -> None:
    from hr_datagen.erd import render

    spec = schema()
    monkeypatch.chdir(ROOT)
    rendered = render(Path("spec/schema.yml"))
    assert rendered == ERD.read_text(encoding="utf-8"), "docs/erd.md is stale: run make erd"
    missing = [
        name
        for name in core_and_mart(spec)
        if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(str(name))}(?![A-Za-z0-9_])", rendered)
    ]
    assert not missing, f"tables missing from the ERD: {missing}"


def test_erd_check_catches_drift(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from hr_datagen.erd import main, render

    monkeypatch.chdir(ROOT)
    out = tmp_path / "erd.md"
    assert main(["--out", str(out)]) == 0
    assert out.read_text(encoding="utf-8") == render(Path("spec/schema.yml"))
    assert main(["--check", "--out", str(out)]) == 0, "--check fails on a current file"
    out.write_text(out.read_text(encoding="utf-8") + "\na stale line\n", encoding="utf-8")
    assert main(["--check", "--out", str(out)]) == 1, "--check passes on a stale file"


def test_requirements_map_to_columns() -> None:
    spec = schema()
    known = core_and_mart(spec)
    mapping = spec["requirements"]
    errors = []
    if not isinstance(mapping, dict) or set(mapping) != set(AREAS):
        errors.append(f"requirements must have exactly {AREAS}")
        mapping = mapping if isinstance(mapping, dict) else {}
    found: dict[str, list[dict[str, Any]]] = {}
    for area, refs in mapping.items():
        if not isinstance(refs, list) or not refs:
            errors.append(f"{area}: must list at least one table.column")
            continue
        for ref in refs:
            table_name, _, col = str(ref).partition(".")
            column = next(
                (
                    c
                    for c in (known.get(table_name) or {}).get("columns") or []
                    if c.get("name") == col
                ),
                None,
            )
            if column is None:
                errors.append(f"{area}: {ref} is not a core or mart column")
            else:
                found.setdefault(area, []).append(column)
    r1 = found.get("R1", [])
    if not any(str(c.get("name")).endswith("hire_date") for c in r1):
        errors.append("R1 must include the hire date column")
    if not any(str(c.get("name")).endswith("exit_date") for c in r1):
        errors.append("R1 must include the exit date column")
    if not any(c.get("pii") == "contact" for c in r1):
        errors.append("R1 must include a contact column (pii: contact)")
    assert not errors, report(errors)


def test_every_core_table_feeds_a_mart() -> None:
    spec = schema()
    every = tables(spec)
    staging = {n for n, t in every.items() if t.get("layer") == "stg"}
    known = core_and_mart(spec)
    errors = []
    fed: set[str] = set()
    for name, table in known.items():
        built = table.get("built_from")
        if not isinstance(built, list) or not built:
            errors.append(f"{name}: built_from must list what it is built from")
            continue
        if table.get("layer") == "core":
            wrong = [b for b in built if b not in staging]
            if wrong:
                errors.append(f"{name}: a core table is built from stg_ tables only: {wrong}")
        else:
            wrong = [b for b in built if b not in known or b == name]
            if wrong:
                errors.append(f"{name}: a mart is built from core or other mart tables: {wrong}")
            fed |= set(built)
    for name, table in known.items():
        if table.get("layer") == "core" and name not in fed:
            errors.append(f"{name}: no mart is built from it")
    assert not errors, report(errors)
