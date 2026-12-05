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
  any glossary metric isn't certified;
- `--tableau`: every Tableau calculated field mapped to a metric, on every worksheet that shows
  it, against the view's own numbers, read through Tableau's REST API in the dashboards' default
  state and with the date range set to January to March 2025 (see "Tableau views" below). Prints
  `ok <field> <worksheet>: N rows` or `fail …`, then `fields: N ok of M`. Before it signs in, it
  builds the draft without corrections and fails on any Tableau flag that isn't removed by a
  correction whose reason says `Tableau field "<caption>"` (`open_tableau_flags`).

It exits 1 when anything fails. It only reads: SELECT statements through the guard, and Tableau
views' data.
"""

from __future__ import annotations

import argparse
import copy
import csv
import datetime as dt
import io
import json
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

import sqlglot
import yaml
from sqlglot import exp

from semantic_mcp import compiler, guard
from semantic_mcp import layer as layer_module
from semantic_mcp import warehouse as access

DEFAULT_LAYER = Path("semantic/hr.semantic.yml")
DEFAULT_CONNECTION = "solid_hr"
DEFAULT_TABLEAU_INPUT = Path("semantic/inputs/tableau.json")
DEFAULT_CONFIG = Path("semantic/build.yml")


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


# --- Tableau views -------------------------------------------------------------------------------
#
# For each calculated field mapped to a metric (`sources.tableau`), on each worksheet that shows it,
# a plan turns the worksheet into a request (docs/phases/P3.md, P3-T9):
#
# - each field on its shelves becomes an output column: the metric's time column, or the
#   calendar's week start, becomes the time grain; a mart column becomes the layer dimension whose
#   path on the metric's table is that column (through the workbook's relationship for another
#   table's column, or else the fact's own column of the same name, as the draft's rule has it); a
#   band field groups its dimension's values into the band's labels;
# - its date-range helper becomes the time range: `date_from` to the last day of `date_to`'s month;
# - each chart filter on a mart column becomes a filter on that dimension;
# - other helpers (`min_team_size`), the dashboards' controls left on all values and action filters
#   are left out: the layer may have rows the view hides, never the other way round.
#
# Every row the view shows must equal the layer's row for the same group: exactly for counts,
# within 0.0001 for rates and 0.01 for hours, days and dollars.

DATE_FROM, DATE_TO = "date_from", "date_to"
TABLEAU_STATES: tuple[tuple[str, dict[str, str] | None], ...] = (
    ("default", None),  # the dashboards' default state: the parameters' own defaults
    ("jan_mar_2025", {DATE_FROM: "2025-01-01", DATE_TO: "2025-03-01"}),
)
TOLERANCE = {"count": 1e-9, "percent": 0.0001, "hours": 0.01, "days": 0.01, "usd": 0.01}
GRAIN_OF_DERIVATION = {
    "Day-Trunc": "day",
    "Week-Trunc": "week",
    "Month-Trunc": "month",
    "Quarter-Trunc": "quarter",
    "Year-Trunc": "year",
}
DATE_PARTS = ("year of ", "quarter of ", "month of ", "week of ", "day of ")
DATE_FORMS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%B %Y",
    "%B %d, %Y",
    "%d %B %Y",
    "%b %Y",
    "%b %d, %Y",
    "%d %b %Y",
)
VIEW_ROW_LIMIT = 100_000


class PlanError(ValueError):
    """A worksheet that can't be turned into a request, or a view that can't be read. Its message
    is this module's own."""


@dataclass(frozen=True)
class Band:
    """A band field: `IF [column] op n THEN "label" ELSEIF … ELSE "label" END`."""

    branches: tuple[tuple[str, float, str], ...]
    otherwise: str | None

    def label(self, value: Any) -> str | None:
        """The band of a value, as Tableau computes it: a comparison with null is not true."""
        if value is not None:
            number = float(value)
            for op, bound, label in self.branches:
                if _compare(number, op, bound):
                    return label
        return self.otherwise


