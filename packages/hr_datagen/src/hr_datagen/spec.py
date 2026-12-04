"""Read the data model in spec/schema.yml and list every table the warehouse holds.

One derivation, shared by the spec tests, the generator, the loader, dbt's YAML and the gate
(docs/phases/P2.md): each source becomes raw_<name> (every column as text, plus the load
columns) and stg_<name> (the declared columns and types, plus the flags as booleans); the core
and mart tables are as declared (ADR-011).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

Table = dict[str, Any]

# Added to every raw_ table by rule (ADR-011): where each row came from and when it was loaded.
RAW_LOAD_COLUMNS: tuple[dict[str, str], ...] = (
    {"name": "source_file_name", "type": "VARCHAR", "comment": "File the row was loaded from."},
    {"name": "source_row_number", "type": "INTEGER", "comment": "Row number in that file."},
    {"name": "loaded_at", "type": "TIMESTAMP_NTZ", "comment": "When the row was loaded (UTC)."},
)


def load(path: Path) -> Any:
    """Parse one YAML file. A missing file raises FileNotFoundError."""
    with Path(path).open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def tables(schema: dict[str, Any]) -> dict[str, Table]:
    """Every table the warehouse will hold, by name, in spec order.

    Each source becomes raw_<name> (every column as text, plus the load columns) and stg_<name>
    (the declared columns and types, plus the flags as booleans); then the core and mart tables
    as declared. Each derived table carries "layer" (raw or stg) and "source" (the source's
    name). When two tables share a name, the later one wins: the spec tests check names.
    """
    result: dict[str, Table] = {}
    for source in schema.get("sources") or []:
        name = source.get("name")
        declared = [c for c in source.get("columns") or [] if isinstance(c, dict)]
        flags = [{"type": "BOOLEAN", **f} for f in source.get("flags") or [] if isinstance(f, dict)]
        shared = {
            "comment": source.get("comment"),
            "grain": source.get("grain"),
            "primary_key": source.get("primary_key"),
            "source": name,
        }
        result[f"raw_{name}"] = {
            **shared,
            "name": f"raw_{name}",
            "layer": "raw",
            "columns": [{**c, "type": "VARCHAR"} for c in declared] + list(RAW_LOAD_COLUMNS),
        }
        result[f"stg_{name}"] = {
            **shared,
            "name": f"stg_{name}",
            "layer": "stg",
            "columns": declared + flags,
        }
    for table in schema.get("tables") or []:
        result[table.get("name")] = table
    return result


def layer(schema: dict[str, Any], name: str) -> dict[str, Table]:
    """The tables of one layer (raw, stg, core or mart), by name, in spec order."""
    return {n: t for n, t in tables(schema).items() if t.get("layer") == name}
