"""The MCP server: serves the certified layer over stdio (docs/phases/P3.md, "MCP tools").

`semantic-mcp serve [--layer PATH] [--connection NAME | --duckdb DIR ...]`

Four tools, all read-only:
- `list_metrics`: the certified metrics, with their dimensions, grains and time range.
- `describe_metric`: one certified metric in full.
- `query_metric`: one metric request, compiled with privacy on, guarded, run; returns its SQL.
- `run_sql`: one guarded SELECT over the `mart_` tables, labelled ad hoc.

How it stays safe:
- It serves only `layer.certified_metrics`: a metric whose stored hash no longer matches is
  refused as `not certified:`.
- Every statement, compiled or typed by the agent, goes through `guard.check`, and only the SQL
  the guard returns runs. Pay columns are refused in `run_sql`; pay metrics hide every row with
  fewer than `min_group_size` people.
- Every failure is an error result whose text starts `not certified:`, `refused:`,
  `bad request:`, `timeout:` or `too many rows:`, and the server keeps running. An argument a
  tool doesn't take is refused by name, so a typo never silently widens an answer. An answer over
  `MAX_ANSWER_BYTES` of JSON is refused as `too many rows:`.
- Nothing an agent sends is logged: an unexpected error is logged by its type only, and
  sqlglot's logger, which can quote SQL, is silenced.

Startup reads only the layer. The warehouse opens on the first query. While serving, the MCP SDK
(2.3) speaks on a private copy of stdout and points file descriptor 1 at stderr, and the server
points `sys.stdout` at stderr too, so anything the Snowflake connector prints while signing in,
from Python or native code, lands on stderr, never in the protocol.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import decimal
import json
import logging
import math
import os
import sys
import threading
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

from semantic_mcp import compiler, guard, warehouse
from semantic_mcp.layer import (
    Layer,
    LayerError,
    Metric,
    certified_metrics,
    is_pay_metric,
    load,
    path_end,
)

DEFAULT_LAYER = Path("semantic") / "hr.semantic.yml"
DEFAULT_CONNECTION = "solid_hr"
AD_HOC_LABEL = "ad hoc: not a certified metric"
MAX_ANSWER_BYTES = 200_000

NOT_CERTIFIED = "not certified"
REFUSED = "refused"
BAD_REQUEST = "bad request"
TIMEOUT = "timeout"
TOO_MANY_ROWS = "too many rows"

Backend = warehouse.Snowflake | warehouse.DuckDB

logger = logging.getLogger("semantic_mcp.server")


class ToolFailure(Exception):
    """A tool's answer is an error. `str()` is the text the agent sees: `<prefix>: <reason>`."""

    def __init__(self, prefix: str, reason: str) -> None:
        super().__init__(f"{prefix}: {reason}")
        self.prefix = prefix
        self.reason = reason


INSTRUCTIONS = """\
This server answers questions from a certified semantic layer ({name}). Data runs through \
{data_through}.

How to answer:
1. Use the certified metrics first: call list_metrics, then describe_metric for the one that \
fits, then query_metric. Only certified metrics are served; a metric that isn't comes back \
"not certified:".
2. Show the SQL. Every answer returns the SQL that ran; show it with the number, together with \
the notes (always-on filters, periods covered, data_through).
3. A value whose unit is percent is a fraction: 0.06 means 6%. Report it as a percentage.
4. When a question is vague (which metric, which group, which period), ask, or state your \
assumption in the answer.
5. Resolve relative dates such as "last month", "this quarter" or "this year" against \
data_through, not against today's date.
6. Decline individual pay, personal and contact details. Never report one person's pay or pay \
change, name, birth date, address, email, phone or other personal or contact detail. Pay \
metrics hide every group of fewer than {min_group} people for privacy; say so, since a missing \
group may be hidden rather than absent.
7. run_sql is the fallback for questions no certified metric answers: one SELECT over the \
mart_ tables, guarded, read-only, at most 1,000 rows. Write it against the tables and columns \
that list_metrics returns under "tables". Label such an answer "ad hoc: not a certified metric".
8. To explain a change (a jump, a drop, a new trend), read mart_dim_company_event through \
run_sql: it lists the company's events (reorganisations, policy changes, launches) by date.
9. An error starts with "not certified:", "refused:", "bad request:", "timeout:" or \
"too many rows:". Read its reason, then fix the request or tell the user what can't be answered.
"""


