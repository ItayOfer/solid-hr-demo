"""`semantic-mcp validate`: check a layer file, its worked examples, its SQL on Snowflake, or its
certifications.

- no option: the layer against format v1 (`semantic_mcp.layer.validate`);
- `--fixture DIR...`: each metric's worked example, compiled with privacy off, run on DuckDB over
  the CSV files in the folders (a calendar table is generated when they have none), against its
  expected value. Prints `ok <metric>: <value>` or `fail <metric>: <reason>`, then
  `examples: N ok of M`;
- `--live`: every metric, certified or not, compiled with privacy on, checked by the guard, and
  run on Snowflake over all data: with no dimension and, for glossary metrics, grouped by each of
  its dimensions. Prints `ok <metric>` or `fail <metric>: <reason>`, then `metrics: N ok of M`;
- `--certified`: prints `certified <id>` or `not certified <id>` for each metric, and exits 1 if
  any glossary metric isn't certified.

It exits 1 when anything fails. It only reads: SELECT statements through the guard.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from semantic_mcp import compiler, guard
from semantic_mcp import layer as layer_module
from semantic_mcp import warehouse as access

DEFAULT_LAYER = Path("semantic/hr.semantic.yml")
DEFAULT_CONNECTION = "solid_hr"


# --- the glossary fixture ------------------------------------------------------------------------


def fixture_backend(layer: layer_module.Layer, dirs: Iterable[str | Path]) -> access.DuckDB:
    """DuckDB over the CSV files in `dirs`. When they hold no calendar table, one is generated
    over their dates, with Monday weeks, as the layer's calendar settings name it."""
    backend = access.DuckDB(dirs)
    calendar = layer.warehouse.calendar
    connection = backend.connection
    tables = {
        row[0]
        for row in connection.execute("select table_name from information_schema.tables").fetchall()
    }
    if calendar.table in tables:
        return backend
    dates = connection.execute(
        "select table_name, column_name from information_schema.columns "
        "where data_type = 'DATE' order by 1, 2"
    ).fetchall()
    bounds = []
    for table, column in dates:
        bounds.append(
            connection.execute(f'select min("{column}"), max("{column}") from "{table}"').fetchone()
        )
    found = [b for b in bounds if b[0] is not None]
    if not found:
        return backend
    first = min(b[0] for b in found) - dt.timedelta(days=7)
    last = max(b[1] for b in found) + dt.timedelta(days=7)
    connection.execute(
        f'create table "{calendar.table}" as '
        f'select cast(d as date) as "{calendar.date}", '
        f"cast(date_trunc('week', d) as date) as \"{calendar.week_start}\" "
        f"from range(date '{first.isoformat()}', date '{last.isoformat()}', interval 1 day) t(d)"
    )
    return backend


def value_of(columns: list[str], rows: list[tuple]) -> float | None:
    """The `value` of a one-row result, as a float."""
    if len(rows) != 1:
        return None
    names = [c.lower() for c in columns]
    if "value" not in names:
        return None
    value = rows[0][names.index("value")]
    return None if value is None else float(value)


def run_example(
    layer: layer_module.Layer, backend: Any, metric: layer_module.Metric
) -> tuple[float | None, str | None, str | None]:
    """`(value, sql, error)` for the metric's worked example, with privacy off."""
    if metric.example is None:
        return None, None, "no worked example"
    try:
        sql = compiler.compile(layer, metric.example.request, enforce_privacy=False)
    except (compiler.RequestError, layer_module.LayerError) as error:
        return None, None, f"doesn't compile: {error}"
    try:
        columns, rows = access.execute(backend, sql)
    except access.WarehouseError as error:
        return None, sql, f"doesn't run: {error}"
    value = value_of(columns, rows)
    if value is None:
        return None, sql, f"no single value ({len(rows)} rows)"
    return value, sql, None


def matches(value: float | None, expected: Any) -> bool:
    return value is not None and expected is not None and round(value, 4) == round(expected, 4)