def _compare(number: float, op: str, bound: float) -> bool:
    if op in ("=", "=="):
        return number == bound
    if op in ("<>", "!="):
        return number != bound
    if op == "<":
        return number < bound
    if op == "<=":
        return number <= bound
    if op == ">":
        return number > bound
    return number >= bound


_CONDITION = r"\[([^\]]+)\]\s*(<=|>=|<>|!=|==|=|<|>)\s*(-?\d+(?:\.\d+)?)"
_BRANCH = re.compile(r"(?:ELSEIF|IF)\s+" + _CONDITION + r'\s+THEN\s+"([^"]*)"', re.IGNORECASE)
_BAND = re.compile(
    r"IF\s+" + _CONDITION + r'\s+THEN\s+"[^"]*"'
    r"(?:\s+ELSEIF\s+" + _CONDITION + r'\s+THEN\s+"[^"]*")*'
    r'(?:\s+ELSE\s+"([^"]*)")?\s+END',
    re.IGNORECASE,
)


def parse_band(formula: str, column: str) -> Band:
    """A band field's formula, its comment lines dropped. Every condition compares `column`."""
    text = " ".join(
        line.strip()
        for line in formula.splitlines()
        if line.strip() and not line.strip().startswith("//")
    )
    match = _BAND.fullmatch(text)
    if match is None:
        raise PlanError('the band formula is not IF [column] op number THEN "label" … END')
    found = _BRANCH.findall(text)
    if {col for col, _, _, _ in found} != {column}:
        raise PlanError(f"the band formula doesn't compare only {column!r}")
    tail = re.search(r'ELSE\s+"([^"]*)"\s+END$', text, re.IGNORECASE)
    return Band(
        branches=tuple((op, float(n), label) for _, op, n, label in found),
        otherwise=tail.group(1) if tail else None,
    )


@dataclass
class ViewColumn:
    """One group column of a view: a dimension, a band of a dimension, or the period."""

    caption: str
    kind: str  # dimension, band or period
    dimension: str | None = None
    band: Band | None = None


