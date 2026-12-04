"""The SQL compiler: one metric request in, one SELECT out (semantic/README.md, "Requests" and
"How the compiler reads a request").

`compile(layer, request, enforce_privacy=True)` returns the SQL in sqlglot's canonical Snowflake
form, with unqualified table names; it runs on Snowflake and on DuckDB. The same request always
gives the same bytes. A bad request raises `RequestError`; one the privacy rule refuses raises its
subclass `PrivacyRefused`.

`main(argv)` is `semantic-mcp compile`: it prints the SQL, with privacy on.
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import sqlglot
from sqlglot import exp

from semantic_mcp.layer import (
    Dimension,
    Layer,
    LayerError,
    Metric,
    column_of,
    error_text,
    is_pay_metric,
    load,
    lower_identifiers,
    parse_fragment,
    path_end,
    type_kind,
)

GRAINS = ("day", "week", "month", "quarter", "year")
OPS = ("eq", "in", "not_in", "between", "gte", "lte")
NUMBER_OPS = ("between", "gte", "lte")
FACT, CALENDAR = "f", "c"
REQUEST_FIELDS = ("metric", "group_by", "filters", "time_from", "time_to", "time_grain")


class RequestError(ValueError):
    """The request can't be compiled: an unknown metric, dimension, value, op, grain or range."""


class PrivacyRefused(RequestError):
    """A pay metric asked for by person."""


# --- reading the request -------------------------------------------------------------------------


@dataclass(frozen=True)
class Filter:
    dimension: str
    op: str
    values: tuple[Any, ...]


@dataclass(frozen=True)
class Request:
    metric: Metric
    group_by: tuple[str, ...]
    filters: tuple[Filter, ...]
    time_from: dt.date | None
    time_to: dt.date | None
    time_grain: str | None


def _date(value: Any, field: str) -> dt.date | None:
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        try:
            return dt.date.fromisoformat(value.strip())
        except ValueError:
            pass
    raise RequestError(f"{field} must be a date written YYYY-MM-DD, not {value!r}")


def _closest(word: str, choices: list[str]) -> str | None:
    lowered = {c.lower(): c for c in choices}
    found = difflib.get_close_matches(word.lower(), list(lowered), n=1, cutoff=0.0)
    return lowered[found[0]] if found else None


def _metric(layer: Layer, metric_id: Any) -> Metric:
    if not isinstance(metric_id, str) or not metric_id:
        raise RequestError("metric must be a metric id (text)")
    metric = layer.metric(metric_id)
    if metric is None:
        hint = _closest(metric_id, [m.id for m in layer.metrics])
        raise RequestError(
            f"unknown metric '{metric_id}'" + (f"; did you mean '{hint}'?" if hint else "")
        )
    return metric


def _dimension(layer: Layer, metric: Metric, dimension_id: Any) -> Dimension:
    if not isinstance(dimension_id, str):
        raise RequestError(f"a dimension must be an id (text), not {dimension_id!r}")
    dimension = layer.dimension(dimension_id)
    if dimension is None or dimension_id not in metric.dimensions:
        allowed = ", ".join(metric.dimensions) or "none"
        what = "unknown dimension" if dimension is None else "dimension"
        raise RequestError(
            f"{what} '{dimension_id}' is not available for {metric.id}; it allows: {allowed}"
        )
    if metric.table not in dimension.via:
        raise LayerError(f"dimension {dimension_id} has no path for {metric.table}")
    return dimension


def _end_column(layer: Layer, metric: Metric, dimension: Dimension):
    table_name, column_name = path_end(layer, dimension.via[metric.table], metric.table)
    column = column_of(layer.table(table_name), column_name)
    if column is None:
        raise LayerError(
            f"dimension {dimension.id}: {table_name}.{column_name} is not in the layer"
        )
    return column


