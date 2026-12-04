"""Unit tests for hr_datagen.dbt_yaml: dbt's YAML written from the spec."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from hr_datagen import dbt_yaml
from hr_datagen.spec import layer, load

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = load(ROOT / "spec" / "schema.yml")
TINY = {
    "sources": [
        {
            "name": "things",
            "file": "things.csv",
            "comment": "Things.",
            "primary_key": ["thing_id"],
            "columns": [
                {"name": "thing_id", "type": "INTEGER", "nullable": False, "comment": "Id."},
                {"name": "kind_id", "type": "VARCHAR", "comment": "Kind.",
                 "references": "kinds.kind_id"},
            ],
        }
    ],
    "tables": [
        {
            "name": "core_budgets",
            "layer": "core",
            "comment": "Budgets.",
            "primary_key": ["department_id", "month_start_date"],
            "columns": [
                {"name": "department_id", "type": "VARCHAR", "nullable": False, "comment": "D.",
                 "references": "core_departments.department_id"},
                {"name": "month_start_date", "type": "DATE", "nullable": False, "comment": "M."},
                {"name": "note", "type": "VARCHAR", "comment": "N."},
            ],
        }
    ],
}  # fmt: skip


def test_staging_columns_reference_staging_views() -> None:
    (entry,) = dbt_yaml.models_document(TINY, "stg")["models"]
    assert entry["name"] == "stg_things" and entry["description"] == "Things."
    thing_id, kind_id = entry["columns"]
    assert thing_id["data_tests"] == ["not_null", "unique"]
    assert kind_id["data_tests"] == [
        {"relationships": {"arguments": {"to": "ref('stg_kinds')", "field": "kind_id"}}}
    ]


def test_composite_key_gets_a_model_level_unique_test() -> None:
    (entry,) = dbt_yaml.models_document(TINY, "core")["models"]
    (test,) = entry["data_tests"]
    expression = test["unique"]["arguments"]["column_name"]
    assert "department_id" in expression and "month_start_date" in expression
    department, month, note = entry["columns"]
    assert department["data_tests"][0] == "not_null"
    assert (
        department["data_tests"][1]["relationships"]["arguments"]["to"] == "ref('core_departments')"
    )
    assert month["data_tests"] == ["not_null"]
    assert "data_tests" not in note


def test_sources_live_in_the_target_schema() -> None:
    (raw,) = dbt_yaml.sources_document(SCHEMA)["sources"]
    assert raw["name"] == "raw"
    assert raw["database"] == "{{ target.database }}"
    assert raw["schema"] == "{{ target.schema }}"
    assert [t["name"] for t in raw["tables"]] == list(layer(SCHEMA, "raw"))
    assert [c["name"] for c in raw["tables"][0]["columns"]][-3:] == [
        "source_file_name",
        "source_row_number",
        "loaded_at",
    ]


def test_render_is_deterministic_and_parses_back() -> None:
    first, second = dbt_yaml.render(SCHEMA), dbt_yaml.render(SCHEMA)
    assert first == second
    assert set(first) == {
        Path("pipeline/models/sources.yml"),
        Path("pipeline/models/staging/_staging.yml"),
        Path("pipeline/models/core/_core.yml"),
        Path("pipeline/models/marts/_marts.yml"),
    }
    core = yaml.safe_load(first[Path("pipeline/models/core/_core.yml")])
    assert [m["name"] for m in core["models"]] == list(layer(SCHEMA, "core"))
    marts = yaml.safe_load(first[Path("pipeline/models/marts/_marts.yml")])
    assert [m["name"] for m in marts["models"]] == list(layer(SCHEMA, "mart"))
    for text in first.values():
        assert text.startswith("# Generated from spec/schema.yml")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "spec").mkdir()
    shutil.copy(ROOT / "spec" / "schema.yml", tmp_path / "spec" / "schema.yml")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_write_then_check(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert dbt_yaml.main(["--check"]) == 1
    assert "stale" in capsys.readouterr().out
    assert not (repo / "pipeline").exists(), "--check writes nothing"
    assert dbt_yaml.main([]) == 0
    assert dbt_yaml.main(["--check"]) == 0
    core = repo / "pipeline/models/core/_core.yml"
    core.write_text(core.read_text() + "# edited\n")
    assert dbt_yaml.main(["--check"]) == 1
    assert "pipeline/models/core/_core.yml" in capsys.readouterr().out


def test_no_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert dbt_yaml.main(["--check"]) == 2


def test_mart_columns_reference_marts() -> None:
    marts = dbt_yaml.models_document(SCHEMA, "mart")["models"]
    month = next(m for m in marts if m["name"] == "mart_fct_employee_month")
    (unique,) = month["data_tests"]
    expression = unique["unique"]["arguments"]["column_name"]
    assert "employee_id" in expression and "month_start_date" in expression
    site = next(c for c in month["columns"] if c["name"] == "site_id")
    assert site["data_tests"] == [
        "not_null",
        {"relationships": {"arguments": {"to": "ref('mart_dim_site')", "field": "site_id"}}},
    ]
