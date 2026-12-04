"""P3-T8 acceptance: the certified layer equals the lead's reading of the glossary
(tests/semantic/oracle.py), and every glossary metric is certified (docs/phases/P3.md). No
Snowflake, Tableau or LLM. Both tests first require `semantic/certifications.yml` to name every
glossary metric, so neither can pass before Itay certifies, even if the draft already matches."""

from __future__ import annotations

import pytest
from oracle import (
    CERTIFICATIONS,
    GLOSSARY_ORACLE,
    LAYER,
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


def certifications() -> dict:
    assert CERTIFICATIONS.exists(), "semantic/certifications.yml does not exist yet"
    data = load_yaml(CERTIFICATIONS) or {}
    entries = data.get("certifications") or {}
    missing = sorted(set(glossary()) - set(entries))
    assert not missing, f"not certified yet: {missing}"
    return entries


def test_layer_matches_oracle():
    from semantic_mcp import compiler, layer

    certifications()
    data = load_yaml(LAYER)
    loaded = layer.load(LAYER)
    expected = {m: g["worked_example"]["expected"] for m, g in glossary().items()}
    metrics = {m["id"]: m for m in data["metrics"]}
    for metric_id, reading in GLOSSARY_ORACLE.items():
        metric = metrics[metric_id]
        assert resolve(data, metric["example"]["request"]) == resolve_ask(
            data, metric_id, reading.example
        ), metric_id
        example = value_of(
            *run(
                fixture_db(),
                compiler.compile(loaded, metric["example"]["request"], enforce_privacy=False),
            )
        )
        assert example is not None and round(example, 4) == expected[metric_id], (
            metric_id,
            example,
        )
        probe_request = ask_to_request(data, metric_id, reading.probe)
        probe = value_of(
            *run(fixture_db(), compiler.compile(loaded, probe_request, enforce_privacy=False))
        )
        assert probe is not None and round(probe, 4) == reading.probe_expected, (metric_id, probe)


def test_certifications_match_layer():
    from semantic_mcp import layer

    entries = certifications()
    loaded = layer.load(LAYER)
    certified = set(layer.certified_metrics(loaded))
    data = {m["id"]: m for m in load_yaml(LAYER)["metrics"]}
    for metric_id in glossary():
        assert metric_id in certified, metric_id
        stored = data[metric_id]["certified"]
        assert stored["by"] and stored["hash"] == entries[metric_id]["hash"], metric_id
        assert stored["hash"] == layer.metric_hash(loaded, metric_id), metric_id