@dataclass
class Plan:
    """How one worksheet's view of one mapped field becomes a request."""

    caption: str
    worksheet: str
    metric: layer_module.Metric
    columns: list[ViewColumn]
    group_by: list[str]
    time_grain: str | None
    filters: list[dict[str, Any]]
    date_range: bool
    left_out: list[str] = field(default_factory=list)

    def request(self, parameters: dict[str, str]) -> dict[str, Any]:
        """The request for the parameters' values (`date_from`, `date_to`: month starts)."""
        out: dict[str, Any] = {"metric": self.metric.id}
        if self.group_by:
            out["group_by"] = list(self.group_by)
        if self.filters:
            out["filters"] = [dict(f) for f in self.filters]
        if self.time_grain:
            out["time_grain"] = self.time_grain
        if self.date_range:
            last = dt.date.fromisoformat(parameters[DATE_TO][:10])
            following = dt.date(last.year + last.month // 12, last.month % 12 + 1, 1)
            out["time_from"] = parameters[DATE_FROM][:10]
            out["time_to"] = (following - dt.timedelta(days=1)).isoformat()
        return out


class TableauInput:
    """`tableau.json`, indexed for the plans."""

    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data
        self.fields = {f["name"]: f for f in data["data_source"]["fields"]}
        self.relationships = data["data_source"]["relationships"]
        self.calcs = {c["caption"]: c for c in data["calculated_fields"]}
        self.parameters = {p["name"]: p for p in data["parameters"]}

    def defaults(self) -> dict[str, str]:
        """The date-range parameters' defaults: the dashboards' default state."""
        missing = [p for p in (DATE_FROM, DATE_TO) if p not in self.parameters]
        if missing:
            raise PlanError(f"the workbook has no parameter {', '.join(missing)}")
        return {p: str(self.parameters[p]["default"])[:10] for p in (DATE_FROM, DATE_TO)}

    def join_key(self, fact: str, table: str) -> str | None:
        """The fact's column the workbook relates to `table`, if the two are related."""
        for item in self.relationships:
            ends = {item["parent"].split(".")[0]: item["parent"]}
            ends[item["child"].split(".")[0]] = item["child"]
            if set(ends) == {fact, table}:
                return ends[fact].split(".", 1)[1]
        return None


def _dimension_for(
    layer: layer_module.Layer,
    book: TableauInput,
    metric: layer_module.Metric,
    table: str,
    column: str,
) -> str:
    """The metric's dimension a workbook column resolves to on the metric's table."""
    fact = metric.table
    wanted: list[layer_module.Via] = []
    if table == fact:
        wanted.append(layer_module.Via(column=column))
    else:
        key = book.join_key(fact, table)
        if key is None:
            raise PlanError(f"{table}.{column}: the workbook doesn't relate {table} to {fact}")
        wanted.append(layer_module.Via(column=key, attribute=f"{table}.{column}"))
        if layer_module.column_of(layer.table(fact), column) is not None:
            wanted.append(layer_module.Via(column=column))  # the fact's own column of that name
    for via in wanted:
        for dimension in sorted(layer.dimensions, key=lambda d: d.id):
            if dimension.via.get(fact) == via and dimension.id in metric.dimensions:
                return dimension.id
    raise PlanError(f"{table}.{column}: no dimension of {metric.id} has that path on {fact}")


def _band_column(
    layer: layer_module.Layer, book: TableauInput, metric: layer_module.Metric, name: str
) -> ViewColumn:
    calc = book.calcs.get(name) or {}
    if calc.get("kind") != "band":
        raise PlanError(f"the calculated field {name!r} on the shelves is not a band")
    dimension = next(
        (d.id for d in layer.dimensions if name in ((d.sources or {}).get("tableau") or [])),
        None,
    )
    if dimension is None or dimension not in metric.dimensions:
        raise PlanError(f"the band {name!r} maps to no dimension of {metric.id}")
    return ViewColumn(name, "band", dimension, parse_band(calc["formula"], calc["band_column"]))


def plan_view(
    layer: layer_module.Layer, book: TableauInput, caption: str, sheet: dict[str, Any]
) -> Plan:
    """The request that reproduces one worksheet's view of one mapped calculated field."""
    metric = next((m for m in layer.metrics if caption in m.sources.tableau), None)
    if metric is None:
        raise PlanError("the field is mapped to no metric of the layer")
    calendar = layer.warehouse.calendar
    columns: list[ViewColumn] = []
    grain: str | None = None
    for item in sheet["fields"]:
        name = item["field"]
        if name == caption:
            continue
        if item.get("calculated"):
            columns.append(_band_column(layer, book, metric, name))
            continue
        source = book.fields.get(name)
        if source is None:
            raise PlanError(f"the field {name!r} is not a field of the data source")
        table, column = source["table"], source["column"]
        found: str | None = None
        if table == calendar.table:
            found = {calendar.week_start: "week", calendar.date: "day"}.get(column)
            if found is None:
                raise PlanError(f"{table}.{column} is a calendar column but no time grain")
        elif metric.time is not None and table == metric.table and column == metric.time.column:
            found = GRAIN_OF_DERIVATION.get(item["derivation"], metric.time.grain)
        if found is not None:
            if grain is not None:
                raise PlanError("the worksheet shows two time fields")
            grain = found
            columns.append(ViewColumn(name, "period"))
            continue
        dimension = _dimension_for(layer, book, metric, table, column)
        columns.append(ViewColumn(name, "dimension", dimension))
    group_by: list[str] = []
    for column in columns:
        if column.dimension is not None:
            if column.dimension in group_by:
                raise PlanError(f"two fields resolve to the dimension {column.dimension}")
            group_by.append(column.dimension)
    filters: list[dict[str, Any]] = []
    left_out: list[str] = []
    date_ranges = 0
    for item in sheet["filters"]:
        name = item.get("field")
        if item["kind"] == "action":
            left_out.append("an action filter")
        elif item.get("calculated"):
            calc = book.calcs.get(name) or {}
            if calc.get("kind") != "helper":
                raise PlanError(f"the filter {name!r} is a calculated field but not a helper")
            if calc.get("purpose") != "date range":
                left_out.append(str(name))
                continue
            tables = {r.split(".")[0] for r in calc.get("reads") or []}
            if not tables <= {metric.table, calendar.table}:
                raise PlanError(f"the date range {name!r} reads another table than {metric.table}")
            if item["kind"] != "values" or list(item["values"]) != ["true"]:
                raise PlanError(f"the date range {name!r} is not kept at true")
            date_ranges += 1
        elif item["kind"] == "all":
            continue  # a dashboard control, left on all values
        elif item["kind"] == "values":
            source = book.fields.get(name)
            if source is None:
                raise PlanError(f"the filter field {name!r} is not a field of the data source")
            dimension = _dimension_for(layer, book, metric, source["table"], source["column"])
            filters.append({"dimension": dimension, "op": "in", "values": list(item["values"])})
        else:
            raise PlanError(f"the filter on {name!r} ({item['kind']}) has no request form")
    if date_ranges != 1:
        # without its date range the view shows all data in every state, and the second state
        # (January to March 2025) would prove nothing
        raise PlanError(f"the worksheet has {date_ranges} date-range filters, not one")
    if any(c.kind == "band" for c in columns):
        _require_additive(metric)
    return Plan(
        caption=caption,
        worksheet=sheet["name"],
        metric=metric,
        columns=columns,
        group_by=group_by,
        time_grain=grain,
        filters=sorted(filters, key=lambda f: f["dimension"]),
        date_range=True,
        left_out=left_out,
    )


def _additive(node: exp.Expression) -> bool:
    """Whether an expression is a sum of sums and row counts, so its groups can be added up."""
    if isinstance(node, exp.Paren):
        return _additive(node.this)
    if isinstance(node, exp.Sum):
        return True
    if isinstance(node, exp.Count):
        return not isinstance(node.this, exp.Distinct)
    if isinstance(node, (exp.Add, exp.Sub)):
        return _additive(node.left) and _additive(node.right)
    if isinstance(node, (exp.Mul, exp.Div)) and isinstance(node.right, exp.Literal):
        return _additive(node.left)
    if isinstance(node, exp.Mul) and isinstance(node.left, exp.Literal):
        return _additive(node.right)
    return False


def _require_additive(metric: layer_module.Metric) -> None:
    parts = [p for p in (metric.expression, metric.numerator, metric.denominator) if p]
    additive = all(_additive(sqlglot.parse_one(p, read="snowflake")) for p in parts)
    if metric.snapshot or metric.per is not None or not additive:
        raise PlanError(f"{metric.id} can't be added up over a band's values")


def _normalise(name: str) -> str:
    """A column name as the matching sees it: lower case, no date part, no brackets."""
    text = (name or "").lstrip("﻿").strip().lower()
    for part in DATE_PARTS:
        if text.startswith(part):
            text = text[len(part) :]
            break
    text = re.sub(r"\([^)]*\)", "", text).strip()
    return re.sub(r"[\s-]+", "_", text)


def _date_of(text: str) -> dt.date:
    cleaned = re.sub(r"\s+\d{1,2}:\d{2}(:\d{2})?(\s*[AP]M)?$", "", text.strip(), flags=re.I)
    for form in DATE_FORMS:
        try:
            return dt.datetime.strptime(cleaned, form).date()
        except ValueError:
            continue
    raise PlanError(f"not a date: {text!r}")


def _number_of(text: str) -> float | None:
    cleaned = text.strip()
    if not cleaned or cleaned.lower() in {"null", "%null%"}:
        return None
    percent = cleaned.endswith("%")
    cleaned = cleaned.rstrip("%").replace(",", "").replace("$", "").strip()
    try:
        value = float(cleaned)
    except ValueError:
        raise PlanError(f"not a number: {text!r}") from None
    return value / 100 if percent else value


def _key_part(value: Any) -> Any:
    """A group value as the comparison sees it: a date, a whole number, or trimmed text."""
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (int, float, Decimal)):
        number = float(value)
        return int(number) if number.is_integer() else number
    text = str(value).strip()
    if not text or text.lower() in {"null", "%null%"}:
        return None
    plain = text.replace(",", "")
    if re.fullmatch(r"-?\d+", plain):
        return int(plain)
    return text