def _typed(value: Any, kind: str, dimension: Dimension) -> Any:
    """A filter value as its column's type, or RequestError."""
    if isinstance(value, (list, dict, tuple, set)) or value is None:
        raise RequestError(f"a value for {dimension.id} must be one value, not {value!r}")
    if kind == "number":
        if isinstance(value, bool):
            raise RequestError(f"{dimension.id} takes numbers, not {value!r}")
        if isinstance(value, str):
            try:
                value = float(value.strip()) if any(c in value for c in ".eE") else int(value)
            except ValueError:
                raise RequestError(f"{dimension.id} takes numbers, not {value!r}") from None
        if isinstance(value, float) and not math.isfinite(value):
            raise RequestError(f"{dimension.id} takes finite numbers, not {value!r}")
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return value
    if kind == "boolean":
        if isinstance(value, str) and value.strip().lower() in ("true", "false"):
            return value.strip().lower() == "true"
        if isinstance(value, bool):
            return value
        raise RequestError(f"{dimension.id} takes true or false, not {value!r}")
    if kind in ("date", "timestamp"):
        return _date(str(value) if isinstance(value, bool) else value, dimension.id)
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value)
    # Snowflake and DuckDB escape these differently, so the literal could mean two things.
    if "'" in text or "\\" in text:
        raise RequestError("a text value can't contain a quote or a backslash")
    return text


def _check_value(dimension: Dimension, value: Any) -> None:
    if dimension.kind != "category" or dimension.values is None:
        return
    allowed = [v.value for v in dimension.values]
    if value in allowed or str(value) in [str(v) for v in allowed]:
        return
    scored = []
    for item in dimension.values:
        for text in (str(item.value), item.label):
            ratio = difflib.SequenceMatcher(None, str(value).lower(), text.lower()).ratio()
            scored.append((-ratio, str(item.value)))
    hint = min(scored)[1] if scored else None
    raise RequestError(
        f"unknown value '{value}' for {dimension.id}"
        + (f"; did you mean '{hint}'?" if hint else "")
    )


def _filter(layer: Layer, metric: Metric, raw: Any) -> tuple[Dimension, Filter]:
    if not isinstance(raw, dict) or set(raw) - {"dimension", "op", "values"}:
        raise RequestError("each filter must be {dimension, op, values}")
    dimension = _dimension(layer, metric, raw.get("dimension"))
    op = raw.get("op")
    if op not in OPS:
        raise RequestError(f"op must be one of {', '.join(OPS)}, not {op!r}")
    values = raw.get("values")
    if not isinstance(values, (list, tuple)):
        raise RequestError(f"the values of a filter on {dimension.id} must be a list")
    wanted = {"eq": (1, 1), "gte": (1, 1), "lte": (1, 1), "between": (2, 2)}.get(op, (1, None))
    if len(values) < wanted[0] or (wanted[1] is not None and len(values) > wanted[1]):
        count = "two values" if op == "between" else "one value" if wanted[1] else "values"
        raise RequestError(f"op {op} on {dimension.id} takes {count}")
    if op in NUMBER_OPS and dimension.kind != "number":
        raise RequestError(f"op {op} needs a number dimension; {dimension.id} is a category")
    return dimension, Filter(dimension.id, op, tuple(values))


def _privacy(layer: Layer, metric: Metric, dimension: Dimension, enforce: bool) -> None:
    if not enforce or not is_pay_metric(layer, metric):
        return
    _, column = path_end(layer, dimension.via[metric.table], metric.table)
    if column == layer.privacy.person_column:
        raise PrivacyRefused(
            f"{metric.id} reads pay, so it can't be grouped or filtered by a person "
            f"({dimension.id})"
        )


def _sort_key(value: Any) -> tuple[int, float, str]:
    """Numbers in numeric order, then text and dates in text order."""
    if isinstance(value, (bool, int, float)):
        return (0, float(value), "")
    return (1, 0.0, str(value))