# --- values ---------------------------------------------------------------------------------------


def json_value(value: Any) -> Any:
    """One result value as JSON: decimals as floats, dates as ISO text, non-finite numbers as
    null."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, decimal.Decimal):
        value = float(value)
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, (dt.date, dt.datetime, dt.time)):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex()
    return str(value)


def table_result(columns: list[str], rows: list[tuple]) -> dict[str, Any]:
    """`columns` in lower case and `rows` as lists in that order."""
    return {
        "columns": [str(c).lower() for c in columns],
        "rows": [[json_value(v) for v in row] for row in rows],
        "row_count": len(rows),
    }


def _date_text(value: Any) -> dt.date | None:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        try:
            return dt.date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


# --- the service ----------------------------------------------------------------------------------


class Service:
    """The four tools as plain methods: each returns a JSON object or raises `ToolFailure`.

    `open_backend` opens the warehouse; it is called once, on the first statement, under a lock
    that also serialises every statement.
    """

    def __init__(self, layer: Layer, open_backend: Callable[[], Backend]) -> None:
        self.layer = layer
        self.certified = tuple(certified_metrics(layer))
        self.metric_policy = guard.Policy.from_layer(layer, fallback=False)
        self.sql_policy = guard.Policy.from_layer(layer, fallback=True)
        self._open_backend = open_backend
        self._backend: Backend | None = None
        self._lock = threading.Lock()

    # -- helpers

    @property
    def data_through(self) -> str:
        return self.layer.warehouse.data_through.isoformat()

    def instructions(self) -> str:
        return INSTRUCTIONS.format(
            name=self.layer.name,
            data_through=self.data_through,
            min_group=self.layer.privacy.min_group_size,
        )

    def _metric(self, metric_id: Any) -> Metric:
        """A certified metric, or `bad request:` / `not certified:`."""
        if metric_id is None or (isinstance(metric_id, str) and not metric_id.strip()):
            raise ToolFailure(BAD_REQUEST, "metric is required: a metric id from list_metrics")
        if not isinstance(metric_id, str):
            raise ToolFailure(BAD_REQUEST, f"metric must be a metric id (text), not {metric_id!r}")
        metric = self.layer.metric(metric_id)
        if metric is None:
            hint = compiler._closest(metric_id, list(self.certified))
            raise ToolFailure(
                BAD_REQUEST,
                f"unknown metric '{metric_id}'"
                + (f"; did you mean '{hint}'?" if hint else "")
                + " list_metrics lists the certified metrics.",
            )
        if metric.id not in self.certified:
            why = (
                "its certification no longer matches the layer (the metric changed after it "
                "was certified)"
                if metric.certified is not None
                else "it has not been certified"
            )
            raise ToolFailure(
                NOT_CERTIFIED,
                f"{metric.id} is not served because {why}. Use a metric from list_metrics, or "
                "run_sql for an ad hoc answer.",
            )
        return metric

    def _certified(self, metric: Metric) -> dict[str, Any]:
        stamp = metric.certified
        assert stamp is not None  # only certified metrics get here
        return {"by": stamp.by, "on": stamp.on.isoformat(), "hash": stamp.hash}

    def _run(self, sql: str, what: str) -> tuple[list[str], list[tuple]]:
        """Run one checked statement; maps the warehouse's errors to tool errors."""
        with self._lock:
            if self._backend is None:
                try:
                    self._backend = self._open_backend()
                except warehouse.WarehouseError as error:
                    raise ToolFailure(
                        REFUSED, f"the warehouse could not be opened: {error}"
                    ) from None
            try:
                return warehouse.execute(self._backend, sql)
            except warehouse.TooManyRows as error:
                raise ToolFailure(
                    TOO_MANY_ROWS, f"{error}; group or filter more to make it smaller"
                ) from None
            except warehouse.Timeout as error:
                raise ToolFailure(
                    TIMEOUT, f"{error}; ask for less (a shorter range or fewer groups)"
                ) from None
            except warehouse.WarehouseError as error:
                if what == "run_sql":
                    raise ToolFailure(
                        BAD_REQUEST, f"the warehouse could not run it: {error}"
                    ) from None
                raise ToolFailure(REFUSED, f"the warehouse could not run it: {error}") from None

    def _guarded(self, sql: str, policy: guard.Policy) -> str:
        """The SQL the guard returns; any exception from the guard is a refusal."""
        try:
            return guard.check(sql, policy)
        except guard.Refused as error:
            raise ToolFailure(REFUSED, error.reason) from None
        except Exception:
            raise ToolFailure(REFUSED, "the statement could not be checked") from None

    def close(self) -> None:
        with self._lock:
            if self._backend is not None:
                self._backend.close()
                self._backend = None

    # -- tools

    def list_metrics(self) -> dict[str, Any]:
        metrics = []
        for metric_id in self.certified:
            metric = self.layer.metric(metric_id)
            assert metric is not None
            metrics.append(
                {
                    "id": metric.id,
                    "name": metric.name,
                    "area": metric.area,
                    "unit": metric.unit,
                    "description": metric.description,
                    "synonyms": list(metric.synonyms),
                    "dimensions": list(metric.dimensions),
                    "time_grains": list(compiler.allowed_grains(metric)),
                    "first": None if metric.time is None else metric.time.first.isoformat(),
                    "last": None if metric.time is None else metric.time.last.isoformat(),
                }
            )
        return {"metrics": metrics, "tables": self._tables(), "data_through": self.data_through}

    def _tables(self) -> list[dict[str, Any]]:
        """The tables run_sql can read, with the columns it accepts: a column whose name the
        fallback guard protects (personal, contact or pay, in any table) is left out."""
        protected = self.sql_policy.protected_names()
        tables = []
        for table in sorted(self.layer.tables, key=lambda t: t.name):
            if not self.layer.is_queryable(table.name):
                continue
            columns = [
                {"name": c.name, "description": c.description}
                for c in table.columns
                if c.privacy == "none" and c.name.lower() not in protected
            ]
            tables.append(
                {"name": table.name, "description": table.description, "columns": columns}
            )
        return tables

    def describe_metric(self, metric_id: Any) -> dict[str, Any]:
        metric = self._metric(metric_id)
        formula: dict[str, Any]
        if metric.expression is not None:
            formula = {"expression": metric.expression}
        else:
            formula = {
                "numerator": metric.numerator,
                "denominator": metric.denominator,
                "value": "numerator / denominator",
            }
        dimensions = []
        for dimension_id in metric.dimensions:
            dimension = self.layer.dimension(dimension_id)
            if dimension is None:
                continue
            dimensions.append(
                {
                    "id": dimension.id,
                    "name": dimension.name,
                    "description": dimension.description,
                    "synonyms": list(dimension.synonyms),
                    "kind": dimension.kind,
                    "values": None
                    if dimension.values is None
                    else [{"value": v.value, "label": v.label} for v in dimension.values],
                }
            )
        time = None
        if metric.time is not None:
            time = {
                "column": metric.time.column,
                "grain": metric.time.grain,
                "first": metric.time.first.isoformat(),
                "last": metric.time.last.isoformat(),
            }
        return {
            "id": metric.id,
            "name": metric.name,
            "definition": metric.description,
            "area": metric.area,
            "unit": metric.unit,
            "synonyms": list(metric.synonyms),
            "table": metric.table,
            "formula": formula,
            "filters": list(metric.filters),
            "dimensions": dimensions,
            "time": time,
            "time_grains": list(compiler.allowed_grains(metric)),
            "example_request": None
            if metric.example is None
            else metric.example.model_dump(mode="json")["request"],
            "notes": self._metric_notes(metric),
            "certified": self._certified(metric),
            "data_through": self.data_through,
        }

    def query_metric(self, request: dict[str, Any]) -> dict[str, Any]:
        metric = self._metric(request.get("metric"))
        try:
            sql = compiler.compile(self.layer, request, enforce_privacy=True)
        except compiler.PrivacyRefused as error:
            raise ToolFailure(REFUSED, str(error)) from None
        except compiler.RequestError as error:
            raise ToolFailure(BAD_REQUEST, str(error)) from None
        except LayerError as error:
            raise ToolFailure(REFUSED, f"the layer can't compile this request: {error}") from None
        except (ValueError, OverflowError):
            # A date the calendar can't step past, such as 9999-12-31.
            raise ToolFailure(
                BAD_REQUEST,
                f"the dates are out of range (time_from {request.get('time_from')!r}, "
                f"time_to {request.get('time_to')!r}); use dates within the data",
            ) from None
        checked = self._guarded(sql, self.metric_policy)
        columns, rows = self._run(checked, "query_metric")
        result = table_result(columns, rows)
        notes = [
            self._filters_note(metric),
            self._periods_note(metric, request),
            self._data_through_note(),
        ]
        if is_pay_metric(self.layer, metric):
            notes.append(self._privacy_note(empty=result["row_count"] == 0))
        return {
            "metric": metric.id,
            "unit": metric.unit,
            "certified": self._certified(metric),
            "sql": checked,
            **result,
            "notes": notes,
            "data_through": self.data_through,
        }

    def run_sql(self, sql: Any) -> dict[str, Any]:
        if not isinstance(sql, str) or not sql.strip():
            raise ToolFailure(BAD_REQUEST, "sql is required: one SELECT statement as text")
        checked = self._guarded(sql, self.sql_policy)
        columns, rows = self._run(checked, "run_sql")
        return {
            "label": AD_HOC_LABEL,
            "sql": checked,
            **table_result(columns, rows),
            "notes": [
                "Ad hoc: this is not a certified metric; say so when you report it.",
                self._data_through_note(),
            ],
            "data_through": self.data_through,
        }

    # -- notes

    def _data_through_note(self) -> str:
        return (
            f"Data runs through {self.data_through}; read 'last month' and similar against that "
            "date, not today."
        )

    def _privacy_note(self, empty: bool = False) -> str:
        size = self.layer.privacy.min_group_size
        text = (
            f"This metric reads pay: rows covering fewer than {size} distinct people are hidden "
            "for privacy, so a missing group may be hidden rather than absent."
        )
        if empty:
            text += (
                f" No row is shown: nothing matched, or every group had fewer than {size} people."
            )
        return text

    def _filters_note(self, metric: Metric) -> str:
        if not metric.filters:
            return "No always-on filters."
        return "Always-on filters applied: " + "; ".join(metric.filters) + "."

    def _metric_notes(self, metric: Metric) -> list[str]:
        notes = []
        if metric.snapshot is not None and metric.time is not None:
            notes.append(
                f"A snapshot: each time bucket shows the value at its last {metric.time.grain} "
                "in the range, not a sum over the range."
            )
        if metric.per is not None:
            notes.append(
                f"A two-step average: the value is computed per {metric.per.entity} per week, "
                "then averaged."
            )
        if metric.expression is None:
            notes.append("A ratio: answers return its numerator and denominator too.")
        if is_pay_metric(self.layer, metric):
            notes.append(self._privacy_note())
            person = self.layer.privacy.person_column
            for dimension_id in metric.dimensions:
                dimension = self.layer.dimension(dimension_id)
                via = None if dimension is None else dimension.via.get(metric.table)
                if via is not None and path_end(self.layer, via, metric.table)[1] == person:
                    notes.append(
                        f"It can't be grouped or filtered by {dimension_id}: that would show "
                        "one person's pay."
                    )
        notes.append(self._filters_note(metric))
        notes.append(self._data_through_note())
        return notes

    def _periods_note(self, metric: Metric, request: dict[str, Any]) -> str:
        time = metric.time
        if time is None:
            return "This metric has no time column, so it covers all its data."
        asked_from = _date_text(request.get("time_from"))
        asked_to = _date_text(request.get("time_to"))
        lo = max(asked_from, time.first) if asked_from else time.first
        hi = min(asked_to, time.last) if asked_to else time.last
        grain = request.get("time_grain")
        if metric.per is not None:
            text = (
                f"Periods covered: weeks that start from {asked_from or 'the first week'} to "
                f"{asked_to or 'the last week'} (data from {time.first} to {time.last}); the "
                "first and last week may be partial."
            )
        elif time.grain == "month":
            text = f"Periods covered: months that start from {lo} to {hi}."
        else:
            text = f"Periods covered: days from {lo} to {hi}."
        if metric.snapshot is not None:
            try:
                read = compiler._read(self.layer, request, True)
                periods = compiler._snapshot_periods(metric, read) if grain != "week" else []
            except Exception:
                periods = []
            if grain is None and len(periods) == 1:
                text += f" A snapshot, taken at the {time.grain} of {periods[0]}."
            else:
                text += (
                    f" A snapshot: each {grain or 'answer'} shows its last {time.grain} in the "
                    "range, not a sum."
                )
        if grain:
            text += f" One row per {grain} (column period)."
        return text


