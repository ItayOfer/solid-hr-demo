"""P3-T5 acceptance: introspection, the draft and the build (docs/phases/P3.md; the format:
semantic/README.md). No Snowflake, Tableau or LLM: these read the committed inputs and the layer.

The contract, beyond the format:
- `semantic/inputs/warehouse.json` has `tables: [{name, comment, columns: [{name, comment, …}]}]`
  (with whatever else introspection records); `semantic/inputs/dbt.json` holds the manifest's
  models, descriptions, columns, tests and lineage.
- A metric that reads a pay column has the built-in filter `<column> is not null` for each one.
- `semantic_mcp.build.main(argv)` with `--config PATH` (default `semantic/build.yml`), `--check`,
  `--no-corrections`, `--corrections PATH` and `--out DIR` returns 0 on success and 1 on a stale
  correction or, with `--check`, when `hr.semantic.yml` or `review.md` would change.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
import yaml
from oracle import (
    GLOSSARY_ORACLE,
    LAYER,
    ROOT,
    SCHEMA,
    ask_to_request,
    fixture_db,
    glossary,
    load_yaml,
    resolve,
    resolve_ask,
    run,
    value_of,
)

pytestmark = pytest.mark.xfail(strict=True)

INPUTS = ROOT / "semantic" / "inputs"
CONFIG = ROOT / "semantic" / "build.yml"
FORBIDDEN_KEYS = {
    "account",
    "user",
    "role",
    "warehouse",
    "host",
    "password",
    "token",
    "server",
    "site",
    "url",
}
FORBIDDEN_TEXT = ("snowflakecomputing", "tableau.com", "/Users/", "/home/")
DIMENSION_COLUMNS = (
    "site_id",
    "department_id",
    "job_id",
    "job_family",
    "job_level",
    "manager_employee_id",
    "pay_basis",
    "leave_type_id",
    "event_type",
    "from_department_id",
    "to_department_id",
    "tenure_months",
    "months_since_last_promotion",
    "current_overtime_streak_weeks",
)
MONTHLY = {"mart_fct_employee_month", "mart_fct_department_month"}
DAILY = {"mart_fct_employee_day", "mart_fct_leave_day", "mart_fct_lifecycle_event"}


def spec_tables() -> dict[str, dict]:
    tables = yaml.safe_load(SCHEMA.read_text())["tables"]
    return {t["name"]: t for t in tables if t["name"].startswith(("core_", "mart_"))}


def layer_data() -> dict:
    assert LAYER.exists(), "semantic/hr.semantic.yml does not exist yet"
    return load_yaml(LAYER)


def walk(value, path=""):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield path, key, None
            yield from walk(inner, f"{path}.{key}")
    elif isinstance(value, list):
        for i, inner in enumerate(value):
            yield from walk(inner, f"{path}[{i}]")
    else:
        yield path, None, value


def assert_clean(path: Path) -> None:
    data = json.loads(path.read_text())
    for where, key, value in walk(data):
        if key is not None:
            assert key.lower() not in FORBIDDEN_KEYS, f"{path.name}: key {key} at {where}"
        if isinstance(value, str):
            for text in FORBIDDEN_TEXT:
                assert text not in value, f"{path.name}: {text!r} at {where}"


def compile_on_fixture(layer_obj, request):
    from semantic_mcp import compiler

    try:
        sql = compiler.compile(layer_obj, request, enforce_privacy=False)
        return value_of(*run(fixture_db(), sql))
    except Exception:  # noqa: BLE001 - any failure is a difference from the oracle
        return None


def test_inputs_are_committed_and_clean():
    for name in ("warehouse.json", "dbt.json"):
        assert (INPUTS / name).exists(), f"semantic/inputs/{name} does not exist yet"
        assert_clean(INPUTS / name)
    warehouse = json.loads((INPUTS / "warehouse.json").read_text())
    found = {t["name"].lower(): t for t in warehouse["tables"]}
    for name, spec in spec_tables().items():
        assert name in found, name
        got = [(c["name"].lower(), c["comment"]) for c in found[name]["columns"]]
        want = [(c["name"], c["comment"]) for c in spec["columns"]]
        assert got == want, name
        assert found[name]["comment"] == spec["comment"], name


def test_build_is_reproducible():
    from semantic_mcp import build

    assert CONFIG.exists(), "semantic/build.yml does not exist yet"
    assert build.main(["--config", str(CONFIG), "--check"]) == 0


def test_layer_validates():
    from semantic_mcp import layer

    layer_data()
    assert layer.validate(layer.load(LAYER)) == []


def test_layer_covers_core_marts_and_glossary():
    data = layer_data()
    tables = {t["name"] for t in data["tables"]}
    assert set(spec_tables()) <= tables, sorted(set(spec_tables()) - tables)
    metrics = {m["id"]: m for m in data["metrics"]}
    assert set(glossary()) <= set(metrics), sorted(set(glossary()) - set(metrics))
    facts = {n for n in spec_tables() if n.startswith("mart_fct_")}
    assert facts <= {m["table"] for m in metrics.values()}, sorted(
        facts - {m["table"] for m in metrics.values()}
    )
    joined = {j["to"].split(".")[0] for j in data["joins"]}
    attributes = {
        via["attribute"].split(".")[0]
        for d in data["dimensions"]
        for via in d["via"].values()
        if "attribute" in via
    }
    dims = {n for n in spec_tables() if n.startswith("mart_dim_")} - {"mart_dim_company_event"}
    assert dims <= joined, sorted(dims - joined)
    assert {"mart_dim_site", "mart_dim_department"} <= attributes
    for area in ("R1", "R2", "R3", "R4", "R5"):
        assert sum(m["area"] == area for m in metrics.values()) >= 2, area


def test_layer_dimensions_values_and_synonyms():
    data = layer_data()
    reached = set()
    for d in data["dimensions"]:
        assert d.get("synonyms"), d["id"]
        for via in d["via"].values():
            reached.add(via["attribute"].split(".")[1] if "attribute" in via else via["column"])
    missing = [c for c in DIMENSION_COLUMNS if c not in reached]
    assert not missing, missing
    for m in data["metrics"]:
        assert m.get("synonyms"), m["id"]
        grain = m["time"]["grain"]
        if m["table"] in MONTHLY:
            assert grain == "month", m["id"]
        elif m["table"] in DAILY:
            assert grain == "day", m["id"]

    def values_of(column):
        for d in data["dimensions"]:
            if any(v == {"column": column} for v in d["via"].values()) and d.get("values"):
                return {v["value"]: v["label"] for v in d["values"]}
        return {}

    assert values_of("site_id").get("south") == "South fulfilment centre"
    assert values_of("department_id").get("ai_automation") == "AI and Automation"
    assert set(values_of("leave_type_id")) == {"sick", "unpaid", "vacation"}


def test_layer_privacy():
    data = layer_data()
    spec = spec_tables()
    pay_extra = {("mart_fct_lifecycle_event", "pay_change_pct")}
    protected = set()
    for table in data["tables"]:
        if table["name"] not in spec:
            continue
        spec_columns = {c["name"]: c.get("pii", "none") for c in spec[table["name"]]["columns"]}
        for column in table["columns"]:
            want = (
                "pay"
                if (table["name"], column["name"]) in pay_extra
                else spec_columns[column["name"]]
            )
            assert column["privacy"] == want, (table["name"], column["name"], column["privacy"])
            if want != "none":
                protected.add((table["name"], column["name"]))
    for d in data["dimensions"]:
        for table, via in d["via"].items():
            if "attribute" in via:
                target = tuple(via["attribute"].split("."))
                assert target not in protected, (d["id"], target)
            assert (table, via["column"]) not in protected, (d["id"], table, via["column"])
    # A pay metric leaves out rows with no pay value, so its group counts only people whose pay
    # is in the number (semantic/README.md, "Privacy").
    import sqlglot
    from sqlglot import exp

    pay = {
        (t, c)
        for t, c in protected
        if any(
            col["name"] == c and col["privacy"] == "pay"
            for table in data["tables"]
            if table["name"] == t
            for col in table["columns"]
        )
    }
    for m in data["metrics"]:
        parts = [m.get(k) for k in ("expression", "numerator", "denominator") if m.get(k)]
        read = {
            col.name.lower()
            for part in parts
            for col in sqlglot.parse_one(part, read="snowflake").find_all(exp.Column)
        }
        filters = {" ".join(f.lower().split()) for f in m.get("filters") or []}
        for column in sorted(read):
            if (m["table"], column) in pay:
                assert f"{column} is not null" in filters, (m["id"], column)


def test_draft_flags_every_difference_from_oracle(tmp_path):
    from semantic_mcp import build, layer

    assert build.main(["--config", str(CONFIG), "--no-corrections", "--out", str(tmp_path)]) == 0
    draft_path = tmp_path / "hr.semantic.yml"
    draft = load_yaml(draft_path)
    draft_obj = layer.load(draft_path)
    expected = {m: g["worked_example"]["expected"] for m, g in glossary().items()}
    metrics = {m["id"]: m for m in draft["metrics"]}
    for metric_id, reading in GLOSSARY_ORACLE.items():
        assert metric_id in metrics, metric_id
        metric = metrics[metric_id]
        differs = False
        try:
            differs |= resolve(draft, metric["example"]["request"]) != resolve_ask(
                draft, metric_id, reading.example
            )
            example = compile_on_fixture(draft_obj, metric["example"]["request"])
            differs |= example is None or round(example, 4) != expected[metric_id]
            probe = compile_on_fixture(draft_obj, ask_to_request(draft, metric_id, reading.probe))
            differs |= probe is None or round(probe, 4) != reading.probe_expected
        except Exception:  # noqa: BLE001 - a request the draft can't express is a difference
            differs = True
        if differs:
            assert metric.get("flags"), f"{metric_id} differs from the oracle but has no flag"


def test_build_refuses_stale_corrections(tmp_path):
    from semantic_mcp import build

    layer_data()
    missing = tmp_path / "missing_target.yml"
    missing.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "corrections": [
                    {"target": "metrics.no_such_metric.unit", "set": "count", "reason": "test"}
                ],
            }
        )
    )
    unit = next(m["unit"] for m in layer_data()["metrics"] if m["id"] == "headcount")
    same = tmp_path / "same_value.yml"
    same.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "corrections": [
                    {"target": "metrics.headcount.unit", "set": unit, "reason": "test"}
                ],
            }
        )
    )
    for path in (missing, same):
        out = tmp_path / path.stem
        out.mkdir()
        code = build.main(["--config", str(CONFIG), "--corrections", str(path), "--out", str(out)])
        assert code == 1, path.name
    shutil.rmtree(tmp_path, ignore_errors=True)
