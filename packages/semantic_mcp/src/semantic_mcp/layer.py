"""The semantic layer, format v1: load, dump, validate, hash and certification (semantic/README.md).

- `load(path)` reads a layer file into pydantic models, or raises `LayerError` naming the offending
  item by its id or name.
- `dump(layer)` writes the canonical text: the same layer always gives the same bytes.
- `validate(layer)` returns a list of problems, each a sentence naming the item; empty when sound.
- `metric_hash(layer, metric_id)` hashes everything that makes a metric's number.
- `certified_metrics(layer)` lists the metrics whose stored hash still matches.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Literal

import sqlglot
import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlglot import exp

Privacy = Literal["none", "personal", "contact", "pay"]
PROTECTED = ("personal", "contact")
# Output columns the compiler writes; a dimension id can't take one of these names.
RESERVED_IDS = frozenset(
    {"value", "period", "numerator", "denominator", "group_size", "per_entity", "per_week"}
)
NAME = re.compile(r"^[a-z][a-z0-9_]*$")


class LayerError(ValueError):
    """The layer file can't be read, or doesn't have the format's structure."""


# --- the format ----------------------------------------------------------------------------------


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, frozen=True)


class Calendar(_Model):
    table: str
    date: str
    week_start: str


class Warehouse(_Model):
    database: str
    schema_: str = Field(alias="schema")
    queryable_prefix: str
    calendar: Calendar
    data_through: dt.date


class PrivacySettings(_Model):
    person_column: str
    min_group_size: int = Field(ge=1)


class Column(_Model):
    name: str
    type: str
    description: str
    privacy: Privacy


class Table(_Model):
    name: str
    layer: Literal["core", "mart"]
    description: str
    primary_key: list[str]
    built_from: list[str] | None = None
    feeds: list[str] | None = None
    columns: list[Column]
    notes: str | None = None


class Join(_Model):
    from_: str = Field(alias="from")
    to: str


class Via(_Model):
    column: str
    attribute: str | None = None


class Value(_Model):
    value: bool | int | float | str
    label: str


class Dimension(_Model):
    id: str
    name: str
    description: str
    synonyms: list[str]
    kind: Literal["category", "number"]
    via: dict[str, Via]
    values: list[Value] | None = None
    sources: dict[str, Any] | None = None


class Time(_Model):
    column: str
    grain: Literal["day", "month"]
    first: dt.date
    last: dt.date


class Per(_Model):
    entity: str
    period: Literal["week"]


class Example(_Model):
    request: dict[str, Any]
    expected: int | float | None = None


class Sources(_Model):
    glossary: str | None = None
    dbt: str | None = None
    tableau: list[str] = []
    columns: list[str] = []


class Certified(_Model):
    by: str
    on: dt.date
    hash: str


class Metric(_Model):
    id: str
    name: str
    description: str
    area: Literal["R1", "R2", "R3", "R4", "R5"]
    unit: Literal["count", "percent", "hours", "days", "usd"]
    synonyms: list[str]
    table: str
    time: Time | None = None
    expression: str | None = None
    numerator: str | None = None
    denominator: str | None = None
    snapshot: Literal["last_period"] | None = None
    per: Per | None = None
    filters: list[str] = []
    dimensions: list[str] = []
    example: Example | None = None
    origin: Literal["glossary", "warehouse", "tableau"]
    sources: Sources = Sources()
    flags: list[str] = []
    certified: Certified | None = None

    @property
    def is_ratio(self) -> bool:
        return self.expression is None


class Layer(_Model):
    version: Literal[1]
    name: str
    description: str
    warehouse: Warehouse
    privacy: PrivacySettings
    tables: list[Table]
    joins: list[Join] = []
    dimensions: list[Dimension] = []
    metrics: list[Metric] = []

    def table(self, name: str) -> Table | None:
        return next((t for t in self.tables if t.name == name), None)

    def dimension(self, dimension_id: str) -> Dimension | None:
        return next((d for d in self.dimensions if d.id == dimension_id), None)

    def metric(self, metric_id: str) -> Metric | None:
        return next((m for m in self.metrics if m.id == metric_id), None)

    def is_queryable(self, table_name: str) -> bool:
        table = self.table(table_name)
        return (
            table is not None
            and table.layer == "mart"
            and table.name.startswith(self.warehouse.queryable_prefix)
        )

    def join_from(self, table: str, column: str, to_table: str) -> Join | None:
        """The join from `table.column` to `to_table`, if the layer has one."""
        return next(
            (
                j
                for j in self.joins
                if j.from_ == f"{table}.{column}" and j.to.split(".", 1)[0] == to_table
            ),
            None,
        )