# --- the MCP server -------------------------------------------------------------------------------


def _ok(data: dict[str, Any]) -> CallToolResult:
    """The answer as one JSON text block and as structured content, or `too many rows:` when its
    JSON is over `MAX_ANSWER_BYTES`. Dates and decimals left in `data` are written as JSON."""
    text = json.dumps(data, ensure_ascii=False, default=json_value)
    if len(text.encode()) > MAX_ANSWER_BYTES:
        raise ToolFailure(
            TOO_MANY_ROWS,
            f"the answer is too large (over {MAX_ANSWER_BYTES:,} bytes); group or filter further",
        )
    return CallToolResult(
        content=[TextContent(type="text", text=text)], structured_content=json.loads(text)
    )


def _error(text: str) -> CallToolResult:
    return CallToolResult(content=[TextContent(type="text", text=text)], is_error=True)


def _answer(tool: str, call: Callable[[], dict[str, Any]]) -> CallToolResult:
    """Run one tool body; every failure becomes an error result with one of the five prefixes."""
    try:
        return _ok(call())
    except ToolFailure as failure:
        return _error(str(failure))
    except Exception as error:  # the server keeps running whatever happens
        logger.error("%s failed unexpectedly: %s", tool, type(error).__name__)
        return _error(f"{REFUSED}: the server hit an unexpected error ({type(error).__name__})")