def _read(layer: Layer, request: Any, enforce_privacy: bool) -> Request:
    if not isinstance(request, dict):
        raise RequestError("a request must be a mapping with at least a metric")
    unknown = sorted(map(str, set(request) - set(REQUEST_FIELDS)))
    if unknown:
        raise RequestError(f"unknown request field(s): {', '.join(unknown)}")
    metric = _metric(layer, request.get("metric"))

    group_by = request.get("group_by") or []
    if not isinstance(group_by, (list, tuple)):
        raise RequestError("group_by must be a list of dimension ids")
    for dimension_id in group_by:
        _privacy(layer, metric, _dimension(layer, metric, dimension_id), enforce_privacy)
    if len(set(group_by)) != len(group_by):
        raise RequestError("group_by lists a dimension twice")

    raw_filters = request.get("filters") or []
    if not isinstance(raw_filters, (list, tuple)):
        raise RequestError("filters must be a list of {dimension, op, values}")
    filters: set[Filter] = set()
    for raw in raw_filters:
        dimension, item = _filter(layer, metric, raw)
        _privacy(layer, metric, dimension, enforce_privacy)
        kind = type_kind(_end_column(layer, metric, dimension).type)
        values = [_typed(v, kind, dimension) for v in item.values]
        for value in values:
            _check_value(dimension, value)
        op = item.op
        if op in ("in", "not_in"):
            values = sorted(set(values), key=_sort_key)
            if len(values) == 1:
                op = "eq" if op == "in" else "ne"
        elif op == "between":
            values = sorted(values)
        filters.add(Filter(item.dimension, op, tuple(values)))

    time_from = _date(request.get("time_from"), "time_from")
    time_to = _date(request.get("time_to"), "time_to")
    grain = request.get("time_grain")
    if grain is not None and grain not in GRAINS:
        raise RequestError(f"time_grain must be one of {', '.join(GRAINS)}, not {grain!r}")
    if metric.time is None and (time_from or time_to or grain):
        raise RequestError(f"{metric.id} has no time column, so it takes no time range or grain")
    if time_from and time_to and time_from > time_to:
        raise RequestError(f"time_from {time_from} is after time_to {time_to}")
    if grain is not None:
        allowed = allowed_grains(metric)
        if grain not in allowed:
            raise RequestError(
                f"{metric.id} can't be grouped by {grain}; its grains are: {', '.join(allowed)}"
            )
    return Request(
        metric=metric,
        group_by=tuple(group_by),
        filters=tuple(sorted(filters, key=lambda f: (f.dimension, f.op, repr(f.values)))),
        time_from=time_from,
        time_to=time_to,
        time_grain=grain,
    )


def allowed_grains(metric: Metric) -> tuple[str, ...]:
    """The time grains a request for this metric may ask for."""
    if metric.time is None:
        return ()
    if metric.per is not None:
        return ("week", "month", "quarter", "year")
    if metric.time.grain == "day":
        return GRAINS
    return ("month", "quarter", "year")


# --- dates ---------------------------------------------------------------------------------------

MONTHS_IN = {"month": 1, "quarter": 3, "year": 12}