def column_of(table: Table | None, name: str) -> Column | None:
    if table is None:
        return None
    return next((c for c in table.columns if c.name == name), None)


# --- load and dump -------------------------------------------------------------------------------


def _label(item: Any) -> str | None:
    if isinstance(item, dict):
        for key in ("id", "name", "from", "value"):
            if isinstance(item.get(key), (str, int)):
                return str(item[key])
    return None


def _where(data: Any, loc: tuple) -> str:
    """A pydantic error location, with list positions replaced by the items' ids or names."""
    parts: list[str] = []
    node = data
    for key in loc:
        if isinstance(key, int) and isinstance(node, list) and 0 <= key < len(node):
            node = node[key]
            parts.append(f"[{_label(node) or key}]")
        else:
            node = node.get(key) if isinstance(node, dict) else None
            parts.append(f".{key}" if parts else str(key))
    return "".join(parts) or "the layer"


def _explain(data: Any, error: ValidationError) -> str:
    lines = []
    for item in error.errors()[:5]:
        line = f"{_where(data, item['loc'])}: {item['msg']}"
        if isinstance(item.get("input"), (str, int, float, bool)) or item.get("input") is None:
            line += f" (got {item.get('input')!r})"
        lines.append(line)
    more = len(error.errors()) - len(lines)
    return "; ".join(lines) + (f"; and {more} more" if more > 0 else "")


def from_data(data: Any) -> Layer:
    """A layer from already-parsed YAML or JSON."""
    if not isinstance(data, dict):
        raise LayerError("the layer must be a mapping with version, warehouse, tables, ...")
    try:
        return Layer.model_validate(data)
    except ValidationError as error:
        raise LayerError(_explain(data, error)) from None


def load(path: str | Path) -> Layer:
    """Read a layer file. Raises `LayerError` naming the offending item."""
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text())
    except OSError as error:
        raise LayerError(f"can't read {path}: {error.strerror}") from None
    except yaml.YAMLError as error:
        raise LayerError(f"{path} is not valid YAML: {error}") from None
    return from_data(data)


class _Dumper(yaml.SafeDumper):
    """Block style with indented lists, and no anchors."""

    def ignore_aliases(self, data: Any) -> bool:
        return True

    def increase_indent(self, flow: bool = False, indentless: bool = False) -> None:
        return super().increase_indent(flow, False)


REQUEST_KEYS = ("metric", "group_by", "filters", "time_from", "time_to", "time_grain")


def _canonical(layer: Layer) -> dict[str, Any]:
    data = layer.model_dump(mode="python", by_alias=True, exclude_none=True)
    data["tables"].sort(key=lambda t: t["name"])
    data["joins"].sort(key=lambda j: (j["from"], j["to"]))
    data["dimensions"].sort(key=lambda d: d["id"])
    for dimension in data["dimensions"]:
        dimension["via"] = dict(sorted(dimension["via"].items()))
        if "values" in dimension:
            dimension["values"].sort(key=lambda v: (str(v["value"]), v["label"]))
    data["metrics"].sort(key=lambda m: m["id"])
    for metric in data["metrics"]:
        metric.setdefault("certified", None)
        if "example" in metric:
            request = metric["example"]["request"]
            ordered = {k: request[k] for k in REQUEST_KEYS if k in request}
            ordered.update({k: v for k, v in request.items() if k not in ordered})
            metric["example"]["request"] = ordered
    return data


def dump(layer: Layer) -> str:
    """The canonical text of a layer, ending with a newline."""
    return yaml.dump(
        _canonical(layer),
        Dumper=_Dumper,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=100,
    )


