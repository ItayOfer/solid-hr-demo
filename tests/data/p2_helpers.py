"""Shared helpers for the P2 acceptance tests in tests/data/ (docs/phases/P2.md).

Readers open their files when called, and the generator runs from a cached helper called inside
each test body, never from a fixture: a module that doesn't exist yet is then an expected failure
of that test (a strict expected failure), not a collection or setup error.
"""

from __future__ import annotations

import atexit
import csv
import functools
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "spec" / "scenario.yml"
SCHEMA = ROOT / "spec" / "schema.yml"
GLOSSARY = ROOT / "spec" / "glossary.yml"
FIXTURES = ROOT / "spec" / "fixtures" / "glossary"
PIPELINE = ROOT / "pipeline"
QA = ROOT / "docs" / "phases" / "P2-qa"

DATABASE, SCHEMA_NAME = "TEST_SANDBOX", "ASSIGNMENT_ITAY"


def load(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def sources() -> list[dict[str, Any]]:
    return load(SCHEMA)["sources"]


def declared(source: dict[str, Any]) -> list[str]:
    return [c["name"] for c in source["columns"]]


def read_csv(path: Path) -> tuple[list[str], list[list[str]]]:
    """Header and rows of a CSV file written to the P2 contract (quoted fields may hold commas,
    quotes or line breaks)."""
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    return rows[0], rows[1:]


def temporary_folder(prefix: str) -> Path:
    """A new empty folder, removed when the test session ends (the generator's output is large)."""
    folder = Path(tempfile.mkdtemp(prefix=prefix))
    atexit.register(shutil.rmtree, folder, True)
    return folder


def generate(out: Path) -> int:
    """Run the generator into `out`, as `uv run python -m hr_datagen.generate --out <out>` does."""
    from hr_datagen import generate as generator

    return generator.main(["--out", str(out)])


@functools.cache
def generated_run() -> tuple[Path, int]:
    """The generator's output folder for the scenario's seed and its exit code, made once per
    test session. It exits 1 after writing when a self-check misses (docs/phases/P2.md, T2)."""
    out = temporary_folder("p2-generated-")
    return out, generate(out)


def generated() -> Path:
    return generated_run()[0]


def report(errors: list[str], limit: int = 40) -> str:
    """The failure message: the problems found, one per line (at most `limit` of them)."""
    shown = errors[:limit]
    more = f"\n- … and {len(errors) - limit} more" if len(errors) > limit else ""
    return f"{len(errors)} problem(s):\n" + "\n".join(f"- {e}" for e in shown) + more


# --- dbt project checks (T4 and T5) -------------------------------------------------------------

MODELS = PIPELINE / "models"


def _tests_of(entry: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """A model's or column's generic tests as (name, arguments). Accepts `tests` or `data_tests`,
    a bare name or a mapping, and arguments at the top level or under `arguments`."""
    result = []
    for item in (entry.get("data_tests") or []) + (entry.get("tests") or []):
        if isinstance(item, str):
            result.append((item, {}))
        elif isinstance(item, dict) and len(item) == 1:
            name, args = next(iter(item.items()))
            args = args or {}
            result.append((name, {**args, **(args.get("arguments") or {})}))
    return result


def _ref_target(value: Any) -> str | None:
    """`ref('x')` or `ref("x")`, with or without Jinja braces, gives x."""
    match = re.search(r"ref\(\s*['\"](\w+)['\"]\s*\)", str(value or ""))
    return match[1] if match else None


def models_yaml(folder: Path) -> dict[str, dict[str, Any]]:
    """Every model entry in the YAML files of a models folder, by name."""
    result: dict[str, dict[str, Any]] = {}
    for path in sorted(folder.glob("*.yml")) + sorted(folder.glob("*.yaml")):
        for model in (load(path) or {}).get("models") or []:
            result[model["name"]] = model
    return result


def model_files_problems(folder: Path, names: set[str]) -> list[str]:
    found = {p.stem for p in folder.glob("*.sql")} if folder.is_dir() else set()
    errors = [f"no model {folder.name}/{n}.sql" for n in sorted(names - found)]
    errors += [f"model {folder.name}/{n}.sql is not in the spec" for n in sorted(found - names)]
    return errors


def yaml_problems(folder: Path, spec_tables: dict[str, dict[str, Any]]) -> list[str]:
    """The YAML of each model matches the spec (docs/phases/P2.md, T1, test_..._yaml_...)."""
    entries = models_yaml(folder) if folder.is_dir() else {}
    errors = []
    for name, table in spec_tables.items():
        model = entries.get(name)
        if model is None:
            errors.append(f"{name}: no YAML entry in {folder.name}/")
            continue
        if model.get("description") != table["comment"]:
            errors.append(f"{name}: description is not the spec's comment")
        columns = model.get("columns") or []
        if [c.get("name") for c in columns] != [c["name"] for c in table["columns"]]:
            errors.append(f"{name}: columns are not the spec's, in order")
            continue
        key = table["primary_key"]
        for spec_column, entry in zip(table["columns"], columns, strict=True):
            col = spec_column["name"]
            tests = _tests_of(entry)
            names = [t for t, _ in tests]
            if entry.get("description") != spec_column["comment"]:
                errors.append(f"{name}.{col}: description is not the spec's comment")
            needs_not_null = spec_column.get("nullable", True) is False or key == [col]
            if needs_not_null and "not_null" not in names:
                errors.append(f"{name}.{col}: no not_null test")
            if key == [col] and "unique" not in names:
                errors.append(f"{name}.{col}: no unique test on the primary key")
            if "references" in spec_column:
                target, field = spec_column["references"].split(".")
                if table.get("layer") == "stg":
                    target = f"stg_{target}"
                ok = any(
                    t == "relationships"
                    and _ref_target(a.get("to")) == target
                    and a.get("field") == field
                    for t, a in tests
                )
                if not ok:
                    errors.append(f"{name}.{col}: no relationships test to {target}.{field}")
        if len(key) > 1:
            ok = any(
                t == "unique" and all(k in str(a.get("column_name", "")) for k in key)
                for t, a in _tests_of(model)
            )
            if not ok:
                errors.append(f"{name}: no model-level unique test naming {', '.join(key)}")
    return errors
