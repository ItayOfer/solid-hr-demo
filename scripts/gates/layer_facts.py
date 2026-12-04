"""Gate G6: the 21 planted facts, compiled from the semantic layer and run on Snowflake.

Usage: make layer-facts

Each planted fact in spec/scenario.yml names a glossary metric and filters on mart columns. This
turns those filters into a request on `semantic/hr.semantic.yml` (column filters become dimension
filters through each dimension's `via`; a filter equal to one of the metric's built-in filters is
dropped; the metric's time column becomes the time range), compiles it with privacy off, runs it,
and compares the value with hr_datagen.truth's, to 4 decimals (docs/phases/P3.md, T1). Every metric
is compiled whether it is certified or not. One line per fact, `pass fact <id>: …` or
`fail fact <id>: …`, then a summary; exit 1 if any fails. Nothing here names the account, user,
role or warehouse.

The translation (`to_request`) works on the layer as plain YAML, so the oracle tests can use it
without the package.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path
from typing import Any

import sqlglot
from sqlglot import exp

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[2]
LAYER = ROOT / "semantic" / "hr.semantic.yml"
SCENARIO = ROOT / "spec" / "scenario.yml"
SETUP = ("alter session set WEEK_START = 1", "use schema TEST_SANDBOX.ASSIGNMENT_ITAY")


class TranslationError(ValueError):
    """A fact's filter has no dimension on the metric's table."""


def metric_of(layer: dict[str, Any], metric_id: str) -> dict[str, Any]:
    for metric in layer.get("metrics") or []:
        if metric.get("id") == metric_id:
            return metric
    raise TranslationError(f"no metric {metric_id} in the layer")


def dimension_for(layer: dict[str, Any], table: str, column: str) -> str:
    """The id of the dimension whose path on `table` is the column itself (no attribute)."""
    matches = [
        d["id"]
        for d in layer.get("dimensions") or []
        if (d.get("via") or {}).get(table) == {"column": column}
    ]
    if len(matches) != 1:
        found = "none" if not matches else ", ".join(sorted(matches))
        raise TranslationError(f"{table}.{column}: expected one dimension, found {found}")
    return matches[0]


def _literal(value: Any) -> str:
    return str(value).lower() if isinstance(value, bool) else str(value)


def built_in_equal(metric: dict[str, Any], column: str, value: Any) -> bool:
    """True when one of the metric's built-in filters is `<column> = <value>`."""
    for text in metric.get("filters") or []:
        tree = sqlglot.parse_one(text, read="snowflake")
        if not isinstance(tree, exp.EQ):
            continue
        sides = (tree.left, tree.right)
        for col, lit in (sides, sides[::-1]):
            if (
                isinstance(col, exp.Column)
                and col.name.lower() == column.lower()
                and isinstance(lit, exp.Literal)
                and lit.this == _literal(value)
            ):
                return True
    return False


def _date(value: Any) -> str:
    return value.isoformat() if isinstance(value, dt.date) else str(value)


def to_request(
    layer: dict[str, Any], metric_id: str, column_filters: dict[str, Any]
) -> dict[str, Any]:
    """A request for `metric_id` from filters written on mart columns, as planted facts are:
    a scalar is `eq`, a list is `in`, `{from, to}` is `between` (or the time range, on the
    metric's time column)."""
    metric = metric_of(layer, metric_id)
    table = metric["table"]
    time_column = (metric.get("time") or {}).get("column")
    request: dict[str, Any] = {"metric": metric_id}
    filters = []
    for column, condition in column_filters.items():
        if column == time_column:
            if isinstance(condition, dict):
                request["time_from"] = _date(condition["from"])
                request["time_to"] = _date(condition["to"])
            else:
                request["time_from"] = request["time_to"] = _date(condition)
            continue
        if not isinstance(condition, (dict, list)) and built_in_equal(metric, column, condition):
            continue
        dimension = dimension_for(layer, table, column)
        if isinstance(condition, dict):
            filters.append(
                {
                    "dimension": dimension,
                    "op": "between",
                    "values": [condition["from"], condition["to"]],
                }
            )
        elif isinstance(condition, list):
            filters.append({"dimension": dimension, "op": "in", "values": list(condition)})
        else:
            filters.append({"dimension": dimension, "op": "eq", "values": [condition]})
    if filters:
        request["filters"] = sorted(filters, key=lambda f: f["dimension"])
    return request


def same_to_4(a: float | None, b: float | None) -> bool:
    return a is not None and b is not None and round(a, 4) == round(b, 4)


def main() -> int:
    import yaml

    if not LAYER.exists():
        print(f"fail: {LAYER.relative_to(ROOT)} does not exist yet (P3-T5)")
        return 1
    try:
        from semantic_mcp import compiler
        from semantic_mcp import layer as layer_module
    except ImportError as exc:
        print(f"fail: the package can't compile yet ({exc})")
        return 1
    from hr_datagen import truth
    from sfconn import connect

    raw = yaml.safe_load(LAYER.read_text())
    layer = layer_module.load(LAYER)
    facts = yaml.safe_load(SCENARIO.read_text())["planted_facts"]
    conn = connect()
    failures = 0
    try:
        cur = conn.cursor()
        for statement in SETUP:
            cur.execute(statement)
        for fact in facts:
            try:
                request = to_request(raw, fact["metric"], fact["filters"])
                sql = compiler.compile(layer, request, enforce_privacy=False)
                cur.execute(sql)
                columns = [c[0].lower() for c in cur.description]
                row = cur.fetchone()
                value = None if row is None else row[columns.index("value")]
                value = None if value is None else float(value)
                expected = truth.fact_value(conn, fact)
            except Exception as exc:  # noqa: BLE001 - one fact's error must not stop the others
                failures += 1
                print(f"fail fact {fact['id']}: error {type(exc).__name__}: {str(exc)[:160]}")
                continue
            ok = same_to_4(value, expected)
            failures += not ok
            shown = "no value" if value is None else f"{value:.4f}"
            truth_shown = "no value" if expected is None else f"{expected:.4f}"
            print(f"{'pass' if ok else 'fail'} fact {fact['id']}: {shown} (truth {truth_shown})")
    finally:
        conn.close()
    print(f"\n{len(facts) - failures} of {len(facts)} facts match from the layer.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
