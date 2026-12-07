"""P6-T4 acceptance: only the two dashboards are published views (#113, A2.3; docs/phases/P6.md).

Fakes only: the parsed workbook comes from `model_from` in test_p4_tools.py, built from the real
`tableau/workbook.yml`; `make tableau-check` (T4.2) runs the same check on the published workbook.
"""

from __future__ import annotations

import copy

import pytest
from test_p4_tools import failing, inputs


def hidden_model():
    """A perfect build after T4: every worksheet in the workbook, only the dashboards as views."""
    model, spec, glossary, palette = inputs()
    model = copy.deepcopy(model)
    model["workbook"]["views"] = [d["name"] for d in spec["workbook"]["dashboards"]]
    return model, spec, glossary, palette


def test_spec_unpublishes_every_worksheet():
    _, spec, _, _ = inputs()
    book = spec["workbook"]
    sketches = {d["sketch"] for d in book["dashboards"]}
    assert len(book["worksheets"]) == 17
    for sheet in book["worksheets"]:
        assert sheet.get("published") is False, sheet["name"]
        assert set(sheet["dashboards"]) & sketches, f"{sheet['name']} sits on no dashboard"
    for board in book["dashboards"]:
        assert "published" not in board, board["name"]


def test_check_accepts_only_the_dashboards_as_views():
    assert failing(*hidden_model()) == []


def test_check_refuses_a_published_hidden_worksheet():
    model, spec, glossary, palette = hidden_model()
    assert failing(model, spec, glossary, palette) == []  # the hidden build passes first
    model["workbook"]["views"].append(spec["workbook"]["worksheets"][0]["name"])
    assert "worksheets" in failing(model, spec, glossary, palette)


def test_check_refuses_another_view():
    model, spec, glossary, palette = hidden_model()
    assert failing(model, spec, glossary, palette) == []  # the hidden build passes first
    model["workbook"]["views"].append("Sheet 1")
    assert "worksheets" in failing(model, spec, glossary, palette)


def test_check_refuses_a_dashboard_that_is_not_a_view():
    model, spec, glossary, palette = hidden_model()
    assert failing(model, spec, glossary, palette) == []  # the hidden build passes first
    model["workbook"]["views"].remove(spec["workbook"]["dashboards"][0]["name"])
    assert "worksheets" in failing(model, spec, glossary, palette)


def test_check_refuses_a_missing_worksheet():
    model, spec, glossary, palette = hidden_model()
    assert failing(model, spec, glossary, palette) == []  # the hidden build passes first
    model["workbook"]["worksheets"].pop()
    assert "worksheets" in failing(model, spec, glossary, palette)


def test_hidden_stops_without_signing_in(monkeypatch, capsys):
    from tab import hidden, settings

    calls = []

    def record(*args, **kwargs):  # a broad except in main() can't hide a call
        calls.append(args)
        raise RuntimeError("tab.hidden must not sign in to Tableau")

    monkeypatch.setattr(settings, "connect", record)
    monkeypatch.setattr(settings, "read_settings", record)
    assert hidden.main() == 1
    assert calls == []
    assert "hidden since P6-T4" in capsys.readouterr().out


@pytest.mark.parametrize(
    "sheets",
    [[{"name": "a", "published": False}, {"name": "b"}], [{"name": "a"}], []],
    ids=["one-published", "no-flag", "no-worksheets"],
)
def test_hidden_lets_a_published_workbook_run(sheets, tmp_path, monkeypatch, capsys):
    import yaml
    from tab import hidden

    path = tmp_path / "workbook.yml"
    path.write_text(yaml.safe_dump({"workbook": {"worksheets": sheets}}))
    monkeypatch.setattr(hidden, "WORKBOOK", path)
    assert hidden.main() == 0
    assert capsys.readouterr().out == ""
