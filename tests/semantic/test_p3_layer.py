"""P3-T2 acceptance: the layer format, its validator and its certification hash
(docs/phases/P3.md; the format: semantic/README.md). No Snowflake, Tableau or LLM.

The contract:
- `semantic_mcp.layer.load(path)` returns a layer, or raises `semantic_mcp.layer.LayerError` when
  the file doesn't have the format's structure. Its message names the offending item by its id or
  name (the metric, dimension, table, column or value), not only its position in the file.
- `validate(layer)` returns a list of problems: sentences naming the offending item the same way;
  empty when the layer is sound. It checks every table and column a metric, filter, dimension or
  join names (parsing expressions with sqlglot).
- `dump(layer)` returns the canonical text; `metric_hash(layer, id)` returns "sha256:<hex>";
  `certified_metrics(layer)` returns the ids of the metrics whose stored hash matches, sorted.
"""

from __future__ import annotations

import copy

import pytest
import yaml
from oracle import MINI_LAYER, load_yaml

pytestmark = pytest.mark.xfail(strict=True)


def write(tmp_path, data, name="layer.yml"):
    path = tmp_path / name
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    return path


def problems_of(path) -> list[str]:
    from semantic_mcp import layer

    try:
        loaded = layer.load(path)
    except layer.LayerError as exc:
        return [str(exc)]
    return [str(p) for p in layer.validate(loaded)]


def metric(data, metric_id):
    return next(m for m in data["metrics"] if m["id"] == metric_id)


def dimension(data, dimension_id):
    return next(d for d in data["dimensions"] if d["id"] == dimension_id)


def test_mini_layer_validates():
    from semantic_mcp import layer

    loaded = layer.load(MINI_LAYER)
    assert layer.validate(loaded) == []


def test_validator_finds_broken_layers(tmp_path):
    base = load_yaml(MINI_LAYER)
    breaks = {}

    d = copy.deepcopy(base)
    metric(d, "overtime_hours")["table"] = "mart_nope"
    breaks["mart_nope"] = d

    d = copy.deepcopy(base)
    metric(d, "overtime_hours")["expression"] = "sum(no_such_column)"
    breaks["no_such_column"] = d

    d = copy.deepcopy(base)
    metric(d, "overtime_hours")["dimensions"].append("no_such_dimension")
    breaks["no_such_dimension"] = d

    d = copy.deepcopy(base)
    metric(d, "transfers")["dimensions"].append("manager")  # manager has no path on events
    breaks["manager"] = d

    d = copy.deepcopy(base)
    d["metrics"].append(copy.deepcopy(metric(d, "headcount")))
    breaks["headcount"] = d

    d = copy.deepcopy(base)
    del metric(d, "budget_used_rate")["denominator"]
    breaks["budget_used_rate"] = d

    d = copy.deepcopy(base)
    snap = metric(d, "avg_span_of_control")
    snap["time"] = None
    breaks["avg_span_of_control"] = d

    d = copy.deepcopy(base)
    metric(d, "absence_rate_weekly")["per"]["entity"] = "no_such_entity"
    breaks["no_such_entity"] = d

    d = copy.deepcopy(base)
    d["joins"].append({"from": "mart_fct_employee_month.site_id", "to": "mart_dim_site.site_name"})
    breaks["site_name"] = d

    d = copy.deepcopy(base)
    d["tables"][0]["columns"][1]["privacy"] = "secret"
    breaks["secret"] = d

    d = copy.deepcopy(base)
    d["dimensions"].append(
        {
            "id": "pay_change",
            "name": "Pay change",
            "description": "A pay column used as a dimension.",
            "synonyms": ["raise"],
            "kind": "number",
            "via": {"mart_fct_lifecycle_event": {"column": "pay_change_pct"}},
        }
    )
    breaks["pay_change_pct"] = d

    # A core twin of the employee-month mart: same columns, joins and paths, but not queryable.
    d = copy.deepcopy(base)
    month = next(t for t in d["tables"] if t["name"] == "mart_fct_employee_month")
    twin = copy.deepcopy(month)
    twin["name"], twin["layer"] = "core_employee_month_twin", "core"
    twin.pop("built_from", None)
    twin["feeds"] = []
    d["tables"].append(twin)
    for dim in d["dimensions"]:
        if "mart_fct_employee_month" in dim["via"]:
            dim["via"]["core_employee_month_twin"] = dict(dim["via"]["mart_fct_employee_month"])
    for join in list(d["joins"]):
        if join["from"].startswith("mart_fct_employee_month."):
            column = join["from"].split(".", 1)[1]
            d["joins"].append({"from": f"core_employee_month_twin.{column}", "to": join["to"]})
    metric(d, "overtime_hours")["table"] = "core_employee_month_twin"
    breaks["core_employee_month_twin"] = d

    assert len(breaks) == 12
    for i, (name, data) in enumerate(breaks.items()):
        problems = problems_of(write(tmp_path, data, f"broken_{i}.yml"))
        assert problems, f"break {name}: no problem reported"
        assert any(name in p for p in problems), f"break {name}: {problems}"