def _arg(description: str, schema: dict[str, Any]) -> Any:
    """A loosely typed argument: the schema tells the client the type, the server checks it."""
    return Field(default=None, description=description, json_schema_extra=schema)


TEXT: dict[str, Any] = {"type": "string"}
GROUP_BY_SCHEMA: dict[str, Any] = {"type": "array", "items": {"type": "string"}}
FILTERS_SCHEMA: dict[str, Any] = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "dimension": {"type": "string", "description": "A dimension id."},
            "op": {"type": "string", "enum": list(compiler.OPS)},
            "values": {
                "type": "array",
                "items": {"anyOf": [{"type": "string"}, {"type": "number"}, {"type": "boolean"}]},
                "description": "Values from describe_metric; two for between.",
            },
        },
        "required": ["dimension", "op", "values"],
    },
}
GRAIN_SCHEMA: dict[str, Any] = {"type": "string", "enum": list(compiler.GRAINS)}

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True)


class _Server(MCPServer):
    """MCPServer that refuses an argument a tool doesn't take, instead of dropping it: a typo
    such as `filter` for `filters` must not silently answer for the whole company."""

    async def call_tool(
        self, name: str, arguments: dict[str, Any], context: Any = None
    ) -> CallToolResult | Any:
        tool = next((t for t in await self.list_tools() if t.name == name), None)
        if tool is not None and isinstance(arguments, dict):
            known = list((tool.input_schema or {}).get("properties", {}))
            unknown = [str(key) for key in arguments if key not in known]
            if unknown:
                takes = f"the arguments are {', '.join(known)}" if known else "it takes none"
                return _error(f"{BAD_REQUEST}: unknown argument '{unknown[0]}' for {name}; {takes}")
        return await super().call_tool(name, arguments, context)