# --- reading SQL fragments -----------------------------------------------------------------------


ANSI = re.compile(r"\x1b\[[0-9;]*m")
STATEMENTS = (exp.Query, exp.DDL, exp.DML, exp.Command, exp.Block)


def error_text(error: Exception) -> str:
    """A sqlglot error as one plain line, without the terminal's colour codes."""
    if isinstance(error, sqlglot.errors.ParseError) and error.errors:
        first = error.errors[0]
        text = f"{first['description']} (line {first['line']}, column {first['col']})"
    else:
        text = str(error)
    lines = ANSI.sub("", text).strip().splitlines()
    return lines[0] if lines else type(error).__name__


def parse_fragment(text: str) -> exp.Expression:
    """One SQL expression or predicate, in the Snowflake dialect. Raises a sqlglot ParseError
    for anything else: an empty text, several statements (`;`), or a statement of any kind."""
    if not isinstance(text, str) or not text.strip():
        raise sqlglot.errors.ParseError("an empty expression")
    trees = sqlglot.parse(text, read="snowflake")
    if len(trees) != 1 or trees[0] is None:
        raise sqlglot.errors.ParseError("one expression only, not several statements (;)")
    try:  # sqlglot's expression grammar only: no statement parses this way
        tree = sqlglot.parse_one(text, read="snowflake", into=exp.Condition)
    except sqlglot.errors.ParseError:
        raise sqlglot.errors.ParseError(
            f"an expression, not a statement ({trees[0].key})"
        ) from None
    if isinstance(tree, STATEMENTS) or tree.find(*STATEMENTS[1:]) is not None:
        raise sqlglot.errors.ParseError(f"an expression, not a statement ({tree.key})")
    return tree


def lower_identifiers(tree: exp.Expression) -> exp.Expression:
    """The tree with unquoted names in lower case, as the layer writes them."""
    return tree.transform(
        lambda node: (
            exp.Identifier(this=node.name.lower(), quoted=False)
            if isinstance(node, exp.Identifier) and not node.quoted
            else node
        )
    )


def canonical_fragment(text: str) -> str:
    """An expression's canonical text: sqlglot's Snowflake form with unquoted names in lower
    case, so spacing and letter case don't change it. The text as written when it doesn't parse."""
    try:
        tree = parse_fragment(text)
    except sqlglot.errors.SqlglotError:
        return text
    return lower_identifiers(tree).sql(dialect="snowflake")


def columns_in(text: str) -> list[str]:
    """The column names an expression reads, in order of first use (lower case)."""
    seen: dict[str, None] = {}
    for column in parse_fragment(text).find_all(exp.Column):
        seen.setdefault(column.name.lower(), None)
    return list(seen)


def computation(metric: Metric) -> list[tuple[str, str]]:
    """The metric's aggregate expressions, as (field, text)."""
    fields = [("expression", metric.expression)]
    fields += [("numerator", metric.numerator), ("denominator", metric.denominator)]
    return [(name, text) for name, text in fields if text is not None]


def metric_columns(layer: Layer, metric: Metric) -> list[str]:
    """Every column of the metric's table that its computation, filters, time and entity read."""
    names: dict[str, None] = {}
    for _, text in computation(metric):
        names.update(dict.fromkeys(_safe_columns(text)))
    for text in metric.filters:
        names.update(dict.fromkeys(_safe_columns(text)))
    if metric.time is not None:
        names.setdefault(metric.time.column, None)
    if metric.per is not None:
        names.setdefault(metric.per.entity, None)
    return list(names)


def _safe_columns(text: str) -> list[str]:
    try:
        return columns_in(text)
    except sqlglot.errors.SqlglotError:
        return []


def is_pay_metric(layer: Layer, metric: Metric) -> bool:
    table = layer.table(metric.table)
    return any(
        (column := column_of(table, name)) is not None and column.privacy == "pay"
        for name in metric_columns(layer, metric)
    )