def test_metric_hash_is_stable(tmp_path):
    from semantic_mcp import layer

    base = load_yaml(MINI_LAYER)
    first = layer.load(MINI_LAYER)
    again = layer.load(write(tmp_path, base, "again.yml"))
    reordered = copy.deepcopy(base)
    reordered["metrics"] = list(reversed(reordered["metrics"]))
    index = next(
        i for i, m in enumerate(reordered["metrics"]) if m["id"] == "voluntary_turnover_rate"
    )
    reordered["metrics"][index] = dict(reversed(list(reordered["metrics"][index].items())))
    m = reordered["metrics"][index]
    m["description"] = "Reworded for the agent."
    m["synonyms"] = ["attrition", "quit rate", "resignations"]
    m["name"] = "Voluntary turnover (monthly)"
    changed_words = layer.load(write(tmp_path, reordered, "reworded.yml"))
    for metric_id in ("voluntary_turnover_rate", "headcount", "absence_rate_weekly"):
        h = layer.metric_hash(first, metric_id)
        assert h.startswith("sha256:")
        assert layer.metric_hash(again, metric_id) == h
        assert layer.metric_hash(changed_words, metric_id) == h


def test_metric_hash_changes_with_computation(tmp_path):
    from semantic_mcp import layer

    base = load_yaml(MINI_LAYER)
    before = layer.metric_hash(layer.load(MINI_LAYER), "voluntary_turnover_rate")
    changes = {}

    d = copy.deepcopy(base)
    metric(d, "voluntary_turnover_rate")["numerator"] = (
        "sum(case when is_exited_this_month then 1 else 0 end)"
    )
    changes["expression"] = d

    d = copy.deepcopy(base)
    metric(d, "voluntary_turnover_rate")["filters"] = ["pay_basis = 'hourly'"]
    changes["filter"] = d

    d = copy.deepcopy(base)
    metric(d, "voluntary_turnover_rate")["unit"] = "count"
    changes["unit"] = d

    d = copy.deepcopy(base)
    metric(d, "voluntary_turnover_rate")["snapshot"] = "last_period"
    changes["snapshot"] = d

    # Another table with the same columns and paths, so the changed layer is still sound.
    d = copy.deepcopy(base)
    month = next(t for t in d["tables"] if t["name"] == "mart_fct_employee_month")
    twin = copy.deepcopy(month)
    twin["name"] = "mart_fct_employee_month_twin"
    d["tables"].append(twin)
    for dim in d["dimensions"]:
        if "mart_fct_employee_month" in dim["via"]:
            dim["via"]["mart_fct_employee_month_twin"] = dict(dim["via"]["mart_fct_employee_month"])
    for join in list(d["joins"]):
        if join["from"].startswith("mart_fct_employee_month."):
            d["joins"].append(
                {"from": join["from"].replace("month.", "month_twin."), "to": join["to"]}
            )
    metric(d, "voluntary_turnover_rate")["table"] = "mart_fct_employee_month_twin"
    changes["table"] = d

    # Another date column on the same table.
    d = copy.deepcopy(base)
    month = next(t for t in d["tables"] if t["name"] == "mart_fct_employee_month")
    month["columns"].append(
        {
            "name": "period_start_date",
            "type": "DATE",
            "description": "Another date.",
            "privacy": "none",
        }
    )
    metric(d, "voluntary_turnover_rate")["time"]["column"] = "period_start_date"
    changes["time column"] = d

    d = copy.deepcopy(base)
    dimension(d, "site")["via"]["mart_fct_employee_month"] = {"column": "department_id"}
    changes["dimension path"] = d

    d = copy.deepcopy(base)
    for table in d["tables"]:
        if table["name"] == "mart_fct_employee_month":
            for column in table["columns"]:
                if column["name"] == "is_voluntary_exit":
                    column["privacy"] = "personal"
    changes["column privacy"] = d

    d = copy.deepcopy(base)
    d["warehouse"]["calendar"]["week_start"] = "month_start_date"
    changes["calendar"] = d

    d = copy.deepcopy(base)
    d["privacy"]["min_group_size"] = 10
    changes["minimum group size"] = d

    for i, (what, data) in enumerate(changes.items()):
        after = layer.metric_hash(
            layer.load(write(tmp_path, data, f"change_{i}.yml")), "voluntary_turnover_rate"
        )
        assert after != before, f"changing the {what} kept the hash"


def test_certified_requires_matching_hash(tmp_path):
    from semantic_mcp import layer

    base = load_yaml(MINI_LAYER)
    loaded = layer.load(MINI_LAYER)
    assert layer.certified_metrics(loaded) == []
    data = copy.deepcopy(base)
    good = layer.metric_hash(loaded, "headcount")
    metric(data, "headcount")["certified"] = {"by": "Itay Ofer", "on": "2026-12-04", "hash": good}
    metric(data, "overtime_hours")["certified"] = {
        "by": "Itay Ofer",
        "on": "2026-12-04",
        "hash": "sha256:stale",
    }
    certified = layer.load(write(tmp_path, data, "certified.yml"))
    assert layer.certified_metrics(certified) == ["headcount"]
    # A computation change after certification drops it.
    metric(data, "headcount")["filters"] = []
    changed = layer.load(write(tmp_path, data, "changed.yml"))
    assert layer.certified_metrics(changed) == []


def test_layer_round_trip(tmp_path):
    from semantic_mcp import layer

    text = layer.dump(layer.load(MINI_LAYER))
    assert isinstance(text, str) and text.endswith("\n")
    path = tmp_path / "round.yml"
    path.write_text(text)
    again = layer.dump(layer.load(path))
    assert again == text
    assert layer.dump(layer.load(path)) == again