@contextlib.asynccontextmanager
async def _print_to_stderr(_server: MCPServer) -> AsyncIterator[None]:
    """While serving, Python's `print` goes to stderr.

    The SDK already speaks on a private copy of stdout and points file descriptor 1 at stderr,
    but `sys.stdout` keeps its own buffer, which would only be flushed at exit, after the SDK has
    pointed descriptor 1 back at the protocol.
    """
    saved = sys.stdout
    sys.stdout = sys.stderr
    try:
        yield None
    finally:
        sys.stdout = saved


def build(service: Service) -> MCPServer:
    """The MCP server over one service."""
    # sqlglot logs warnings that quote fragments of the SQL it parses: the agent's SQL.
    logging.getLogger("sqlglot").setLevel(logging.CRITICAL + 1)
    server = _Server(
        name="semantic-mcp",
        instructions=service.instructions(),
        log_level="WARNING",
        lifespan=_print_to_stderr,
    )

    @server.tool(
        description=(
            "List the certified metrics (id, name, area, unit, description, synonyms, "
            "dimensions, time grains, first and last period), the tables run_sql can read with "
            "their columns, and data_through. Start here."
        ),
        annotations=READ_ONLY,
    )
    def list_metrics() -> CallToolResult:
        return _answer("list_metrics", service.list_metrics)

    @server.tool(
        description=(
            "Describe one certified metric: definition, formula, unit, table, always-on filters, "
            "dimensions with their values and labels, time grains and range, notes, and who "
            "certified it."
        ),
        annotations=READ_ONLY,
    )
    def describe_metric(
        metric: Annotated[Any, _arg("A certified metric id from list_metrics.", TEXT)] = None,
    ) -> CallToolResult:
        return _answer("describe_metric", lambda: service.describe_metric(metric))

    @server.tool(
        description=(
            "Query one certified metric. Returns the SQL that ran, columns, rows (lists in "
            "columns order), row_count and notes (always-on filters, periods covered, "
            "data_through, rows hidden for privacy). Filters: [{dimension, op, values}] with op "
            "eq, in, not_in, between, gte or lte; values come from describe_metric. Dates are "
            "YYYY-MM-DD; time_grain is day, week, month, quarter or year."
        ),
        annotations=READ_ONLY,
    )
    def query_metric(
        metric: Annotated[Any, _arg("A certified metric id from list_metrics.", TEXT)] = None,
        group_by: Annotated[
            Any, _arg("Dimension ids to group by, in output order.", GROUP_BY_SCHEMA)
        ] = None,
        filters: Annotated[
            Any, _arg("Filters: a list of {dimension, op, values}.", FILTERS_SCHEMA)
        ] = None,
        time_from: Annotated[Any, _arg("First date of the range, YYYY-MM-DD.", TEXT)] = None,
        time_to: Annotated[Any, _arg("Last date of the range, YYYY-MM-DD.", TEXT)] = None,
        time_grain: Annotated[
            Any, _arg("One row per day, week, month, quarter or year.", GRAIN_SCHEMA)
        ] = None,
    ) -> CallToolResult:
        fields = {
            "metric": metric,
            "group_by": group_by,
            "filters": filters,
            "time_from": time_from,
            "time_to": time_to,
            "time_grain": time_grain,
        }
        request = {key: value for key, value in fields.items() if value is not None}
        return _answer("query_metric", lambda: service.query_metric(request))

    @server.tool(
        description=(
            "Ad hoc fallback: run one read-only SELECT over the mart_ tables, checked by the "
            "guard (no personal, contact or pay columns; at most 1,000 rows). The answer is "
            "labelled 'ad hoc: not a certified metric'. Use certified metrics first."
        ),
        annotations=READ_ONLY,
    )
    def run_sql(
        sql: Annotated[Any, _arg("One SELECT statement.", TEXT)] = None,
    ) -> CallToolResult:
        return _answer("run_sql", lambda: service.run_sql(sql))

    return server


