"""Unit tests for hr_datagen.erd on a tiny spec (the real spec is checked in tests/spec/)."""

import re
from pathlib import Path

import pytest
import yaml
from hr_datagen.erd import _mermaid_type, find_root, main, render

TINY = """
version: 1
requirements: {}
subject_areas:
  - {id: beta, title: Beta plans, description: "Plans | with a pipe."}
  - {id: alpha, title: Alpha things, description: "Things and their months."}
sources:
  - {name: hr_things, system: hr, file: hr_things.csv, comment: "Things.", grain: one row per thing,
     primary_key: [thing_id], columns: [{name: thing_id, type: INTEGER, comment: "Id."}]}
  - {name: finance_plans, system: finance, file: finance_plans.csv, comment: "Plans.",
     grain: one row per plan, primary_key: [plan_id],
     columns: [{name: plan_id, type: INTEGER, comment: "Id."}],
     flags: [{name: is_odd, comment: "Odd.", rule: "plan_id is odd"}]}
tables:
  - name: core_things
    layer: core
    subject_area: alpha
    comment: "Things | with a pipe."
    grain: one row per thing
    primary_key: [thing_id]
    history: none
    built_from: [stg_hr_things]
    columns:
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Id."}
      - {name: price_usd, type: "NUMBER(12,2)", comment: "Price."}
      - {name: parent_thing_id, type: INTEGER, comment: "Parent.",
         references: core_things.thing_id, label: "is the parent of"}
  - name: core_thing_months
    layer: core
    subject_area: alpha
    comment: "Things per month."
    grain: one row per thing per month
    primary_key: [thing_id, month_start_date]
    history: none
    built_from: [stg_hr_things]
    columns:
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Id.",
         references: core_things.thing_id, label: "is counted in"}
      - {name: month_start_date, type: DATE, nullable: false, comment: "Month."}
  - name: core_plans
    layer: core
    subject_area: beta
    comment: "Plans."
    grain: one row per plan
    primary_key: [plan_id]
    history: none
    built_from: [stg_finance_plans]
    columns:
      - {name: plan_id, type: INTEGER, nullable: false, comment: "Id."}
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Thing.",
         references: core_things.thing_id, label: "is planned in"}
  - name: core_lonely
    layer: core
    subject_area: gamma
    comment: "Joins nothing."
    grain: one row per lonely thing
    primary_key: [lonely_id]
    history: none
    built_from: [stg_finance_plans]
    columns:
      - {name: lonely_id, type: INTEGER, nullable: false, comment: "Id."}
  - name: mart_dim_thing
    layer: mart
    comment: "Things for analysis."
    grain: one row per thing
    primary_key: [thing_id]
    built_from: [core_things]
    columns:
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Id."}
  - name: mart_dim_month
    layer: mart
    comment: "Months."
    grain: one row per month
    primary_key: [month_start_date]
    built_from: [core_lonely]
    columns:
      - {name: month_start_date, type: DATE, nullable: false, comment: "Month."}
  - name: mart_dim_unused
    layer: mart
    comment: "No fact joins it."
    grain: one row per unused thing
    primary_key: [unused_id]
    built_from: [core_plans]
    columns:
      - {name: unused_id, type: INTEGER, nullable: false, comment: "Id."}
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Thing.",
         references: mart_dim_thing.thing_id, label: "owns"}
      - {name: month_start_date, type: DATE, comment: "Month, if any.",
         references: mart_dim_month.month_start_date, label: "dates"}
  - name: mart_fct_thing_month
    layer: mart
    comment: "Things per month."
    grain: one row per thing per month
    primary_key: [thing_id, month_start_date]
    built_from: [core_thing_months, mart_dim_thing, mart_dim_month]
    columns:
      - {name: thing_id, type: INTEGER, nullable: false, comment: "Thing.",
         references: mart_dim_thing.thing_id, label: "is the thing of"}
      - {name: month_start_date, type: DATE, nullable: false, comment: "Month.",
         references: mart_dim_month.month_start_date}
"""


def write_spec(tmp_path: Path) -> Path:
    spec = tmp_path / "schema.yml"
    spec.write_text(TINY, encoding="utf-8")
    return spec


def mermaid_blocks(rendered: str) -> list[str]:
    return re.findall(r"```mermaid\n(.*?)```", rendered, re.S)