def path_end(layer: Layer, via: Via, table: str) -> tuple[str, str]:
    """The (table, column) a dimension path ends at."""
    if via.attribute is None:
        return table, via.column
    dim_table, _, column = via.attribute.partition(".")
    return dim_table, column


# --- validate ------------------------------------------------------------------------------------

NUMERIC_TYPES = (
    "NUMBER",
    "DECIMAL",
    "NUMERIC",
    "INT",
    "BIGINT",
    "SMALLINT",
    "TINYINT",
    "BYTEINT",
    "FLOAT",
    "DOUBLE",
    "REAL",
)


def type_kind(type_text: str) -> str:
    """`number`, `boolean`, `date`, `timestamp` or `text` for a warehouse column type."""
    base = type_text.strip().upper().split("(", 1)[0].strip()
    if base.startswith(NUMERIC_TYPES):
        return "number"
    if base.startswith("BOOL"):
        return "boolean"
    if base == "DATE":
        return "date"
    if base.startswith("TIMESTAMP") or base == "DATETIME":
        return "timestamp"
    return "text"


def _duplicates(names: list[str]) -> list[str]:
    return sorted(name for name, n in Counter(names).items() if n > 1)


def _split(ref: str) -> tuple[str, str] | None:
    table, dot, column = ref.partition(".")
    return (table, column) if dot and table and column and "." not in column else None


def _check_names(layer: Layer, problems: list[str]) -> None:
    for kind, names in (
        ("table", [t.name for t in layer.tables]),
        ("dimension id", [d.id for d in layer.dimensions]),
        ("metric id", [m.id for m in layer.metrics]),
    ):
        for name in _duplicates(names):
            problems.append(f"duplicate {kind} {name}")
        for name in names:
            if not NAME.match(name):
                problems.append(f"{kind} {name} must be lower case: letters, digits and _")
    for table in layer.tables:
        for name in _duplicates([c.name for c in table.columns]):
            problems.append(f"table {table.name} has the column {name} twice")
        for column in table.columns:
            if column.name != column.name.lower():
                problems.append(f"table {table.name}: column {column.name} must be lower case")
    for dimension in layer.dimensions:
        if dimension.id in RESERVED_IDS:
            problems.append(f"dimension {dimension.id} uses a name the output reserves")


def _check_tables(layer: Layer, problems: list[str]) -> None:
    known = {t.name for t in layer.tables}
    for table in layer.tables:
        names = {c.name for c in table.columns}
        for key in table.primary_key:
            if key not in names:
                problems.append(f"table {table.name}: primary key column {key} is not a column")
        for field, refs in (("built_from", table.built_from), ("feeds", table.feeds)):
            for ref in refs or []:
                if ref not in known:
                    problems.append(f"table {table.name}: {field} names unknown table {ref}")
    calendar = layer.warehouse.calendar
    cal_table = layer.table(calendar.table)
    if cal_table is None:
        problems.append(f"the calendar table {calendar.table} is not in the layer")
    else:
        if not layer.is_queryable(calendar.table):
            problems.append(f"the calendar table {calendar.table} is not a queryable mart")
        for column in (calendar.date, calendar.week_start):
            if column_of(cal_table, column) is None:
                problems.append(f"the calendar table {calendar.table} has no column {column}")


def _check_joins(layer: Layer, problems: list[str]) -> None:
    pairs = [(j.from_, j.to.split(".", 1)[0]) for j in layer.joins]
    for pair in _duplicates([f"{a} -> {b}" for a, b in pairs]):
        problems.append(f"more than one join {pair}")
    for join in layer.joins:
        name = f"join {join.from_} -> {join.to}"
        ends = [_split(join.from_), _split(join.to)]
        if None in ends:
            problems.append(f"{name}: both ends must be written table.column")
            continue
        for table_name, column_name in ends:
            table = layer.table(table_name)
            if table is None:
                problems.append(f"{name}: unknown table {table_name}")
            elif column_of(table, column_name) is None:
                problems.append(f"{name}: unknown column {table_name}.{column_name}")
        to_table, to_column = ends[1]
        table = layer.table(to_table)
        if table is not None and table.primary_key != [to_column]:
            problems.append(
                f"{name}: {to_table}.{to_column} is not the whole primary key of {to_table}"
            )