# --- semantic-mcp serve ---------------------------------------------------------------------------


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="semantic-mcp serve",
        description="Serve the certified metrics of a semantic layer over MCP on stdio.",
    )
    parser.add_argument(
        "--layer",
        type=Path,
        default=DEFAULT_LAYER,
        help=f"the layer file (default: {DEFAULT_LAYER} in the working directory)",
    )
    backend = parser.add_mutually_exclusive_group()
    backend.add_argument(
        "--connection",
        metavar="NAME",
        help="the Snowflake connection name in your connections file (default: "
        f"$SNOWFLAKE_CONNECTION_NAME, else {DEFAULT_CONNECTION})",
    )
    backend.add_argument(
        "--duckdb",
        action="append",
        metavar="DIR",
        type=Path,
        help="use DuckDB with every CSV in DIR as a table, instead of Snowflake (repeatable)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """`semantic-mcp serve`: load the layer, then serve until the client closes stdin."""
    args = _parser().parse_args(argv)
    try:
        loaded = load(args.layer)
    except (LayerError, OSError) as error:
        print(f"semantic-mcp serve: can't load the layer: {error}", file=sys.stderr)
        return 1

    if args.duckdb:
        dirs = list(args.duckdb)

        def open_backend() -> Backend:
            return warehouse.DuckDB(dirs)

    else:
        name = args.connection or os.environ.get("SNOWFLAKE_CONNECTION_NAME") or DEFAULT_CONNECTION
        database, schema = loaded.warehouse.database, loaded.warehouse.schema_

        def open_backend() -> Backend:
            return warehouse.connect(name, database, schema)

    service = Service(loaded, open_backend)
    if not service.certified:
        print("semantic-mcp serve: no metric is certified; only run_sql answers", file=sys.stderr)
    else:
        print(
            f"semantic-mcp serve: {len(service.certified)} certified metrics from {loaded.name}",
            file=sys.stderr,
        )
    try:
        build(service).run("stdio")
    finally:
        service.close()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
