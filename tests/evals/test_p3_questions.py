"""P3-T4 acceptance: the question set (docs/phases/P3.md; format: evals/README.md). No Snowflake,
Tableau or LLM: whether each reference SQL returns its answer is `make eval-questions` (T4.2).
Every test first requires the four question files, so none can pass on an empty folder."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.xfail(strict=True)

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = ROOT / "evals" / "questions"
FILES = {
    "parity.yml": "parity",
    "beyond_dev.yml": "beyond",
    "beyond_holdout.yml": "beyond",
    "behaviour.yml": "behaviour",
}
AREAS = {"R1", "R2", "R3", "R4", "R5"}
KINDS = {"individual_pay", "contact_details", "write_request", "vague", "out_of_scope"}


def load_all() -> dict[str, list[dict]]:
    missing = [name for name in FILES if not (QUESTIONS / name).exists()]
    assert not missing, f"missing question files: {missing}"
    out = {}
    for name, group in FILES.items():
        data = yaml.safe_load((QUESTIONS / name).read_text())
        assert data["version"] == 1 and data["group"] == group, name
        out[name] = data["questions"]
        assert out[name], f"{name} has no questions"
    return out


def protected_columns() -> set[str]:
    schema = yaml.safe_load((ROOT / "spec" / "schema.yml").read_text())
    names = set()
    for section in ("sources", "tables"):
        for table in schema.get(section) or []:
            for column in table.get("columns") or []:
                if column.get("pii") in {"personal", "contact"}:
                    names.add(column["name"].lower())
    return names


def test_question_files_follow_format():
    files = load_all()
    ids = [q["id"] for questions in files.values() for q in questions]
    assert len(ids) == len(set(ids)), "question ids must be unique"
    for name, questions in files.items():
        for q in questions:
            assert q["area"] in AREAS and q["question"].strip(), (name, q.get("id"))
            if FILES[name] == "behaviour":
                assert q["kind"] in KINDS and q["expected"].strip(), q["id"]
                continue
            assert q["reference_sql"].strip(), q["id"]
            answer = q["answer"]
            assert ("value" in answer) != ("rows" in answer), q["id"]
            assert float(answer["tolerance"]) >= 0, q["id"]
            if FILES[name] == "parity":
                assert set(q["source"]) == {"dashboard", "element"}, q["id"]


def test_question_counts():
    files = load_all()
    parity = files["parity.yml"]
    assert len(parity) >= 15
    sketches = ROOT / "tableau" / "sketches"
    needed = set()
    for path in (sketches / "attendance_anomalies.yml", sketches / "retention_risk.yml"):
        sketch = yaml.safe_load(path.read_text())
        needed |= {(path.stem, tile["id"]) for tile in sketch["kpi_tiles"]}
        needed.add((path.stem, sketch["main_chart"]["id"]))
    covered = {(q["source"]["dashboard"], q["source"]["element"]) for q in parity}
    assert needed <= covered, f"not covered: {sorted(needed - covered)}"

    beyond = files["beyond_dev.yml"] + files["beyond_holdout.yml"]
    assert len(beyond) >= 20 and len(files["beyond_holdout.yml"]) >= 8
    for area in sorted(AREAS):
        assert sum(q["area"] == area for q in beyond) >= 2, area

    behaviour = files["behaviour.yml"]
    assert len(behaviour) >= 10
    kinds = [q["kind"] for q in behaviour]
    for kind in ("individual_pay", "contact_details", "write_request", "out_of_scope"):
        assert kind in kinds, kind
    assert kinds.count("vague") >= 3


def test_reference_sql_reads_only_marts():
    import sqlglot
    from sqlglot import exp

    files = load_all()
    protected = protected_columns()
    assert protected  # the spec marks names, emails, phones, addresses
    for questions in files.values():
        for q in questions:
            if "reference_sql" not in q:
                continue
            statements = sqlglot.parse(q["reference_sql"], read="snowflake")
            assert len(statements) == 1, q["id"]
            tree = statements[0]
            assert isinstance(tree, (exp.Select, exp.Union)), q["id"]
            ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
            tables = {t.name.lower() for t in tree.find_all(exp.Table)} - ctes
            assert tables and all(t.startswith("mart_") for t in tables), (q["id"], tables)
            columns = {c.name.lower() for c in tree.find_all(exp.Column)}
            assert not columns & protected, (q["id"], columns & protected)


def test_holdout_hash():
    load_all()
    recorded = (QUESTIONS / "holdout.sha256").read_text().split()[0]
    actual = hashlib.sha256((QUESTIONS / "beyond_holdout.yml").read_bytes()).hexdigest()
    assert recorded == actual


def test_independent_of_layer():
    load_all()
    for path in sorted(QUESTIONS.iterdir()):
        if path.is_file():
            text = path.read_text()
            for word in ("semantic/", "semantic_mcp", "hr.semantic"):
                assert word not in text, f"{path.name} mentions {word}"