def _check_dimensions(layer: Layer, problems: list[str]) -> None:
    for dimension in layer.dimensions:
        name = f"dimension {dimension.id}"
        if not dimension.synonyms:
            problems.append(f"{name} needs at least one synonym")
        if not dimension.via:
            problems.append(f"{name} has no path (via) to any table")
        if dimension.values is not None:
            if dimension.kind != "category":
                problems.append(f"{name} lists values but is not a category")
            for value in _duplicates([str(v.value) for v in dimension.values]):
                problems.append(f"{name} lists the value {value} twice")
        for table_name, via in dimension.via.items():
            table = layer.table(table_name)
            if table is None:
                problems.append(f"{name}: path for unknown table {table_name}")
                continue
            if column_of(table, via.column) is None:
                problems.append(f"{name}: {table_name} has no column {via.column}")
                continue
            end = (table, column_of(table, via.column))
            if via.attribute is not None:
                ref = _split(via.attribute)
                attr_table = layer.table(ref[0]) if ref else None
                attr_column = column_of(attr_table, ref[1]) if ref else None
                if attr_column is None:
                    problems.append(f"{name}: unknown attribute {via.attribute}")
                    continue
                if layer.join_from(table_name, via.column, attr_table.name) is None:
                    problems.append(
                        f"{name}: no join from {table_name}.{via.column} to {attr_table.name}"
                    )
                if not layer.is_queryable(attr_table.name):
                    problems.append(f"{name}: attribute table {attr_table.name} is not queryable")
                key = column_of(table, via.column)
                if key.privacy != "none":
                    problems.append(
                        f"{name} joins through the {key.privacy} column {table_name}.{via.column}"
                    )
                end = (attr_table, attr_column)
            end_table, end_column = end
            if end_column.privacy != "none":
                problems.append(
                    f"{name} ends at the {end_column.privacy} column "
                    f"{end_table.name}.{end_column.name}"
                )
            if dimension.kind == "number" and type_kind(end_column.type) != "number":
                problems.append(
                    f"{name} is a number but {end_table.name}.{end_column.name} is not numeric"
                )


def _check_expression(
    name: str, field: str, text: str, table: Table, aggregate: bool, problems: list[str]
) -> list[str]:
    """Problems with one expression; returns the columns it reads."""
    try:
        tree = parse_fragment(text)
    except sqlglot.errors.SqlglotError as error:
        problems.append(f"{name}: its {field} doesn't parse ({error_text(error)})")
        return []
    if isinstance(tree, exp.Query) or tree.find(exp.Query) is not None:
        problems.append(f"{name}: its {field} must not contain a query")
    read = []
    for column in tree.find_all(exp.Column):
        if column.table and column.table.lower() != table.name:
            problems.append(f"{name}: its {field} reads another table ({column.sql()})")
        if column_of(table, column.name.lower()) is None:
            problems.append(f"{name}: unknown column {column.name} in its {field} ({table.name})")
        read.append(column.name.lower())
        inside = column.find_ancestor(exp.AggFunc) is not None
        if aggregate and not inside:
            problems.append(f"{name}: column {column.name} in its {field} is not aggregated")
    if tree.find(exp.Window) is not None:
        problems.append(f"{name}: its {field} must not use a window function (over)")
    if not aggregate and tree.find(exp.AggFunc) is not None:
        problems.append(f"{name}: its {field} must not aggregate")
    if not aggregate and not _is_predicate(tree, table):
        problems.append(f"{name}: its {field} is not a true-or-false condition")
    if aggregate and tree.find(exp.AggFunc) is None:
        problems.append(f"{name}: its {field} must be an aggregate")
    return read


def _is_predicate(tree: exp.Expression, table: Table) -> bool:
    """True for a condition: a comparison, IS, IN, BETWEEN, LIKE, AND, OR, NOT, TRUE or FALSE,
    or a boolean column."""
    if isinstance(tree, (exp.Paren, exp.Not)):
        return _is_predicate(tree.this, table)
    if isinstance(tree, exp.Connector):
        return _is_predicate(tree.left, table) and _is_predicate(tree.right, table)
    if isinstance(tree, (exp.Predicate, exp.Boolean)):
        return True
    if isinstance(tree, exp.Column):
        column = column_of(table, tree.name.lower())
        return column is None or type_kind(column.type) == "boolean"  # unknown: reported apart
    return False


