"""`semantic-mcp introspect warehouse`: the warehouse's metadata and small facts about its data.

It reads, through `semantic_mcp.warehouse.connect` and the named connection, with SELECT
statements and the information schema only (it never creates or changes anything):

- every object in the schema: its kind, comment, and columns with their types, nullability and
  comments, in column order;
- for each queryable table (`queryable_prefix`): its row count; each text column with at most
  `max_category_values` distinct short values (100 characters or fewer), its values; and the first
  and last date of each date column, and whether every date is the first of a month;
- for each queryable table with at most `max_category_values` rows, its rows over those category
  columns, so the builder can label a key with its display name (`south` is "South fulfilment
  centre").

Before it reads any value, it classifies each column's privacy from its name, type and comment
(`semantic_mcp.draft.column_privacy`, the builder's own rule). It never reads or stores the values
or dates of a column that isn't `none`, and never stores the rows of a table that has the
person column.

It writes `inputs/warehouse.json`: sorted, with lower-case names, and nothing that names the
account, user, role, warehouse, host or a local path, and no timestamp.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from semantic_mcp import warehouse as access

MAX_VALUE_LENGTH = 100
# Large enough for the information schema of a schema with a few hundred columns.
METADATA_LIMIT = 100_000


def _type(data_type: str, precision: Any, scale: Any) -> str:
    data_type = str(data_type).upper()
    if data_type == "NUMBER" and precision is not None:
        return f"NUMBER({int(precision)},{int(scale or 0)})"
    if data_type == "TEXT":
        return "VARCHAR"
    return data_type


def _kind(data_type: str) -> str:
    if data_type.startswith("NUMBER") or data_type in ("FLOAT", "DOUBLE", "REAL"):
        return "number"
    if data_type == "VARCHAR":
        return "text"
    if data_type == "DATE":
        return "date"
    return data_type.lower()


def _quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


class Reader:
    """Runs read-only statements and returns rows."""

    def __init__(self, backend: Any) -> None:
        self.backend = backend

    def rows(self, sql: str, limit: int = METADATA_LIMIT) -> list[tuple]:
        _, rows = access.execute(self.backend, sql, limit=limit)
        return rows


def read_metadata(reader: Reader, schema: str) -> list[dict[str, Any]]:
    """Every object in the schema, with its columns in order (names as the warehouse has them)."""
    tables = reader.rows(
        "select table_name, table_type, comment from information_schema.tables "
        f"where table_schema = {_literal(schema.upper())} order by table_name"
    )
    columns = reader.rows(
        "select table_name, column_name, ordinal_position, data_type, numeric_precision, "
        "numeric_scale, is_nullable, comment from information_schema.columns "
        f"where table_schema = {_literal(schema.upper())} order by table_name, ordinal_position"
    )
    by_table: dict[str, list[dict[str, Any]]] = {}
    for table, column, _, data_type, precision, scale, nullable, comment in columns:
        by_table.setdefault(table, []).append(
            {
                "name": column,
                "type": _type(data_type, precision, scale),
                "nullable": str(nullable).upper() == "YES",
                "comment": comment or "",
            }
        )
    return [
        {
            "name": table,
            "kind": "view" if "VIEW" in str(kind).upper() else "table",
            "comment": comment or "",
            "columns": by_table.get(table, []),
        }
        for table, kind, comment in tables
    ]


def _private(table: dict[str, Any], column: dict[str, Any], person_column: str) -> bool:
    from semantic_mcp.draft import column_privacy
    from semantic_mcp.layer import type_kind

    person_grain = any(c["name"].lower() == person_column.lower() for c in table["columns"])
    privacy = column_privacy(
        column["name"].lower(), type_kind(column["type"]), column["comment"], person_grain
    )
    return privacy != "none"


def profile_table(
    reader: Reader, table: dict[str, Any], max_values: int, person_column: str = ""
) -> None:
    """Adds the row count, category values, date ranges and (for a small table) its rows. A
    column classified personal, contact or pay keeps no values and no dates; a table with the
    person column keeps no rows."""
    name = _quote(table["name"])
    texts = [
        c
        for c in table["columns"]
        if _kind(c["type"]) == "text" and not _private(table, c, person_column)
    ]
    dates = [
        c
        for c in table["columns"]
        if _kind(c["type"]) == "date" and not _private(table, c, person_column)
    ]
    items = ["count(*)"]
    for column in texts:
        col = _quote(column["name"])
        items += [f"count(distinct {col})", f"coalesce(max(length({col})), 0)"]
    for column in dates:
        col = _quote(column["name"])
        items += [
            f"min({col})",
            f"max({col})",
            f"count_if({col} <> date_trunc('month', {col}))",
        ]
    (row,) = reader.rows(f"select {', '.join(items)} from {name}")
    table["row_count"] = int(row[0])
    position = 1
    categories = []
    for column in texts:
        distinct, longest = int(row[position]), int(row[position + 1])
        position += 2
        if 0 < distinct <= max_values and longest <= MAX_VALUE_LENGTH:
            col = _quote(column["name"])
            values = reader.rows(
                f"select distinct {col} from {name} where {col} is not null order by 1"
            )
            column["values"] = [str(v[0]) for v in values]
            categories.append(column["name"])
    for column in dates:
        first, last, off_month = row[position : position + 3]
        position += 3
        if first is not None:
            column["first"] = first.isoformat()
            column["last"] = last.isoformat()
            column["month_starts_only"] = int(off_month) == 0
    person_grain = any(
        c["name"].lower() == person_column.lower() for c in table["columns"] if person_column
    )
    if categories and table["row_count"] <= max_values and not person_grain:
        cols = ", ".join(_quote(c) for c in categories)
        rows = reader.rows(f"select {cols} from {name} order by {cols}")
        table["rows"] = [
            {c.lower(): (None if v is None else str(v)) for c, v in zip(categories, r, strict=True)}
            for r in rows
        ]


def snapshot(
    reader: Reader, schema: str, queryable_prefix: str, max_values: int, person_column: str = ""
) -> dict:
    """The warehouse input: every object, the queryable ones profiled, all names lower case."""
    tables = read_metadata(reader, schema)
    for table in tables:
        if table["name"].lower().startswith(queryable_prefix.lower()):
            profile_table(reader, table, max_values, person_column)
    for table in tables:
        table["name"] = table["name"].lower()
        for column in table["columns"]:
            column["name"] = column["name"].lower()
    tables.sort(key=lambda t: t["name"])
    return {"version": 1, "tables": tables}


def run(config: Any, connection: str, out: Path | None) -> int:
    """Introspect the configured schema through the named connection and write the input."""
    from semantic_mcp.introspect import write_json

    settings = config.warehouse
    try:
        backend = access.connect(connection, settings["database"], settings["schema"])
    except access.WarehouseError as error:
        print(f"introspect warehouse: {error}", file=sys.stderr)
        return 1
    try:
        data = snapshot(
            Reader(backend),
            settings["schema"],
            settings["queryable_prefix"],
            config.max_category_values,
            str(config.data["privacy"]["person_column"]),
        )
    except access.WarehouseError as error:
        print(f"introspect warehouse: {error}", file=sys.stderr)
        return 1
    finally:
        backend.close()
    path = out or config.path("inputs", "warehouse")
    write_json(path, data)
    print(f"introspect warehouse: {len(data['tables'])} objects -> {config.shown(path)}")
    return 0