def check_fixture(layer: layer_module.Layer, dirs: list[Path]) -> int:
    backend = fixture_backend(layer, dirs)
    ok = total = 0
    try:
        for metric in sorted(layer.metrics, key=lambda m: m.id):
            if metric.example is None:
                continue
            total += 1
            value, _, error = run_example(layer, backend, metric)
            expected = metric.example.expected
            if error is None and matches(value, expected):
                ok += 1
                print(f"ok {metric.id}: {value:.4f}")
            elif error is None:
                print(f"fail {metric.id}: {value:.4f}, expected {expected}")
            else:
                print(f"fail {metric.id}: {error}")
    finally:
        backend.close()
    print(f"examples: {ok} ok of {total}")
    return 0 if total and ok == total else 1


# --- Snowflake -----------------------------------------------------------------------------------


def live_requests(metric: layer_module.Metric) -> list[dict[str, Any]]:
    requests: list[dict[str, Any]] = [{"metric": metric.id}]
    if metric.origin == "glossary":
        requests += [{"metric": metric.id, "group_by": [d]} for d in metric.dimensions]
    return requests


def check_live(layer: layer_module.Layer, connection: str) -> int:
    policy = guard.Policy.from_layer(layer, fallback=False)
    try:
        backend = access.connect(connection, layer.warehouse.database, layer.warehouse.schema_)
    except access.WarehouseError as error:
        print(f"fail: {error}")
        print(f"metrics: 0 ok of {len(layer.metrics)}")
        return 1
    ok = 0
    try:
        for metric in sorted(layer.metrics, key=lambda m: m.id):
            reason = None
            for request in live_requests(metric):
                shown = "no dimension" if "group_by" not in request else request["group_by"][0]
                try:
                    sql = compiler.compile(layer, request, enforce_privacy=True)
                    access.execute(backend, guard.check(sql, policy))
                except (compiler.RequestError, layer_module.LayerError) as error:
                    reason = f"{shown}: doesn't compile: {error}"
                except guard.Refused as error:
                    reason = f"{shown}: the guard refused it: {error.reason}"
                except access.WarehouseError as error:
                    reason = f"{shown}: {type(error).__name__}: {error}"
                if reason:
                    break
            if reason:
                print(f"fail {metric.id}: {reason}")
            else:
                ok += 1
                print(f"ok {metric.id}")
    finally:
        backend.close()
    print(f"metrics: {ok} ok of {len(layer.metrics)}")
    return 0 if layer.metrics and ok == len(layer.metrics) else 1


# --- certifications ------------------------------------------------------------------------------


def check_certified(layer: layer_module.Layer) -> int:
    certified = set(layer_module.certified_metrics(layer))
    missing = 0
    for metric in sorted(layer.metrics, key=lambda m: m.id):
        if metric.id in certified:
            print(f"certified {metric.id}")
        else:
            print(f"not certified {metric.id}")
            missing += metric.origin == "glossary"
    return 1 if missing else 0


# --- semantic-mcp validate -----------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="semantic-mcp validate",
        description="Check a layer: format, worked examples, Snowflake or certifications.",
    )
    parser.add_argument("--layer", type=Path, default=DEFAULT_LAYER, help="the layer file")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--fixture", nargs="+", type=Path, metavar="DIR", help="run the worked examples on CSVs"
    )
    mode.add_argument("--live", action="store_true", help="run every metric on Snowflake")
    mode.add_argument("--certified", action="store_true", help="list certified metrics")
    parser.add_argument(
        "--connection",
        default=DEFAULT_CONNECTION,
        help=f"the named Snowflake connection for --live (default {DEFAULT_CONNECTION})",
    )
    args = parser.parse_args(argv)
    try:
        layer = layer_module.load(args.layer)
    except layer_module.LayerError as error:
        print(f"fail: {error}")
        return 1
    if args.fixture:
        return check_fixture(layer, args.fixture)
    if args.live:
        return check_live(layer, args.connection)
    if args.certified:
        return check_certified(layer)
    problems = layer_module.validate(layer)
    for problem in problems:
        print(f"problem: {problem}")
    print(f"layer: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