def read_view(text: str, plan: Plan) -> dict[tuple, float | None]:
    """A view's CSV as {group: value}. The columns are found by their captions."""
    rows = [row for row in csv.reader(io.StringIO(text.lstrip("﻿"))) if row]
    if not rows:
        raise PlanError("the view has no header")
    header = [_normalise(cell) for cell in rows[0]]
    position: list[int] = []
    for name in [c.caption for c in plan.columns] + [plan.caption]:
        if _normalise(name) not in header:
            raise PlanError(f"the view has no column {name!r}")
        position.append(header.index(_normalise(name)))
    found: dict[tuple, float | None] = {}
    for cells in rows[1:]:
        values = [cells[i] if i < len(cells) else "" for i in position]
        key: list[Any] = []
        for column, cell in zip(plan.columns, values[:-1], strict=True):
            if column.kind == "period":
                key.append(_date_of(cell) if cell.strip() else None)
            elif column.kind == "band":
                key.append(cell.strip() or None)  # a band's label is text, even "0"
            else:
                key.append(_key_part(cell))
        if tuple(key) in found:
            raise PlanError(f"the view repeats the group {_shown(tuple(key))}")
        found[tuple(key)] = _number_of(values[-1])
    return found


def layer_rows(columns: list[str], rows: list[tuple], plan: Plan) -> dict[tuple, float | None]:
    """The layer's result as {group: value}; a band's values are added up into its labels."""
    names = [c.lower() for c in columns]
    banded = any(c.kind == "band" for c in plan.columns)
    found: dict[tuple, float | None] = {}
    sums: dict[tuple, list[float]] = {}
    for row in rows:
        record = dict(zip(names, row, strict=True))
        key: list[Any] = []
        for column in plan.columns:
            if column.kind == "period":
                key.append(_key_part(record["period"]))
            elif column.band is not None:
                key.append(column.band.label(record[column.dimension]))
            else:
                key.append(_key_part(record[column.dimension]))
        if not banded:
            value = record["value"]
            found[tuple(key)] = None if value is None else float(value)
            continue
        parts = ("numerator", "denominator") if "denominator" in record else ("value",)
        totals = sums.setdefault(tuple(key), [0.0] * len(parts))
        for index, part in enumerate(parts):
            totals[index] += float(record[part] or 0)
    for key, totals in sums.items():
        if len(totals) == 1:
            found[key] = totals[0]
        else:
            found[key] = totals[0] / totals[1] if totals[1] else None
    return found