def section(rendered: str, heading: str) -> str:
    """The text from a heading line to the next heading of the same or a higher level."""
    level = heading.split(" ")[0]
    start = rendered.index(f"\n{heading}\n")
    rest = rendered[start + 1 :]
    following = re.search(rf"\n#{{1,{len(level)}}} ", rest)
    return rest[: following.start()] if following else rest


@pytest.fixture
def rendered(tmp_path: Path) -> str:
    return render(write_spec(tmp_path))


def test_render_is_deterministic(tmp_path: Path) -> None:
    assert render(write_spec(tmp_path)) == render(write_spec(tmp_path))


def test_legend_explains_the_notation(rendered: str) -> None:
    legend = section(rendered, "## How to read this page")
    for symbol in (
        "`||` exactly one",
        "zero or one",
        "zero or many",
        "one or many",
        "`PK`",
        "`FK`",
    ):
        assert symbol in legend
    assert "`raw_`" in legend and "`mart_`" in legend


def test_layers_flowchart_counts_from_the_spec(rendered: str) -> None:
    flow = mermaid_blocks(rendered)[0]
    assert flow.startswith("flowchart LR\n")
    assert 'sys_hr["HR system<br/>1 file"]' in flow
    assert 'sys_finance["Finance system<br/>1 file"]' in flow
    assert 'raw["raw_ tables: 2<br/>' in flow
    assert 'core["core_ tables: 4<br/>' in flow
    assert 'marts["mart_ tables: 4<br/>1 facts, 3 dimensions"]' in flow
    assert "sys_hr --> raw" in flow and "core --> marts" in flow


def test_diagram_count_is_areas_and_stars(rendered: str) -> None:
    # 3 subject areas (beta, alpha, and gamma, which the list lacks), 1 star for the one fact.
    assert len(re.findall(r"^erDiagram$", rendered, re.M)) == 4
    # The layers and the subject-area map.
    assert len(re.findall(r"^flowchart LR$", rendered, re.M)) == 2


def test_area_map_nodes_edges_and_labels(rendered: str) -> None:
    area_map = mermaid_blocks(section(rendered, "## Core subject areas"))[0]
    assert area_map.startswith("flowchart LR\n")
    nodes = [line for line in area_map.split("\n") if line.startswith("    area_") and "[" in line]
    assert nodes == [
        '    area_beta["Beta plans<br/>core_plans"]',
        '    area_alpha["Alpha things<br/>core_things<br/>core_thing_months"]',
        '    area_gamma["gamma<br/>core_lonely"]',
    ]
    # One edge per pair of areas, from the referencing area to the referenced one.
    edges = [line for line in area_map.split("\n") if "-->" in line]
    assert edges == ['    area_beta -->|"via core_things"| area_alpha']
    assert "<b>" not in area_map
    text = section(rendered, "## Core subject areas")
    assert "- **Beta plans** (`beta`): Plans \\| with a pipe." in text
    assert "| `core_lonely` | gamma | one row per lonely thing |" in text


def test_areas_follow_the_spec_order(rendered: str) -> None:
    beta = rendered.index("\n### Beta plans\n")
    alpha = rendered.index("\n### Alpha things\n")
    gamma = rendered.index("\n### gamma\n")
    assert beta < alpha < gamma
    assert "## Core model overview" not in rendered


def test_area_shows_its_columns_and_borrows_keys_only(rendered: str) -> None:
    beta = mermaid_blocks(section(rendered, "### Beta plans"))[0]
    assert "        INTEGER thing_id FK" in beta  # core_plans, all columns
    assert "    core_things {\n        INTEGER thing_id PK\n    }" in beta  # borrowed: key only
    assert '    core_things ||--o{ core_plans : "is planned in"' in beta
    alpha = mermaid_blocks(section(rendered, "### Alpha things"))[0]
    assert "        NUMBER price_usd" in alpha  # every column, type without its size
    assert "        INTEGER thing_id PK, FK" in alpha  # combined marker
    assert '    core_things ||--o{ core_thing_months : "is counted in"' in alpha
    assert '    core_things |o--o{ core_things : "is the parent of"' in alpha
    assert "`core_lonely` joins no other table; it feeds `mart_dim_month`." in rendered