def _check_metric(layer: Layer, metric: Metric, problems: list[str]) -> bool:
    """Problems with one metric; returns True when it is sound enough to compile."""
    before = len(problems)
    name = f"metric {metric.id}"
    if not metric.synonyms:
        problems.append(f"{name} needs at least one synonym")
    table = layer.table(metric.table)
    if table is None:
        problems.append(f"{name} reads unknown table {metric.table}")
    elif not layer.is_queryable(metric.table):
        problems.append(
            f"{name} reads {metric.table}, which is not a queryable mart "
            f"(layer mart, name starting {layer.warehouse.queryable_prefix})"
        )
    if metric.expression is not None and (metric.numerator or metric.denominator):
        problems.append(f"{name} has both an expression and a numerator or denominator")
    elif metric.expression is None:
        if metric.numerator is None and metric.denominator is None:
            problems.append(f"{name} has neither an expression nor a numerator and denominator")
        elif metric.denominator is None:
            problems.append(f"{name} has a numerator but no denominator")
        elif metric.numerator is None:
            problems.append(f"{name} has a denominator but no numerator")
    if metric.snapshot is not None and metric.time is None:
        problems.append(f"{name} is a snapshot but has no time column")
    if metric.per is not None:
        if metric.time is None or metric.time.grain != "day":
            problems.append(f"{name} is two-step by week, so it needs a day time column")
        if metric.expression is None:
            problems.append(f"{name} is two-step, so it needs an expression, not a ratio")
        if metric.snapshot is not None:
            problems.append(f"{name} can't be both a snapshot and two-step")
    for dimension_id in _duplicates(metric.dimensions):
        problems.append(f"{name} lists the dimension {dimension_id} twice")
    for dimension_id in metric.dimensions:
        dimension = layer.dimension(dimension_id)
        if dimension is None:
            problems.append(f"{name} lists unknown dimension {dimension_id}")
        elif metric.table not in dimension.via:
            problems.append(
                f"dimension {dimension_id} has no path for {metric.table}, the table of {name}"
            )
    if table is None:
        return False
    read: list[str] = []
    for field, text in computation(metric):
        read += _check_expression(name, field, text, table, True, problems)
    for text in metric.filters:
        read += _check_expression(name, f"filter '{text}'", text, table, False, problems)
    if metric.time is not None:
        column = column_of(table, metric.time.column)
        if column is None:
            problems.append(f"{name}: time column {metric.time.column} is not in {table.name}")
        elif type_kind(column.type) not in ("date", "timestamp"):
            problems.append(f"{name}: time column {metric.time.column} is not a date")
        if metric.time.first > metric.time.last:
            problems.append(f"{name}: its time starts after it ends")
    if metric.per is not None and column_of(table, metric.per.entity) is None:
        problems.append(f"{name}: per entity {metric.per.entity} is not a column of {table.name}")
    if metric.time is not None:
        read.append(metric.time.column)
    if metric.per is not None:
        read.append(metric.per.entity)
    for column_name in dict.fromkeys(read):
        column = column_of(table, column_name)
        if column is not None and column.privacy in PROTECTED:
            problems.append(f"{name} reads the {column.privacy} column {column_name}")
    if is_pay_metric(layer, metric):
        if column_of(table, layer.privacy.person_column) is None:
            problems.append(
                f"{name} reads pay but {table.name} has no {layer.privacy.person_column} column"
            )
        if metric.per is not None:
            problems.append(f"{name} reads pay, and two-step pay metrics are not supported")
    return len(problems) == before