def compare_view(
    view: dict[tuple, float | None], layer: dict[tuple, float | None], unit: str
) -> str | None:
    """None when every row the view shows equals the layer's row for its group; else why not.
    A view with no rows fails: it proves nothing."""
    if not view:
        return "the view shows no rows"
    problems: list[str] = []
    missing = [k for k in view if k not in layer]
    if missing:
        problems.append(f"{len(missing)} view rows have no layer row, first {_shown(missing[0])}")
    wrong = []
    for key, value in view.items():
        if key not in layer:
            continue
        other = layer[key]
        if value is None or other is None:
            if value is not None or other is not None:
                wrong.append((key, value, other))
        elif abs(value - other) > TOLERANCE.get(unit, 0.0001) + 1e-12:
            wrong.append((key, value, other))
    for key, value, other in wrong[:3]:
        problems.append(f"{_shown(key)}: view {value}, layer {other}")
    if len(wrong) > 3:
        problems.append(f"{len(wrong)} values differ in all")
    return "; ".join(problems) or None


def _shown(key: tuple) -> str:
    return "(" + ", ".join(str(part) for part in key) + ")" if key else "(the one row)"


def tableau_checks(
    layer: layer_module.Layer, data: dict[str, Any]
) -> list[tuple[str, str, Plan | str]]:
    """(field, worksheet, plan or why there is none): each mapped field on each worksheet that
    shows it; each glossary field that no metric carries; and each mapped glossary field that a
    dashboard uses but no worksheet shows, so that no such field goes unchecked."""
    book = TableauInput(data)
    mapped = {t for m in layer.metrics for t in m.sources.tableau}
    on_dashboards = {w for d in data["dashboards"] for w in d["worksheets"]}
    out: list[tuple[str, str, Plan | str]] = []
    for calc in sorted(data["calculated_fields"], key=lambda c: c["caption"]):
        caption = calc["caption"]
        if calc.get("kind") != "glossary" and caption not in mapped:
            continue
        sheets = sorted(
            (s for s in data["worksheets"] if any(f["field"] == caption for f in s["fields"])),
            key=lambda s: s["name"],
        )
        if caption not in mapped:
            for sheet in sheets or [{"name": "(no worksheet)"}]:
                out.append((caption, sheet["name"], "the field is mapped to no metric"))
            continue
        if not sheets:
            used = sorted(set(calc.get("used_by") or []) & on_dashboards)
            if used or calc.get("kind") == "glossary":
                where = ", ".join(used) or "(no worksheet)"
                out.append((caption, where, "no worksheet shows the field, so nothing checks it"))
            continue
        for sheet in sheets:
            try:
                out.append((caption, sheet["name"], plan_view(layer, book, caption, sheet)))
            except PlanError as error:
                out.append((caption, sheet["name"], str(error)))
    return out


