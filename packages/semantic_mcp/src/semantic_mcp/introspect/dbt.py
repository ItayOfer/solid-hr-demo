"""`semantic-mcp introspect dbt`: the dbt manifest (after `dbt parse`) as a small, clean input.

For each model: its name, description, materialization, the models and sources it is built from
(lineage), its columns with their descriptions and generic tests, and its model-level generic
tests. Then the singular tests and the models each reads. Relationship tests name the model and
field they point to.

It writes `inputs/dbt.json`, sorted, with no paths, profile, target, ids, checksums or timestamps.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

REF = re.compile(r"""ref\(\s*['"]([^'"]+)['"]\s*\)""")
SOURCE = re.compile(r"""source\(\s*['"]([^'"]+)['"]\s*,\s*['"]([^'"]+)['"]\s*\)""")


def _target(text: Any) -> str | None:
    """`ref('mart_dim_site')` → `mart_dim_site`; `source('raw', 't')` → `raw.t`."""
    if not isinstance(text, str):
        return None
    if found := REF.search(text):
        return found.group(1)
    if found := SOURCE.search(text):
        return f"{found.group(1)}.{found.group(2)}"
    return text


def _test(metadata: dict[str, Any]) -> dict[str, Any]:
    """A generic test as `{name, …its arguments}`, without the model it is attached to."""
    kwargs = dict(metadata.get("kwargs") or {})
    kwargs.update(kwargs.pop("arguments", None) or {})
    out: dict[str, Any] = {"name": metadata["name"]}
    for key, value in sorted(kwargs.items()):
        if key in ("model", "column_name"):
            continue
        out[key] = _target(value) if key == "to" else value
    return out


def _sort_tests(tests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(tests, key=lambda t: json.dumps(t, sort_keys=True))


def read_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    nodes = manifest.get("nodes") or {}
    sources = manifest.get("sources") or {}
    names = {key: node["name"] for key, node in nodes.items()}
    names.update({key: f"{s['source_name']}.{s['name']}" for key, s in sources.items()})

    models: dict[str, dict[str, Any]] = {}
    for key, node in nodes.items():
        if node.get("resource_type") != "model":
            continue
        parents = (node.get("depends_on") or {}).get("nodes") or []
        models[key] = {
            "name": node["name"],
            "description": node.get("description") or "",
            "materialized": (node.get("config") or {}).get("materialized"),
            "depends_on": sorted(names[p] for p in parents if p.startswith("model.")),
            "sources": sorted(names[p] for p in parents if p.startswith("source.")),
            "columns": [
                {"name": name, "description": column.get("description") or "", "tests": []}
                for name, column in (node.get("columns") or {}).items()
            ],
            "tests": [],
        }

    singular = []
    for node in nodes.values():
        if node.get("resource_type") != "test":
            continue
        metadata = node.get("test_metadata")
        parents = (node.get("depends_on") or {}).get("nodes") or []
        if not metadata:
            singular.append(
                {"name": node["name"], "reads": sorted(names[p] for p in parents if p in names)}
            )
            continue
        model = models.get(node.get("attached_node") or "")
        if model is None:
            continue
        test = _test(metadata)
        column_name = node.get("column_name") or (metadata.get("kwargs") or {}).get("column_name")
        column = next((c for c in model["columns"] if c["name"] == column_name), None)
        if node.get("column_name") and column is not None:
            column["tests"].append(test)
        else:
            if column_name:
                test["column_name"] = column_name
            model["tests"].append(test)

    for model in models.values():
        model["tests"] = _sort_tests(model["tests"])
        for column in model["columns"]:
            column["tests"] = _sort_tests(column["tests"])
    return {
        "version": 1,
        "models": sorted(models.values(), key=lambda m: m["name"]),
        "singular_tests": sorted(singular, key=lambda t: t["name"]),
    }


def run(config: Any, manifest_path: Path | None, out: Path | None) -> int:
    from semantic_mcp.introspect import write_json

    path = manifest_path or config.path("inputs", "dbt_manifest")
    try:
        manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(
            f"introspect dbt: can't read the manifest {config.shown(path)} "
            f"({type(error).__name__}); run `make dbt ARGS=parse` first",
            file=sys.stderr,
        )
        return 1
    data = read_manifest(manifest)
    target = out or config.path("inputs", "dbt")
    write_json(target, data)
    print(f"introspect dbt: {len(data['models'])} models -> {config.shown(target)}")
    return 0
