"""Unit tests for hr_datagen.erd on a tiny spec (the real spec is checked in tests/spec/)."""

from pathlib import Path

from hr_datagen.erd import main, render

TINY = """
version: 1
requirements: {}
sources:
  - {name: hr_things, system: hr, file: hr_things.csv, comment: "Things.", grain: one row per thing,
     primary_key: [thing_id], columns: [{name: thing_id, type: INTEGER, comment: "Id."}]}
tables:
  - name: core_things
    layer: core
    comment: "Things | with a pipe."
    grain: one row per thing
    primary_key: [thing_id]
    history: none
    built_from: [stg_hr_things]
    columns:
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Id."}
      - {name: price_usd, type: "NUMBER(12,2)", comment: "Price."}
      - {name: parent_thing_id, type: INTEGER, comment: "Parent.", references: core_things.thing_id}
  - name: core_thing_months
    layer: core
    comment: "Things per month."
    grain: one row per thing per month
    primary_key: [thing_id, month_start_date]
    history: none
    built_from: [stg_hr_things]
    columns:
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Id.",
         references: core_things.thing_id}
      - {name: month_start_date, type: DATE, nullable: false, comment: "Month."}
  - name: mart_dim_thing
    layer: mart
    comment: "Things for analysis."
    grain: one row per thing
    primary_key: [thing_id]
    built_from: [core_things]
    columns:
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Id."}
"""


def write_spec(tmp_path: Path) -> Path:
    spec = tmp_path / "schema.yml"
    spec.write_text(TINY, encoding="utf-8")
    return spec


def test_render_has_two_diagrams_with_keys_and_relationships(tmp_path: Path) -> None:
    rendered = render(write_spec(tmp_path))
    assert rendered.count("\nerDiagram\n") == 2
    assert "        INTEGER thing_id PK" in rendered
    assert "        INTEGER parent_thing_id FK" in rendered
    # A nullable foreign key points at an optional parent.
    assert '    core_things }o--o| core_things : "parent_thing_id"' in rendered
    # Mermaid types never carry parentheses or commas; the column list keeps the full type.
    assert "NUMBER price_usd" not in rendered  # not a key, so not in the diagram
    assert "| `price_usd` | NUMBER(12,2) |" in rendered
    assert "Things \\| with a pipe." in rendered
    assert rendered == render(write_spec(tmp_path))


def test_main_writes_and_checks(tmp_path: Path) -> None:
    spec, out = write_spec(tmp_path), tmp_path / "docs" / "erd.md"
    assert main(["--check", "--spec", str(spec), "--out", str(out)]) == 1  # missing file
    assert main(["--spec", str(spec), "--out", str(out)]) == 0
    assert main(["--check", "--spec", str(spec), "--out", str(out)]) == 0
    out.write_text(out.read_text(encoding="utf-8") + "drift\n", encoding="utf-8")
    assert main(["--check", "--spec", str(spec), "--out", str(out)]) == 1


def test_mermaid_types_drop_parentheses() -> None:
    from hr_datagen.erd import _mermaid_type

    assert _mermaid_type("NUMBER(12,2)") == "NUMBER"
    assert _mermaid_type("VARCHAR(3)") == "VARCHAR"
    assert _mermaid_type("TIMESTAMP_NTZ") == "TIMESTAMP_NTZ"


def test_required_foreign_key_and_combined_marker(tmp_path: Path) -> None:
    rendered = render(write_spec(tmp_path))
    # A non-nullable foreign key points at exactly one parent.
    assert '    core_thing_months }o--|| core_things : "thing_id"' in rendered
    # A key column that is also a foreign key carries both markers.
    assert "        INTEGER thing_id PK, FK" in rendered
    assert "        DATE month_start_date PK" in rendered


def test_defaults_resolve_from_the_repository_root(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "spec").mkdir()
    (tmp_path / "spec" / "schema.yml").write_text(TINY, encoding="utf-8")
    deeper = tmp_path / "packages" / "somewhere"
    deeper.mkdir(parents=True)
    monkeypatch.chdir(deeper)
    assert main([]) == 0
    written = (tmp_path / "docs" / "erd.md").read_text(encoding="utf-8")
    assert written == render(tmp_path / "spec" / "schema.yml")
    assert main(["--check"]) == 0


def test_no_spec_found_returns_2(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["--check"]) == 2
    error = capsys.readouterr().err
    assert error.startswith("error: no spec/schema.yml") and error.count("\n") == 1
    assert main(["--spec", str(tmp_path / "missing.yml"), "--out", str(tmp_path / "x.md")]) == 2