TABLEAU_FLAG = re.compile(r"Tableau (?:flag: the (?:calculated|band) field|field) `([^`]+)`")


def open_tableau_flags(config_path: str | Path) -> list[str]:
    """The Tableau flags of the uncorrected draft that no correction resolves, one line each
    (`<field> <metric or table>: <why>`).

    A Tableau flag is resolved only by a correction whose reason carries the marker
    `Tableau field "<caption>"` (the phrase in any case, the caption exactly, in double quotes):

    - for a metric's flag, the correction that removed it. The corrections are applied one at a
      time, in file order, to a copy of the uncorrected draft; the one after which the flag left
      its metric (the metric's flags changed, or the metric was dropped) is the only one that can
      resolve it. A flag still in the corrected layer is open.
    - for a field no metric or dimension carries (a review-page note), any correction.

    So a blanket `flags: []` settled for another reason, or a correction elsewhere on the metric
    that happens to mention the caption, resolves nothing."""
    from semantic_mcp import build
    from semantic_mcp import draft as draft_module

    config = build.load_config(config_path)
    inputs = [
        json.loads(config.path("inputs", name).read_text(encoding="utf-8"))
        for name in ("warehouse", "dbt")
    ]
    glossary = yaml.safe_load(config.path("glossary").read_text(encoding="utf-8")) or {}
    vocabulary = draft_module.load_vocabulary(list(config.data.get("vocabularies") or []))
    drafted = draft_module.draft(config, inputs[0], inputs[1], glossary, vocabulary)
    corrections = build.load_corrections(config.optional_path("corrections"))

    flags: dict[tuple[str, str], str] = {}  # (metric id, flag) -> its field's caption
    for metric in drafted.data["metrics"]:
        for flag in metric.get("flags") or []:
            found = TABLEAU_FLAG.search(flag)
            if found is not None:
                flags[(metric["id"], flag)] = found.group(1)

    def present(data: dict[str, Any]) -> set[tuple[str, str]]:
        metrics = {m.get("id"): m for m in data.get("metrics") or []}
        return {key for key in flags if key[1] in (metrics.get(key[0], {}).get("flags") or [])}

    corrected = copy.deepcopy(drafted.data)
    remover: dict[tuple[str, str], dict[str, Any]] = {}
    before = present(corrected)
    for correction in corrections:
        build.apply_correction(corrected, correction)
        now = present(corrected)
        for key in before - now:
            remover[key] = correction  # the correction after which the flag left its metric
        before = now

    problems: list[str] = []
    for (metric_id, flag), caption in flags.items():
        if (metric_id, flag) in before:
            problems.append(f"{caption} {metric_id}: the flag is open: {flag}")
        elif not has_marker(str(remover[(metric_id, flag)].get("reason") or ""), caption):
            target = remover[(metric_id, flag)].get("target")
            problems.append(
                f"{caption} {metric_id}: the correction on {target} removes the flag, but its "
                f'reason doesn\'t say Tableau field "{caption}": {flag}'
            )
    for table, notes in drafted.table_notes.items():
        for text in notes:
            found = TABLEAU_FLAG.search(text) if text.startswith("Tableau flag") else None
            if found is not None and not any(
                has_marker(str(c.get("reason") or ""), found.group(1)) for c in corrections
            ):
                problems.append(f"{found.group(1)} {table}: the flag is open: {text}")
    return problems