def test_bus_matrix_marks_the_joins(rendered: str) -> None:
    matrix = section(rendered, "### Bus matrix")
    assert "| Fact | Grain | `thing` | `month` | `unused` |" in matrix
    assert "| `mart_fct_thing_month` | one row per thing per month | ✓ | ✓ |  |" in matrix
    assert "`mart_dim_unused` is joined by no fact; it joins `mart_dim_thing` and" in matrix
    joins = section(rendered, "### Joins between dimensions")
    assert "| Dimension | Column | Points at | Parent end | Reads |" in joins
    assert (
        "| `mart_dim_unused` | `thing_id` | `mart_dim_thing` | exactly one "
        "| mart_dim_thing owns mart_dim_unused |"
    ) in joins
    assert (
        "| `mart_dim_unused` | `month_start_date` | `mart_dim_month` | zero or one "
        "| mart_dim_month dates mart_dim_unused |"
    ) in joins


def test_one_star_per_fact_with_keys_and_roles(rendered: str) -> None:
    star = mermaid_blocks(section(rendered, "### Star: `mart_fct_thing_month`"))[0]
    assert "        INTEGER thing_id PK, FK" in star
    assert "    mart_dim_thing {\n        INTEGER thing_id PK\n    }" in star
    assert '    mart_dim_thing ||--o{ mart_fct_thing_month : "is the thing of"' in star
    # Half the dimensions sit below the fact: that join is written child first.
    assert "    mart_fct_thing_month }o--|| mart_dim_month :" in star


def test_label_falls_back_to_the_column_name(rendered: str) -> None:
    assert 'mart_dim_month : "month_start_date"' in rendered


def test_raw_and_staging_and_column_reference(rendered: str) -> None:
    raw = section(rendered, "## Raw and staging: one pair per source file")
    assert "| `finance_plans` | finance | `finance_plans.csv` | `raw_finance_plans` |" in raw
    assert "`is_odd`" in raw
    assert "| `price_usd` | NUMBER(12,2) |" in rendered
    assert "Things \\| with a pipe." in rendered


def test_mermaid_types_drop_parentheses() -> None:
    assert _mermaid_type("NUMBER(12,2)") == "NUMBER"
    assert _mermaid_type("VARCHAR(3)") == "VARCHAR"
    assert _mermaid_type("TIMESTAMP_NTZ") == "TIMESTAMP_NTZ"


def test_real_spec_labels_every_key_and_areas_every_core_table() -> None:
    root = find_root(Path(__file__).parent)
    assert root is not None
    spec = yaml.safe_load((root / "spec" / "schema.yml").read_text(encoding="utf-8"))
    missing = [
        f"{t['name']}.{c['name']}"
        for t in [*spec["sources"], *spec["tables"]]
        for c in t["columns"]
        if c.get("references") and not c.get("label")
    ]
    assert not missing, f"foreign keys without a label: {missing}"
    ids = [a["id"] for a in spec["subject_areas"]]
    assert ids == ["leave", "attendance", "people", "organization"]  # the map's no-crossing order
    assert all(a.get("title") and a.get("description") for a in spec["subject_areas"])
    areas = set(ids)
    wrong = [
        t["name"]
        for t in spec["tables"]
        if t["layer"] == "core" and t.get("subject_area") not in areas
    ]
    assert not wrong, f"core tables without a known subject_area: {wrong}"


def test_main_writes_and_checks(tmp_path: Path) -> None:
    spec, out = write_spec(tmp_path), tmp_path / "docs" / "erd.md"
    assert main(["--check", "--spec", str(spec), "--out", str(out)]) == 1  # missing file
    assert main(["--spec", str(spec), "--out", str(out)]) == 0
    assert main(["--check", "--spec", str(spec), "--out", str(out)]) == 0
    out.write_text(out.read_text(encoding="utf-8") + "drift\n", encoding="utf-8")
    assert main(["--check", "--spec", str(spec), "--out", str(out)]) == 1


def test_defaults_resolve_from_the_repository_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "spec").mkdir()
    (tmp_path / "spec" / "schema.yml").write_text(TINY, encoding="utf-8")
    deeper = tmp_path / "packages" / "somewhere"
    deeper.mkdir(parents=True)
    monkeypatch.chdir(deeper)
    assert main([]) == 0
    written = (tmp_path / "docs" / "erd.md").read_text(encoding="utf-8")
    assert written == render(tmp_path / "spec" / "schema.yml")
    assert main(["--check"]) == 0


def test_no_spec_found_returns_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["--check"]) == 2
    error = capsys.readouterr().err
    assert error.startswith("error: no spec/schema.yml") and error.count("\n") == 1
    assert main(["--spec", str(tmp_path / "missing.yml"), "--out", str(tmp_path / "x.md")]) == 2
