"""P3-T9 acceptance: the Tableau input (docs/phases/P3.md). No Snowflake, Tableau or LLM: these read
the committed `semantic/inputs/tableau.json` and the layer; `make semantic-tableau` (T9.2)
compares the views' numbers for real.

The contract: `tableau.json` has `dashboards: [{name, worksheets: [names]}]`,
`worksheets: [{name, fields, filters}]` and `calculated_fields: [{name, caption, formula,
glossary_id, used_by: [worksheet names]}]`, with no server, site, token, user or connection
details."""

from __future__ import annotations

import json

import pytest
from oracle import LAYER, ROOT, load_yaml

pytestmark = pytest.mark.xfail(strict=True)

TABLEAU = ROOT / "semantic" / "inputs" / "tableau.json"
FORBIDDEN_KEYS = {
    "account",
    "user",
    "username",
    "role",
    "warehouse",
    "host",
    "password",
    "token",
    "server",
    "site",
    "url",
    "connection",
}
FORBIDDEN_TEXT = ("snowflakecomputing", "tableau.com", "/Users/", "/home/")


def walk(value):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield key, None
            yield from walk(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from walk(inner)
    else:
        yield None, value


def load() -> dict:
    assert TABLEAU.exists(), "semantic/inputs/tableau.json does not exist yet"
    return json.loads(TABLEAU.read_text())


def test_tableau_input_committed_and_clean():
    data = load()
    assert len(data["dashboards"]) == 2
    assert data["calculated_fields"]
    for key, value in walk(data):
        if key is not None:
            assert key.lower() not in FORBIDDEN_KEYS, key
        if isinstance(value, str):
            for text in FORBIDDEN_TEXT:
                assert text not in value, text


def test_calculated_fields_mapped():
    data = load()
    on_dashboards = {w for d in data["dashboards"] for w in d["worksheets"]}
    used = [f for f in data["calculated_fields"] if set(f.get("used_by") or []) & on_dashboards]
    assert used
    layer = load_yaml(LAYER)
    mapped = set()
    for item in layer["metrics"] + layer["dimensions"]:
        mapped |= set((item.get("sources") or {}).get("tableau") or [])
        for flag in item.get("flags") or []:
            assert "tableau" not in flag.lower(), (item["id"], flag)
    unmapped = [
        f["caption"] for f in used if f["caption"] not in mapped and f["name"] not in mapped
    ]
    assert not unmapped, unmapped