def has_marker(reason: str, caption: str) -> bool:
    """Whether a correction's reason says `Tableau field "<caption>"`: the phrase in any case,
    the caption exactly."""
    return re.search(r"(?i:tableau\s+field)\s+\"" + re.escape(caption) + '"', reason) is not None


def check_tableau(
    layer: layer_module.Layer,
    input_path: Path,
    env_file: Path,
    connection: str,
    config_path: Path = DEFAULT_CONFIG,
) -> int:
    """First every Tableau flag of the draft must be resolved (`open_tableau_flags`), before any
    sign-in. Then each plan's view, read through the REST API in each state, against the layer's
    SQL on Snowflake. One Tableau sign-in for the whole run, signed out at the end."""
    from semantic_mcp.build import ConfigError, CorrectionError
    from semantic_mcp.introspect import tableau as tab

    try:
        data = json.loads(Path(input_path).read_text(encoding="utf-8"))
        checks = tableau_checks(layer, data)
        defaults = TableauInput(data).defaults()
    except (OSError, ValueError, KeyError) as error:
        print(f"fail: can't read {Path(input_path).name}: {type(error).__name__}")
        print("fields: 0 ok of 0")
        return 1
    try:
        flags = open_tableau_flags(config_path)
    except (ConfigError, CorrectionError, OSError, ValueError, KeyError) as error:
        flags = [f"(the draft) {Path(config_path).name}: the draft can't be built: {error}"]
    if flags:
        for line in flags:
            print(f"fail {line}")
        print(f"fields: 0 ok of {len(checks) + len(flags)}")
        return 1
    ok = 0
    try:
        settings = tab.read_settings(env_file)
        backend = access.connect(connection, layer.warehouse.database, layer.warehouse.schema_)
    except (tab.TableauError, access.WarehouseError) as error:
        print(f"fail: {tab.error_text(error)}")
        print(f"fields: 0 ok of {len(checks)}")
        return 1
    policy = guard.Policy.from_layer(layer, fallback=False)
    try:
        with tab.signed_in(settings) as server:
            book = tab.find_workbook(server, data["workbook"], data.get("project"))
            server.workbooks.populate_views(book)
            views = {view.name: view for view in book.views}
            for caption, worksheet, plan in checks:
                if isinstance(plan, str):
                    print(f"fail {caption} {worksheet}: {plan}")
                    continue
                reason, count = _check_view(server, views, backend, policy, layer, plan, defaults)
                if reason:
                    print(f"fail {caption} {worksheet}: {reason}")
                else:
                    ok += 1
                    print(f"ok {caption} {worksheet}: {count} rows")
    except Exception as error:  # noqa: BLE001 - a library's message may name the server
        print(f"fail: {tab.error_text(error)}")
    finally:
        backend.close()
    print(f"fields: {ok} ok of {len(checks)}")
    return 0 if checks and ok == len(checks) else 1


