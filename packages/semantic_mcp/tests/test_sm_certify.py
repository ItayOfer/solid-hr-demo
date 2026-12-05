"""Unit tests for semantic_mcp.certify: the writing logic with temporary paths and injected
answers. Nothing here reads or writes the real semantic/certifications.yml."""

from __future__ import annotations

import datetime as dt
import io
import shutil
from pathlib import Path

import pytest
import yaml
from semantic_mcp import certify, layer

ROOT = Path(__file__).resolve().parents[3]
MINI = ROOT / "tests" / "semantic" / "fixtures" / "mini.semantic.yml"
TODAY = dt.date(2026, 12, 4)


@pytest.fixture
def paths(tmp_path):
    layer_path = tmp_path / "layer.yml"
    shutil.copy(MINI, layer_path)
    return layer_path, tmp_path / "semantic" / "certifications.yml"


def run(paths, answers, metric_id=None, by="Test Person"):
    layer_path, out = paths
    replies = iter(answers)
    shown: list[str] = []
    changed = certify.certify(
        layer_path,
        out,
        by=by,
        today=TODAY,
        ask=lambda prompt: next(replies),
        show=shown.append,
        metric_id=metric_id,
    )
    return changed, "\n".join(shown)


def written(out: Path) -> dict:
    return yaml.safe_load(out.read_text())["certifications"]


def test_yes_writes_by_on_and_hash(paths):
    changed, shown = run(paths, ["y"], metric_id="headcount")
    assert changed == 1
    entry = written(paths[1])["headcount"]
    assert entry == {
        "by": "Test Person",
        "on": TODAY,
        "hash": layer.metric_hash(layer.load(paths[0]), "headcount"),
    }
    assert "make semantic-build" in shown
    # The written file is the canonical text, and reads back the same.
    assert paths[1].read_text() == certify.certifications_text(
        certify.read_certifications(paths[1])
    )


def test_shows_the_metric_as_the_review_page_does(paths):
    _, shown = run(paths, ["n"], metric_id="voluntary_turnover_rate")
    for part in ("Definition:", "Computation:", "SQL: SELECT", "Expected:", "Flags:", "Status:"):
        assert part in shown, part
    assert not paths[1].exists()  # n on an uncertified metric changes nothing


def test_asks_again_until_y_n_or_q(paths):
    changed, _ = run(paths, ["maybe", "", "yikes", "nope", "Yes"], metric_id="headcount")
    assert changed == 1 and "headcount" in written(paths[1])
    changed, _ = run(paths, ["quit", " NO "], metric_id="headcount")
    assert changed == 1 and "headcount" not in written(paths[1])


def test_no_removes_a_certification(paths):
    run(paths, ["y"], metric_id="headcount")
    run(paths, ["y"], metric_id="transfers")
    changed, _ = run(paths, ["n"], metric_id="headcount")
    assert changed == 1 and set(written(paths[1])) == {"transfers"}


def test_without_metric_asks_only_what_isnt_certified(paths):
    loaded = layer.load(paths[0])
    count = len(loaded.metrics)
    run(paths, ["y"], metric_id="headcount")
    asked: list[str] = []
    replies = iter(["y"] * count)

    def ask(prompt):
        asked.append(prompt)
        return next(replies)

    certify.certify(paths[0], paths[1], by="T", today=TODAY, ask=ask, show=lambda _: None)
    assert len(asked) == count - 1
    assert not any("headcount" in p for p in asked)
    assert set(written(paths[1])) == {m.id for m in loaded.metrics}
    _, shown = run(paths, [])
    assert "already certified" in shown


def test_a_changed_metric_is_asked_again(paths):
    run(paths, ["y"], metric_id="headcount")
    entries = certify.read_certifications(paths[1])
    entries["headcount"]["hash"] = "sha256:old"
    certify.write_certifications(paths[1], entries)
    asked: list[str] = []
    certify.certify(
        paths[0],
        paths[1],
        by="T",
        today=TODAY,
        ask=lambda p: asked.append(p) or "n",
        show=lambda _: None,
    )
    assert any("headcount" in p for p in asked)
    assert "headcount" not in written(paths[1])  # n drops the stale certification


def test_q_stops_and_keeps_earlier_answers(paths):
    loaded = layer.load(paths[0])
    first = sorted(m.id for m in loaded.metrics)[0]
    changed, _ = run(paths, ["y", "q"])
    assert changed == 1 and set(written(paths[1])) == {first}


def test_refusals_write_nothing(paths):
    with pytest.raises(certify.CertifyError, match="unknown metric"):
        run(paths, ["y"], metric_id="no_such_metric")
    with pytest.raises(certify.CertifyError, match="user.name"):
        run(paths, ["y"], metric_id="headcount", by=" ")
    with pytest.raises(certify.CertifyError, match="can't load"):
        certify.certify(
            paths[0].with_name("missing.yml"),
            paths[1],
            by="T",
            today=TODAY,
            ask=lambda p: "y",
            show=lambda _: None,
        )
    assert not paths[1].exists()


def test_reads_a_bare_on_key_and_rejects_a_bad_file(tmp_path):
    path = tmp_path / "certifications.yml"
    path.write_text("version: 1\ncertifications:\n  headcount: {by: A, on: 2026-12-04, hash: x}\n")
    assert certify.read_certifications(path)["headcount"]["on"] == dt.date(2026, 12, 4)
    path.write_text("version: 2\n")
    with pytest.raises(certify.CertifyError):
        certify.read_certifications(path)


def test_empty_file_text_is_valid():
    data = yaml.safe_load(certify.certifications_text({}))
    assert data == {"version": 1, "certifications": {}}


def test_main_refuses_without_a_terminal(paths, monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("y\n"))
    code = certify.main(
        ["--layer", str(paths[0]), "--certifications", str(paths[1]), "--metric", "headcount"]
    )
    assert code == 1
    assert "terminal" in capsys.readouterr().err
    assert not paths[1].exists()