def _check_example(layer: Layer, metric: Metric, problems: list[str], compile_it: bool) -> None:
    from semantic_mcp import compiler

    if metric.example is None:
        return
    name = f"metric {metric.id}"
    if metric.example.request.get("metric") != metric.id:
        problems.append(f"{name}: its example asks for another metric")
        return
    if not compile_it:
        return
    try:
        compiler.compile(layer, metric.example.request, enforce_privacy=False)
    except (compiler.RequestError, LayerError, sqlglot.errors.SqlglotError) as error:
        problems.append(f"{name}: its example request doesn't compile ({error})")


def validate(layer: Layer) -> list[str]:
    """Every problem with the layer, each a sentence naming the item. Empty when sound."""
    problems: list[str] = []
    _check_names(layer, problems)
    _check_tables(layer, problems)
    _check_joins(layer, problems)
    _check_dimensions(layer, problems)
    sound_layer = not problems
    for metric in layer.metrics:
        sound = _check_metric(layer, metric, problems)
        _check_example(layer, metric, problems, compile_it=sound and sound_layer)
    return problems


# --- certification -------------------------------------------------------------------------------


def _resolved_path(layer: Layer, dimension_id: str, table: str) -> dict[str, Any] | None:
    dimension = layer.dimension(dimension_id)
    via = None if dimension is None else dimension.via.get(table)
    if via is None:
        return None
    path: dict[str, Any] = {"column": via.column, "attribute": via.attribute}
    if via.attribute is not None:
        join = layer.join_from(table, via.column, via.attribute.split(".", 1)[0])
        path["join"] = None if join is None else [join.from_, join.to]
    return path


def _columns_read(layer: Layer, metric: Metric) -> dict[str, str | None]:
    """`table.column` → privacy, for every column the metric and its dimension paths read."""
    refs = [(metric.table, name) for name in metric_columns(layer, metric)]
    for dimension_id in metric.dimensions:
        dimension = layer.dimension(dimension_id)
        via = None if dimension is None else dimension.via.get(metric.table)
        if via is not None:
            refs.append((metric.table, via.column))
            if via.attribute is not None:
                refs.append(path_end(layer, via, metric.table))
    out: dict[str, str | None] = {}
    for table_name, column_name in refs:
        column = column_of(layer.table(table_name), column_name)
        out[f"{table_name}.{column_name}"] = None if column is None else column.privacy
    return dict(sorted(out.items()))


def _example_sql(layer: Layer, metric: Metric) -> str | None:
    from semantic_mcp import compiler

    if metric.example is None:
        return None
    try:
        return compiler.compile(layer, metric.example.request, enforce_privacy=False)
    except (compiler.RequestError, LayerError, sqlglot.errors.SqlglotError) as error:
        return f"error: {error}"


def metric_hash(layer: Layer, metric_id: str) -> str:
    """`sha256:<hex>` over everything that makes the metric's number (semantic/README.md,
    "Certifications"). The example's SQL is compiled with privacy off, as the review page shows
    it; the privacy rule's inputs are hashed directly (column privacy, `min_group_size`)."""
    metric = layer.metric(metric_id)
    if metric is None:
        raise LayerError(f"unknown metric {metric_id}")
    computed = metric.model_dump(
        mode="json",
        include={
            "table",
            "time",
            "expression",
            "numerator",
            "denominator",
            "snapshot",
            "per",
            "filters",
            "unit",
        },
    )
    for field in ("expression", "numerator", "denominator"):
        if computed[field] is not None:
            computed[field] = canonical_fragment(computed[field])
    computed["filters"] = [canonical_fragment(text) for text in computed["filters"]]
    payload = {
        "metric": computed,
        "dimensions": {
            d: _resolved_path(layer, d, metric.table) for d in sorted(set(metric.dimensions))
        },
        "privacy_of_columns": _columns_read(layer, metric),
        "calendar": layer.warehouse.calendar.model_dump(mode="json"),
        "min_group_size": layer.privacy.min_group_size,
        "example_sql": _example_sql(layer, metric),
    }
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def certified_metrics(layer: Layer) -> list[str]:
    """The ids of the metrics whose stored certification hash matches the layer, sorted."""
    return sorted(
        m.id
        for m in layer.metrics
        if m.certified is not None and m.certified.hash == metric_hash(layer, m.id)
    )