def _view_csv(server: Any, view: Any, parameters: dict[str, str] | None) -> str:
    """A view's data as CSV; with `parameters`, those parameters set, else the default state."""
    import tableauserverclient as tsc

    options = tsc.CSVRequestOptions(maxage=1)
    for name, value in (parameters or {}).items():
        options.parameter(name, value)
    server.views.populate_csv(view, options)
    return b"".join(view.csv).decode("utf-8-sig")


def _check_view(
    server: Any,
    views: dict[str, Any],
    backend: Any,
    policy: guard.Policy,
    layer: layer_module.Layer,
    plan: Plan,
    defaults: dict[str, str],
) -> tuple[str | None, int]:
    """(None, the rows checked) when the view and the layer agree in every state; else
    (the first reason, 0)."""
    from semantic_mcp.introspect import tableau as tab

    view = views.get(plan.worksheet)
    if view is None:
        return "the workbook publishes no view of that name", 0
    count = 0
    for state, parameters in TABLEAU_STATES:
        try:
            shown = read_view(_view_csv(server, view, parameters), plan)
        except PlanError as error:
            return f"{state}: {error}", 0
        except Exception as error:  # noqa: BLE001 - the type and the REST code only
            return f"{state}: the view's data was not read ({tab.error_text(error)})", 0
        request = plan.request({**defaults, **(parameters or {})})
        try:
            sql = compiler.compile(layer, request, enforce_privacy=False)
            columns, rows = access.execute(backend, guard.check(sql, policy), limit=VIEW_ROW_LIMIT)
        except (compiler.RequestError, layer_module.LayerError) as error:
            return f"{state}: doesn't compile: {error}", 0
        except guard.Refused as error:
            return f"{state}: the guard refused it: {error.reason}", 0
        except access.WarehouseError as error:
            return f"{state}: {type(error).__name__}: {error}", 0
        problem = compare_view(shown, layer_rows(columns, rows, plan), plan.metric.unit)
        if problem:
            return f"{state}: {problem}", 0
        count += len(shown)
    return None, count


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
    mode.add_argument(
        "--tableau", action="store_true", help="check the Tableau views' numbers against the layer"
    )
    parser.add_argument(
        "--connection",
        default=DEFAULT_CONNECTION,
        help="the named Snowflake connection for --live and --tableau "
        f"(default {DEFAULT_CONNECTION})",
    )
    parser.add_argument(
        "--tableau-input",
        type=Path,
        default=DEFAULT_TABLEAU_INPUT,
        help=f"the workbook's snapshot, for --tableau (default {DEFAULT_TABLEAU_INPUT})",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=Path(".env"),
        help="the env file with the four TABLEAU_* sign-in keys, for --tableau (default .env)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help=f"build.yml, whose draft --tableau checks for open Tableau flags "
        f"(default {DEFAULT_CONFIG})",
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
    if args.tableau:
        return check_tableau(layer, args.tableau_input, args.env_file, args.connection, args.config)
    problems = layer_module.validate(layer)
    for problem in problems:
        print(f"problem: {problem}")
    print(f"layer: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