def _add_months(day: dt.date, months: int) -> dt.date:
    index = day.year * 12 + day.month - 1 + months
    return dt.date(index // 12, index % 12 + 1, 1)


def _bucket_start(day: dt.date, grain: str) -> dt.date:
    if grain == "day":
        return day
    step = MONTHS_IN[grain]
    return dt.date(day.year, (day.month - 1) // step * step + 1, 1)


def _next_bucket(start: dt.date, grain: str) -> dt.date:
    if grain == "day":
        return start + dt.timedelta(days=1)
    return _add_months(start, MONTHS_IN[grain])


def _month_range(time_from: dt.date | None, time_to: dt.date | None):
    """The first and last month start between two dates (None for an open end)."""
    first = None
    if time_from is not None:
        first = time_from if time_from.day == 1 else _add_months(time_from, 1)
    last = None if time_to is None else time_to.replace(day=1)
    return first, last


def _period_range(metric: Metric, request: Request):
    """The first and last period (of the metric's time grain) the range picks, open ends None."""
    if metric.time.grain == "month":
        lo, hi = _month_range(request.time_from, request.time_to)
    else:
        lo, hi = request.time_from, request.time_to
    if lo is not None and hi is not None and lo > hi:
        raise RequestError(
            f"the range {request.time_from} to {request.time_to} holds no "
            f"{metric.time.grain} start; {metric.id} is counted by whole {metric.time.grain}s"
        )
    return lo, hi


def _snapshot_periods(metric: Metric, request: Request) -> list[dt.date]:
    """The last period of each output time bucket, after clamping the range to `time.last`."""
    time = metric.time
    lo, hi = _period_range(metric, request)
    lo = time.first if lo is None else max(lo, time.first)
    hi = time.last if hi is None else min(hi, time.last)
    if lo > hi:
        raise RequestError(
            f"{metric.id} has data from {time.first} to {time.last}; "
            f"the range {request.time_from} to {request.time_to} holds none of it"
        )
    grain = request.time_grain
    if grain is None:
        return [hi]
    periods = []
    start = _bucket_start(lo, grain)
    while start <= hi:
        end = _next_bucket(start, grain)
        last = _add_months(end, -1) if time.grain == "month" else end - dt.timedelta(days=1)
        last = min(last, hi)
        if last >= lo:
            periods.append(last)
        start = end
    return periods


# --- writing SQL ---------------------------------------------------------------------------------


def _literal(value: Any) -> str:
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return exp.Literal.number(value).sql(dialect="snowflake")
    if isinstance(value, dt.date):
        return f"CAST('{value.isoformat()}' AS DATE)"
    return exp.Literal.string(str(value)).sql(dialect="snowflake")


def _between(column: str, lo: Any, hi: Any) -> list[str]:
    if lo is not None and lo == hi:
        return [f"{column} = {_literal(lo)}"]
    if lo is not None and hi is not None:
        return [f"{column} BETWEEN {_literal(lo)} AND {_literal(hi)}"]
    if lo is not None:
        return [f"{column} >= {_literal(lo)}"]
    if hi is not None:
        return [f"{column} <= {_literal(hi)}"]
    return []


def _condition(target: str, item: Filter) -> str:
    values = [_literal(v) for v in item.values]
    if item.op == "eq":
        return f"{target} = {values[0]}"
    if item.op == "ne":  # a one-value not_in: keeps empty rows too
        return f"({target} <> {values[0]} OR {target} IS NULL)"
    if item.op == "in":
        return f"{target} IN ({', '.join(values)})"
    if item.op == "not_in":  # keeps rows where the dimension is empty (semantic/README.md)
        return f"(NOT {target} IN ({', '.join(values)}) OR {target} IS NULL)"
    if item.op == "gte":
        return f"{target} >= {values[0]}"
    if item.op == "lte":
        return f"{target} <= {values[0]}"
    return f"{target} BETWEEN {values[0]} AND {values[1]}"


def _truncated(grain: str, column: str) -> str:
    return f"CAST(DATE_TRUNC('{grain.upper()}', {column}) AS DATE)"


class _Query:
    """The fact table, its joins, and how to name a fact column."""

    def __init__(self, layer: Layer, request: Request) -> None:
        self.layer = layer
        self.metric = metric = request.metric
        dims = [layer.dimension(d) for d in request.group_by]
        dims += [layer.dimension(f.dimension) for f in request.filters]
        self.calendar = metric.per is not None or request.time_grain == "week"
        attributes = sorted(
            {
                (via.column, via.attribute.split(".", 1)[0])
                for via in (d.via[metric.table] for d in dims)
                if via.attribute is not None
            }
        )
        self.aliases = {key: f"j{i}" for i, key in enumerate(attributes, start=1)}
        self.qualified = self.calendar or bool(self.aliases)

    def column(self, name: str) -> str:
        return f"{FACT}.{name}" if self.qualified else name

    def fragment(self, text: str) -> str:
        """A layer expression or predicate over the fact table, qualified when there are joins."""
        try:
            tree = lower_identifiers(parse_fragment(text))
        except sqlglot.errors.SqlglotError as error:
            raise LayerError(
                f"metric {self.metric.id}: can't read {text!r} ({error_text(error)})"
            ) from None
        if self.qualified:
            tree = tree.transform(
                lambda node: (
                    exp.column(node.name, table=FACT) if isinstance(node, exp.Column) else node
                )
            )
        return tree.sql(dialect="snowflake")

    def dimension(self, dimension_id: str) -> str:
        via = self.layer.dimension(dimension_id).via[self.metric.table]
        if via.attribute is None:
            return self.column(via.column)
        table, _, column = via.attribute.partition(".")
        return f"{self.aliases[(via.column, table)]}.{column}"

    def from_clause(self) -> str:
        metric, layer = self.metric, self.layer
        if not self.qualified:
            return f"FROM {metric.table}"
        parts = [f"FROM {metric.table} AS {FACT}"]
        if self.calendar:
            cal = layer.warehouse.calendar
            parts.append(
                f"JOIN {cal.table} AS {CALENDAR} "
                f"ON {CALENDAR}.{cal.date} = {self.column(metric.time.column)}"
            )
        for (column, table), alias in self.aliases.items():
            join = layer.join_from(metric.table, column, table)
            if join is None:
                raise LayerError(f"no join from {metric.table}.{column} to {table}")
            key = join.to.split(".", 1)[1]
            parts.append(f"LEFT JOIN {table} AS {alias} ON {alias}.{key} = {self.column(column)}")
        return " ".join(parts)


def _time_conditions(query: _Query, request: Request) -> list[str]:
    metric = request.metric
    if metric.time is None:
        return []
    column = query.column(metric.time.column)
    if metric.per is not None:
        week = f"{CALENDAR}.{query.layer.warehouse.calendar.week_start}"
        return _between(week, request.time_from, request.time_to)
    if metric.snapshot is None or request.time_grain == metric.time.grain:
        return _between(column, *_period_range(metric, request))
    if request.time_grain == "week":
        cal = query.layer.warehouse.calendar
        lo, hi = metric.time.first, metric.time.last
        lo = max(lo, request.time_from) if request.time_from else lo
        hi = min(hi, request.time_to) if request.time_to else hi
        if lo > hi:
            raise RequestError(
                f"{metric.id} has data from {metric.time.first} to {metric.time.last}; "
                f"the range {request.time_from} to {request.time_to} holds none of it"
            )
        return [
            f"{column} IN (SELECT MAX(s.{cal.date}) FROM {cal.table} AS s "
            f"WHERE s.{cal.date} BETWEEN {_literal(lo)} AND {_literal(hi)} "
            f"GROUP BY s.{cal.week_start})"
        ]
    periods = _snapshot_periods(metric, request)
    if len(periods) == 1:
        return [f"{column} = {_literal(periods[0])}"]
    return [f"{column} IN ({', '.join(_literal(p) for p in periods)})"]


def _period(query: _Query, request: Request, week_column: str | None = None) -> str | None:
    grain = request.time_grain
    if grain is None:
        return None
    if week_column is not None:  # the outer query of a two-step metric
        return week_column if grain == "week" else _truncated(grain, week_column)
    if grain == "week":
        return f"{CALENDAR}.{query.layer.warehouse.calendar.week_start}"
    column = query.column(request.metric.time.column)
    return column if grain == request.metric.time.grain else _truncated(grain, column)


def _values(query: _Query, layer: Layer, metric: Metric, enforce_privacy: bool):
    """The value columns, and the having clause."""
    items = []
    if metric.expression is not None:
        value = query.fragment(metric.expression)
        if metric.unit == "count":
            value = f"COALESCE({value}, 0)"
        items.append(f"{value} AS value")
    else:
        numerator = query.fragment(metric.numerator)
        denominator = query.fragment(metric.denominator)
        items.append(f"{_operand(numerator)} / NULLIF({denominator}, 0) AS value")
        items.append(f"{numerator} AS numerator")
        items.append(f"{denominator} AS denominator")
    having = None
    if is_pay_metric(layer, metric):
        people = f"COUNT(DISTINCT {query.column(layer.privacy.person_column)})"
        items.append(f"{people} AS group_size")
        if enforce_privacy:
            having = f"{people} >= {layer.privacy.min_group_size}"
    return items, having


def _operand(text: str, kinds: tuple[type, ...] = (exp.Binary,)) -> str:
    """The text, in parentheses when it parses as one of `kinds`."""
    return f"({text})" if isinstance(sqlglot.parse_one(text, read="snowflake"), kinds) else text


def _assemble(select: list[str], source: str, where: list[str], keys: int, having=None) -> str:
    sql = f"SELECT {', '.join(select)} {source}"
    if where:
        sql += " WHERE " + " AND ".join(_operand(w, (exp.Or,)) for w in where)
    if keys:
        sql += " GROUP BY " + ", ".join(str(i) for i in range(1, keys + 1))
    if having:
        sql += f" HAVING {having}"
    return sql


def compile(layer: Layer, request: Any, enforce_privacy: bool = True) -> str:  # noqa: A001
    """One SELECT for a metric request, in sqlglot's canonical Snowflake form."""
    read = _read(layer, request, enforce_privacy)
    metric = read.metric
    if not layer.is_queryable(metric.table):
        raise LayerError(f"metric {metric.id} reads {metric.table}, which is not queryable")
    query = _Query(layer, read)
    where = [query.fragment(text) for text in metric.filters]
    where += [_condition(query.dimension(f.dimension), f) for f in read.filters]
    where += _time_conditions(query, read)
    dims = [f"{query.dimension(d)} AS {d}" for d in read.group_by]
    keys = len(dims) + (read.time_grain is not None)

    if metric.per is None:
        period = _period(query, read)
        select = dims + ([f"{period} AS period"] if period else [])
        values, having = _values(query, layer, metric, enforce_privacy)
        sql = _assemble(select + values, query.from_clause(), where, keys, having)
    else:
        week = f"{CALENDAR}.{layer.warehouse.calendar.week_start}"
        inner_select = [f"{query.column(metric.per.entity)} AS per_entity", f"{week} AS per_week"]
        inner_select += dims + [f"{query.fragment(metric.expression)} AS value"]
        inner = _assemble(inner_select, query.from_clause(), where, len(inner_select) - 1)
        period = _period(query, read, week_column="per_week")
        select = list(read.group_by) + ([f"{period} AS period"] if period else [])
        select.append("AVG(value) AS value")
        sql = _assemble(select, f"FROM ({inner}) AS per_entity_week", [], keys)
    if keys:
        sql += " ORDER BY " + ", ".join(str(i) for i in range(1, keys + 1))
    return _canonical(sql, metric.id)


def _one_select(sql: str, metric_id: str) -> exp.Expression:
    try:
        trees = sqlglot.parse(sql, read="snowflake")
    except sqlglot.errors.SqlglotError as error:
        raise LayerError(
            f"metric {metric_id}: its SQL doesn't parse ({error_text(error)})"
        ) from None
    if len(trees) != 1 or not isinstance(trees[0], (exp.Select, exp.Union)):
        raise LayerError(f"metric {metric_id}: its SQL is not exactly one SELECT")
    return trees[0]


def _canonical(sql: str, metric_id: str) -> str:
    """The SQL in sqlglot's canonical Snowflake form, checked to be one SELECT."""
    text = _one_select(sql, metric_id).sql(dialect="snowflake")
    again = _one_select(text, metric_id).sql(dialect="snowflake")
    if again != text:  # pragma: no cover - a sqlglot round trip that doesn't settle
        raise LayerError(f"metric {metric_id}: its SQL is not stable in sqlglot's Snowflake form")
    return text


# --- semantic-mcp compile ------------------------------------------------------------------------


def _parse_filter(text: str) -> dict[str, Any]:
    dimension, eq, rest = text.partition("=")
    op, colon, values = rest.partition(":")
    if not (eq and colon and dimension and op):
        raise RequestError(f"a filter is written DIM=OP:V1,V2, not {text!r}")
    return {"dimension": dimension.strip(), "op": op.strip(), "values": values.split(",")}


def main(argv: list[str] | None = None) -> int:
    """`semantic-mcp compile`: print the SQL for one request, with privacy on."""
    parser = argparse.ArgumentParser(
        prog="semantic-mcp compile",
        description="Print the SQL the server would run for one metric request (privacy on).",
    )
    parser.add_argument("--layer", required=True, type=Path, help="the layer file")
    parser.add_argument("--metric", required=True, help="the metric id")
    parser.add_argument("--by", action="append", default=[], metavar="DIM", help="group by")
    parser.add_argument(
        "--filter", action="append", default=[], metavar="DIM=OP:V1,V2", help="filter"
    )
    parser.add_argument("--from", dest="time_from", metavar="DATE", help="first date")
    parser.add_argument("--to", dest="time_to", metavar="DATE", help="last date")
    parser.add_argument("--grain", choices=GRAINS, help="time grain")
    args = parser.parse_args(argv)
    try:
        request: dict[str, Any] = {"metric": args.metric}
        if args.by:
            request["group_by"] = args.by
        if args.filter:
            request["filters"] = [_parse_filter(text) for text in args.filter]
        for key in ("time_from", "time_to"):
            if getattr(args, key):
                request[key] = getattr(args, key)
        if args.grain:
            request["time_grain"] = args.grain
        print(compile(load(args.layer), request))
    except PrivacyRefused as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    except RequestError as error:
        print(f"bad request: {error}", file=sys.stderr)
        return 1
    except LayerError as error:
        print(f"layer: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
