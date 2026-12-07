"""Generates the Tableau data source and workbook from the spec, and publishes them (ADR-015).

`datasource_xml(spec, connection)` writes the data source "Parcelo HR marts" (`.tds`): the five
marts of `TEST_SANDBOX.ASSIGNMENT_ITAY` related in a tree, every column named by decision 2 of
`docs/phases/P4.md`, and every column the spec doesn't list hidden. `workbook_xml(spec, layout,
site)` writes the workbook "Parcelo HR dashboards" (`.twb`) on that published data source: the
parameters, calculated fields, worksheets, dashboards, zones, controls, actions, colours, tooltips,
formats and event markers of `tableau/workbook.yml` and `tableau/layout.yml`. `validate` checks a
workbook against Tableau's official XSD for 2026.3, offline. The same inputs give the same bytes.

`make tableau-build ARGS=--dry-run | --publish-source | --extract | --publish-workbook` runs it.
Every call that changes the site goes through `Guard`, which allows only what ADR-015 lists. No
credential is entered anywhere: the data source is published without a password, and Itay embeds
his Snowflake token in Tableau himself (N9). Nothing here prints a Tableau host, a site, a Snowflake
server or user, or a token; errors print their type only.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / "tableau" / "workbook.yml"
LAYOUT = ROOT / "tableau" / "layout.yml"
SCHEMA = ROOT / "spec" / "schema.yml"
SCENARIO = ROOT / "spec" / "scenario.yml"  # the company events, for the markers' tooltips
XSD = ROOT / "tableau" / "xsd" / "2026_3" / "twb_2026.3.0.xsd"
USER_STUB = ROOT / "tableau" / "xsd" / "user_stub.xsd"
USER_NS = "http://www.tableausoftware.com/xml/user"

DATABASE, SCHEMA_NAME = "TEST_SANDBOX", "ASSIGNMENT_ITAY"
# Both files declare the format version every Tableau file on the site carries, 18.1, and are
# validated against Tableau's XSD for 2026.3, the site's release. Tableau Cloud 2026.3 refuses a
# file declaring 26.3 ("Version mismatch", 5 December 2026), as Tableau's schema README suggests;
# the lead approved 18.1. Each manifest names the features in use, as the site's samples do.
VERSION = "18.1"
SOURCE_VERSION = VERSION
SOURCE_FEATURES = (
    "ObjectModelEncapsulateLegacy",
    "ObjectModelTableType",
    "SchemaViewerObjectModel",
)
BOOK_FEATURES = (*SOURCE_FEATURES, "SheetIdentifierTracking", "WindowsPersistSimpleIdentifiers")
SOURCE_BUILD = "2026.3.0 (20263.26.1022.1645)"  # the build the vendored XSD was published from
SITE_FIELD = "mart_dim_department.site_id"
DEPARTMENT_FIELD = "mart_dim_department.department_id"
GLOBAL_FIELDS = (SITE_FIELD, DEPARTMENT_FIELD)  # the dashboards' site and department controls
MONTH_FIELD = "mart_fct_employee_month.month_start_date"
PROXY = "sqlproxy"
GREY = "#555555"
BOLD = "Tableau Bold"  # Tableau writes bold text as this font, not as an attribute
# One font size per level of text: chart titles, their subtitles, tile titles, tile numbers,
# control titles, and the small "data as of" line.
SIZES = {"chart": "11", "subtitle": "9", "tile": "10", "number": "20", "control": "9", "note": "9"}

ET.register_namespace("user", USER_NS)


# ------------------------------------------------------------------------------- small helpers


def _hex(*parts: str, size: int = 32) -> str:
    """A stable identifier from its parts: the same parts give the same id in every process."""
    return hashlib.sha256("\x1f".join(parts).encode()).hexdigest()[:size].upper()


def _uuid(*parts: str) -> str:
    h = _hex(*parts)
    return f"{{{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}}}"


def _el(parent: ET.Element | None, tag: str, attrs: dict[str, Any] | None = None) -> ET.Element:
    """An element with its attributes in alphabetical order, as Tableau writes them."""
    clean = {k: str(v) for k, v in sorted((attrs or {}).items()) if v is not None}
    return ET.Element(tag, clean) if parent is None else ET.SubElement(parent, tag, clean)


def _text(parent: ET.Element, tag: str, text: str) -> ET.Element:
    item = ET.SubElement(parent, tag)
    item.text = text
    return item


def _serialise(root: ET.Element) -> str:
    ET.indent(root, space="  ")
    body = ET.tostring(root, encoding="unicode")
    return "<?xml version='1.0' encoding='utf-8' ?>\n\n" + body + "\n"


def _date(value: Any) -> str:
    return f"#{value}#"


def _formatted(parent: ET.Element, runs: list[tuple[str, dict[str, Any]]]) -> ET.Element:
    text = _el(parent, "formatted-text")
    for words, attrs in runs:
        run = _el(text, "run", attrs)
        run.text = words
    return text


# ----------------------------------------------------------------------------- the field model


@dataclass(frozen=True)
class Column:
    """A mart column as the data source holds it."""

    table: str
    column: str
    sql_type: str
    name: str  # its field name, decision 2: `site_id` or `site_id (mart_fct_employee_month)`
    visible: bool
    ordinal: int

    @property
    def qualified(self) -> str:
        return f"{self.table}.{self.column}"

    @property
    def datatype(self) -> str:
        base = self.sql_type.split("(")[0].upper()
        if base == "NUMBER":
            return "real"
        return {
            "VARCHAR": "string",
            "INTEGER": "integer",
            "DATE": "date",
            "BOOLEAN": "boolean",
            "TIME": "datetime",
        }[base]

    @property
    def role(self) -> str:
        # only numbers can be measures: Tableau refuses to load a data source whose time column
        # is a measure ("can't interpret field as measure", 5 December 2026)
        if self.column.endswith("employee_id") or self.datatype not in {"integer", "real"}:
            return "dimension"
        return "measure"

    @property
    def kind(self) -> str:
        if self.role == "measure":
            return "quantitative"
        return "nominal" if self.datatype in {"string", "boolean"} else "ordinal"


@dataclass(frozen=True)
class Calc:
    """A calculated field of the workbook."""

    caption: str
    name: str  # Calculation_<digits>
    kind: str  # glossary | band | helper
    purpose: str | None
    formula: str  # in the names of decision 2, as workbook.yml writes it
    datatype: str
    role: str
    type: str
    aggregate: bool
    default_format: str | None


FORMATS = {
    "percent_2": "p0.00%",
    "number_2": "n#,##0.00;-#,##0.00",
    "number_0": "n#,##0;-#,##0",
}


@dataclass
class Model:
    """Everything the generator derives from the spec, the schema and the layout."""

    spec: dict[str, Any]
    tables: list[str]
    columns: list[Column]
    calcs: dict[str, Calc]
    by_qualified: dict[str, Column] = field(default_factory=dict)
    by_name: dict[str, Column] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.by_qualified = {c.qualified: c for c in self.columns}
        self.by_name = {c.name: c for c in self.columns}

    @property
    def visible(self) -> list[Column]:
        return [c for c in self.columns if c.visible]


def table_order(spec: dict[str, Any]) -> list[str]:
    """Data-source order: the root, then each relationship's child table, in the spec's order."""
    order = [spec["data_source"]["root"]]
    for rel in spec["data_source"]["relationships"]:
        child = rel["child"].split(".")[0]
        if child not in order:
            order.append(child)
    return order


def tree_order(spec: dict[str, Any]) -> list[str]:
    """The order Tableau walks the relationship tree in: from the root, depth first, each
    table's children alphabetically. Tableau pairs the tables of the data source's connection
    with its logical tables in this order, by position, when it makes the extract, so the
    connection lists them in it (5 December 2026; Tableau's own files do the same)."""
    children: dict[str, list[str]] = {}
    for rel in spec["data_source"]["relationships"]:
        parent, child = rel["parent"].split(".")[0], rel["child"].split(".")[0]
        children.setdefault(parent, []).append(child)
    order: list[str] = []

    def walk(table: str) -> None:
        order.append(table)
        for child in sorted(children.get(table, []), key=str.upper):
            walk(child)

    walk(spec["data_source"]["root"])
    return order


def _schema_tables() -> dict[str, dict[str, Any]]:
    schema = yaml.safe_load(SCHEMA.read_text())
    return {t["name"]: t for t in schema["tables"]}


def model(spec: dict[str, Any]) -> Model:
    tables = table_order(spec)
    schema = _schema_tables()
    visible = {t: set(cols) for t, cols in spec["data_source"]["visible_columns"].items()}
    seen: set[str] = set()
    columns: list[Column] = []
    for table in tables:
        for ordinal, col in enumerate(schema[table]["columns"], start=1):
            name = col["name"] if col["name"] not in seen else f"{col['name']} ({table})"
            seen.add(col["name"])
            columns.append(
                Column(
                    table=table,
                    column=col["name"],
                    sql_type=col["type"],
                    name=name,
                    visible=col["name"] in visible.get(table, set()),
                    ordinal=ordinal,
                )
            )
    calcs = {f["caption"]: _calc(f) for f in spec["workbook"]["calculated_fields"]}
    return Model(spec=spec, tables=tables, columns=columns, calcs=calcs)


def _calc(item: dict[str, Any]) -> Calc:
    kind, fmt = item["kind"], item.get("format")
    number = str(int(_hex("calculation", item["caption"], size=15), 16) % 10**18).rjust(18, "0")
    aggregate = kind == "glossary" or item.get("purpose") == "min_team_size"
    if kind == "glossary":
        datatype, role, typ = (
            ("integer" if fmt == "number_0" else "real"),
            "measure",
            "quantitative",
        )
    elif kind == "band":
        datatype, role, typ = "string", "dimension", "nominal"
    elif item.get("purpose") == "data as of":
        datatype, role, typ = "date", "dimension", "ordinal"
    elif item.get("purpose") == "min_team_size":
        datatype, role, typ = "boolean", "measure", "nominal"
    else:
        datatype, role, typ = "boolean", "dimension", "nominal"
    return Calc(
        caption=item["caption"],
        name=f"Calculation_{number}",
        kind=kind,
        purpose=item.get("purpose"),
        formula=item["formula"].rstrip("\n"),
        datatype=datatype,
        role=role,
        type=typ,
        aggregate=aggregate,
        default_format=FORMATS.get(fmt or ""),
    )


# ------------------------------------------------------------------------------ the data source


REMOTE_TYPES = {"string": 129, "integer": 131, "real": 131, "date": 7, "boolean": 11}
AGGREGATIONS = {"string": "Count", "integer": "Sum", "real": "Sum", "date": "Year"}


def _object_id(table: str) -> str:
    return f"{table.upper()}_{_hex('object', table)}"


def _connection_name(server: str) -> str:
    return "snowflake." + _hex("snowflake", server, size=28).lower()


def _metadata(parent: ET.Element, column: Column, ordinal: int, parent_name: str) -> None:
    record = _el(parent, "metadata-record", {"class": "column"})
    remote = column.column.upper()
    datatype = column.datatype
    _text(record, "remote-name", remote)
    remote_type = REMOTE_TYPES.get(datatype, 134)
    _text(record, "remote-type", str(remote_type))
    _text(record, "local-name", f"[{column.name}]")
    _text(record, "parent-name", parent_name)
    _text(record, "remote-alias", remote)
    _text(record, "ordinal", str(ordinal))
    _text(record, "local-type", datatype)
    _text(record, "aggregation", AGGREGATIONS.get(datatype, "Count"))
    if datatype in {"integer", "real"}:
        sizes = re.findall(r"\d+", column.sql_type) or ["38", "0"]
        _text(record, "precision", sizes[0])
        _text(record, "scale", sizes[1] if len(sizes) > 1 else "0")
    if datatype == "string":
        _text(record, "width", "16777216")
    _text(record, "contains-null", "true")
    if datatype == "string":
        _el(record, "collation", {"flag": "0", "name": "binary"})
    _text(record, "object-id", f"[{_object_id(column.table)}]")


def datasource_xml(spec: dict[str, Any], connection: dict[str, Any]) -> str:
    """The data source (`.tds`): only `connection`'s server, warehouse, role and user are used."""
    m = model(spec)
    server = str(connection["server"])
    named = _connection_name(server)
    root = _el(
        None,
        "datasource",
        {
            "formatted-name": spec["data_source"]["name"],
            "inline": "true",
            "source-platform": "win",
            "version": SOURCE_VERSION,
        },
    )
    root.set("xmlns:user", USER_NS)  # declared as Tableau does, though nothing here uses it
    manifest = _el(root, "document-format-change-manifest")
    for feature in SOURCE_FEATURES:
        _el(manifest, feature)
    federated = _el(root, "connection", {"class": "federated"})
    names = _el(federated, "named-connections")
    item = _el(names, "named-connection", {"caption": server, "name": named})
    _el(
        item,
        "connection",
        {
            "authentication": "Username Password",
            "class": "snowflake",
            "dbname": DATABASE,
            "odbc-connect-string-extras": "",
            "one-time-sql": "",
            "schema": SCHEMA_NAME,
            "server": server,
            "service": str(connection["role"]),
            "username": str(connection["user"]),
            "warehouse": str(connection["warehouse"]),
        },
    )
    walk = tree_order(spec)  # the connection lists the tables in Tableau's own order
    collection = _el(federated, "relation", {"type": "collection"})
    for table in walk:
        _el(collection, "relation", _relation(table, named))
    cols = _el(federated, "cols")
    for column in sorted(m.columns, key=lambda c: c.name):
        _el(
            cols,
            "map",
            {
                "key": f"[{column.name}]",
                "value": f"[{column.table.upper()}].[{column.column.upper()}]",
            },
        )
    records = _el(federated, "metadata-records")
    # In the same order, and numbered on across the tables, as in Tableau's own files.
    in_walk = sorted(m.columns, key=lambda c: (walk.index(c.table), c.ordinal))
    for ordinal, column in enumerate(in_walk, start=1):
        _metadata(records, column, ordinal, f"[{column.table.upper()}]")
    _el(root, "aliases", {"enabled": "yes"})
    for column in sorted(m.columns, key=lambda c: c.name):
        _el(
            root,
            "column",
            {
                "datatype": column.datatype,
                "hidden": None if column.visible else "true",
                "name": f"[{column.name}]",
                "role": column.role,
                "type": column.kind,
            },
        )
    _el(
        root,
        "layout",
        {"dim-ordering": "alphabetic", "measure-ordering": "alphabetic", "show-structure": "true"},
    )
    graph = _el(root, "object-graph")
    objects = _el(graph, "objects")
    for table in sorted(m.tables, key=_object_id):  # Tableau lists them by id
        obj = _el(objects, "object", {"caption": table.upper(), "id": _object_id(table)})
        props = _el(obj, "properties", {"context": ""})
        _el(props, "relation", _relation(table, named))
    relationships = _el(graph, "relationships")
    # in the walk's order too, so that a walk in the listed order is the same walk
    in_order = sorted(
        spec["data_source"]["relationships"], key=lambda r: walk.index(r["child"].split(".")[0])
    )
    for rel in in_order:
        parent, child = m.by_qualified[rel["parent"]], m.by_qualified[rel["child"]]
        item = _el(relationships, "relationship")
        expression = _el(item, "expression", {"op": "="})
        _el(expression, "expression", {"op": f"[{parent.name}]"})
        _el(expression, "expression", {"op": f"[{child.name}]"})
        _el(item, "first-end-point", {"object-id": _object_id(parent.table)})
        _el(item, "second-end-point", {"object-id": _object_id(child.table)})
    return _serialise(root)


def _relation(table: str, named: str) -> dict[str, str]:
    return {
        "connection": named,
        "name": table.upper(),
        "table": f"[{DATABASE}].[{SCHEMA_NAME}].[{table.upper()}]",
        "type": "table",
    }


# --------------------------------------------------------------------------------- the workbook


TOOLTIP_GREY = "#787878"
PANE = "0"  # every worksheet has one pane


def _proxy_name(site: dict[str, Any]) -> str:
    return f"{PROXY}." + _hex(PROXY, str(site["datasource_url"]), size=28).lower()


class Book:
    """The workbook's names: its data source, fields, instances and references."""

    def __init__(self, spec: dict[str, Any], layout: dict[str, Any], site: dict[str, Any]):
        from tab import preview

        self.spec, self.layout, self.site = spec, layout, site
        self.m = model(spec)
        self.ds = _proxy_name(site)
        self.caption = spec["data_source"]["name"]
        self.params = {p["name"]: p for p in spec["workbook"]["parameters"]}
        self.sheets = {s["name"]: s for s in spec["workbook"]["worksheets"]}
        self.kinds: dict[str, str] = {}
        for board in spec["workbook"]["dashboards"]:
            kinds, _ = preview.sketch_kinds(board["sketch"])
            self.kinds |= kinds
        self.look = layout.get("look") or {}
        scenario = yaml.safe_load(SCENARIO.read_text())
        self.events = {e["id"]: e["title"] for e in scenario["events"]}

    def sheet_look(self, name: str) -> dict[str, Any]:
        """How a worksheet looks beyond its zone (`look.worksheets` in `layout.yml`)."""
        return (self.look.get("worksheets") or {}).get(name) or {}

    def field_format(self, caption: str) -> str | None:
        """A calculated field's format in `workbook.yml` (percent_2, number_2, ...)."""
        fields = self.spec["workbook"]["calculated_fields"]
        return next((f.get("format") for f in fields if f["caption"] == caption), None)

    def control_title(self, key: str) -> str:
        return (self.look.get("controls") or {}).get(key) or key

    def month_format(self, key: str) -> str | None:
        """The display format of a month: the employee-month's month start, and the months the
        parameters hold. It changes how they read, never what they hold."""
        months = key in self.params or key == MONTH_FIELD
        return self.look.get("month_format") if months else None

    # -- field keys: `table.column`, a calculated field's caption, or a parameter's name

    def is_calc(self, key: str) -> bool:
        return key in self.m.calcs

    def column(self, key: str) -> Column:
        return self.m.by_qualified[key]

    def name(self, key: str) -> str:
        """The field's name inside the workbook, without brackets."""
        if key in self.params:
            return key
        if self.is_calc(key):
            return self.m.calcs[key].name
        return self.column(key).name

    def instance(self, key: str, how: str = "dim") -> tuple[str, str, str]:
        """(instance name, derivation, type) of a field used `how`: dim, date, month or measure."""
        name = self.name(key)
        if self.is_calc(key):
            calc = self.m.calcs[key]
            if calc.aggregate:
                suffix = "qk" if calc.type == "quantitative" else "nk"
                return f"[usr:{name}:{suffix}]", "User", calc.type
            suffix = "ok" if calc.type == "ordinal" else "nk"
            return f"[none:{name}:{suffix}]", "None", calc.type
        column = self.column(key)
        if how == "date":
            return f"[none:{name}:qk]", "None", "quantitative"
        if how == "month":
            return f"[tmn:{name}:ok]", "Month-Trunc", "ordinal"
        if column.kind == "ordinal":
            return f"[none:{name}:ok]", "None", "ordinal"
        return f"[none:{name}:nk]", "None", "nominal"

    def ref(self, key: str, how: str = "dim") -> str:
        return f"[{self.ds}].{self.instance(key, how)[0]}"

    def formula(self, calc: Calc) -> str:
        """A formula in the workbook's internal names (parameters and other calculations)."""

        def swap(match: re.Match[str]) -> str:
            inner = match.group(1)
            if inner in self.params:
                return f"[Parameters].[{inner}]"
            if inner in self.m.calcs:
                return f"[{self.m.calcs[inner].name}]"
            return match.group(0)

        return re.sub(r"\[([^\]]+)\]", swap, calc.formula)

    def uses(self, key: str) -> list[str]:
        """The keys a field needs, itself included: a calculation's columns and parameters."""
        found = [key]
        if self.is_calc(key):
            for inner in re.findall(r"\[([^\]]+)\]", self.m.calcs[key].formula):
                if inner in self.params or inner in self.m.calcs:
                    found += [k for k in self.uses(inner) if k not in found]
                elif inner in self.m.by_name:
                    qualified = self.m.by_name[inner].qualified
                    if qualified not in found:
                        found.append(qualified)
        return found

    # -- elements

    def column_el(self, parent: ET.Element, key: str) -> None:
        if key in self.params:
            self.param_el(parent, key)
            return
        if self.is_calc(key):
            calc = self.m.calcs[key]
            item = _el(
                parent,
                "column",
                {
                    "caption": calc.caption,
                    "datatype": calc.datatype,
                    "default-format": calc.default_format,
                    "name": f"[{calc.name}]",
                    "role": calc.role,
                    "type": calc.type,
                },
            )
            _el(item, "calculation", {"class": "tableau", "formula": self.formula(calc)})
            return
        column = self.column(key)
        _el(
            parent,
            "column",
            {
                "datatype": column.datatype,
                "default-format": self.month_format(key),
                "name": f"[{column.name}]",
                "role": column.role,
                "type": column.kind,
            },
        )

    def param_el(self, parent: ET.Element, key: str) -> None:
        param = self.params[key]
        item = _el(
            parent,
            "column",
            {
                "caption": param["name"],
                "datatype": "date",
                "default-format": self.month_format(key),
                "name": f"[{param['name']}]",
                "param-domain-type": "range",
                "role": "measure",
                "type": "quantitative",
                "value": _date(param["default"]),
            },
        )
        _el(item, "calculation", {"class": "tableau", "formula": _date(param["default"])})
        _el(
            item,
            "range",
            {
                "granularity": param.get("step_months", 1),
                "max": _date(param["max"]),
                "min": _date(param["min"]),
                "period-type-v2": "month",
            },
        )

    def instance_el(self, parent: ET.Element, key: str, how: str) -> None:
        name, derivation, typ = self.instance(key, how)
        _el(
            parent,
            "column-instance",
            {
                "column": f"[{self.name(key)}]",
                "derivation": derivation,
                "name": name,
                "pivot": "key",
                "type": typ,
            },
        )

    def dependencies(self, parent: ET.Element, used: list[tuple[str, str]]) -> None:
        """`<datasources>` and `<datasource-dependencies>` for the fields `used` as (key, how)."""
        keys: list[str] = []
        for key, _ in used:
            keys += [k for k in self.uses(key) if k not in keys]
        params = [k for k in keys if k in self.params]
        fields = [k for k in keys if k not in self.params]
        sources = _el(parent, "datasources")
        _el(sources, "datasource", {"caption": self.caption, "name": self.ds})
        if params:
            _el(sources, "datasource", {"name": "Parameters"})
            deps = _el(parent, "datasource-dependencies", {"datasource": "Parameters"})
            for key in sorted(params):
                self.param_el(deps, key)
        deps = _el(parent, "datasource-dependencies", {"datasource": self.ds})
        for key in sorted(fields, key=self.name):
            self.column_el(deps, key)
        instances = sorted({(self.instance(k, h)[0], k, h) for k, h in used if k not in params})
        for _, key, how in instances:
            self.instance_el(deps, key, how)


def _tooltip(pane: ET.Element, sheet: dict[str, Any], lines: list[tuple[str, str]]) -> None:
    tip = _el(pane, "customized-tooltip")
    runs: list[tuple[str, dict[str, Any]]] = []
    for label, ref in lines:
        runs.append((f"{label}:\t", {"fontcolor": TOOLTIP_GREY}))
        runs.append((f"<{ref}>", {"fontname": BOLD}))
        runs.append(("Æ\n", {}))
    runs.append(("Æ\n", {}))
    runs.append((sheet["tooltip"], {}))
    _formatted(tip, runs)


def _filters(book: Book, view: ET.Element, sheet: dict[str, Any]) -> list[str]:
    """The worksheet's filters: site and department (shared), chart filters, then its helpers."""
    refs: list[str] = []
    for group, key in enumerate(GLOBAL_FIELDS, start=2):
        ref = book.ref(key)
        item = _el(view, "filter", {"class": "categorical", "column": ref, "filter-group": group})
        _el(
            item,
            "groupfilter",
            {
                "function": "level-members",
                "level": book.instance(key)[0],
                f"{{{USER_NS}}}ui-enumeration": "all",
                f"{{{USER_NS}}}ui-marker": "enumerate",
            },
        )
        refs.append(ref)
    for key, values in sheet["chart_filters"].items():
        ref, level = book.ref(key), book.instance(key)[0]
        item = _el(view, "filter", {"class": "categorical", "column": ref})
        union = _el(
            item,
            "groupfilter",
            {
                "function": "union",
                f"{{{USER_NS}}}ui-domain": "database",
                f"{{{USER_NS}}}ui-enumeration": "inclusive",
                f"{{{USER_NS}}}ui-marker": "enumerate",
            },
        )
        for value in values:
            _el(
                union, "groupfilter", {"function": "member", "level": level, "member": f'"{value}"'}
            )
        refs.append(ref)
    for caption in sheet["filters"]:
        ref, level = book.ref(caption), book.instance(caption)[0]
        context = "true" if caption in sheet["context"] else None
        item = _el(view, "filter", {"class": "categorical", "column": ref, "context": context})
        _el(
            item,
            "groupfilter",
            {
                "function": "member",
                "level": level,
                "member": "true",
                f"{{{USER_NS}}}ui-domain": "database",
                f"{{{USER_NS}}}ui-enumeration": "inclusive",
                f"{{{USER_NS}}}ui-marker": "enumerate",
            },
        )
        refs.append(ref)
    return refs


def _shelves(book: Book, sheet: dict[str, Any]) -> dict[str, Any]:
    """Mark, rows, columns, encodings and the fields used, by the worksheet's kind."""
    # a worksheet the sketch draws as its own chart (the weekly absence chart) takes that kind
    kind = book.kinds.get(sheet["name"]) or book.kinds.get(sheet["sketch"] or "", "text")
    measure = sheet["field"]
    dims = list(sheet["dimensions"])
    out: dict[str, Any] = {"kind": kind, "rows": "", "cols": "", "encodings": [], "sort": None}
    if kind in {"tile", "text"}:
        out["mark"] = "Text"
        out["encodings"] = [("text", measure, "measure")]
        out["used"] = [(measure, "measure")]
        return out
    if kind == "line":
        date, rest = dims[0], dims[1:]
        out["mark"] = "Line"
        out["cols"] = book.ref(date, "date")
        out["rows"] = book.ref(measure)
        out["used"] = [(date, "date"), (measure, "measure")]
        for key in rest:
            out["encodings"].append(("color", key, "dim"))
            out["used"].append((key, "dim"))
        return out
    if kind == "heatmap":
        month = next(d for d in dims if d.endswith("month_start_date"))
        rows = [d for d in dims if d != month]
        out["mark"] = "Square"
        out["rows"] = "(" + " / ".join(book.ref(d) for d in rows) + ")"
        out["cols"] = book.ref(month, "month")
        out["encodings"] = [("color", measure, "measure")]
        out["used"] = [(d, "dim") for d in rows] + [(month, "month"), (measure, "measure")]
        return out
    if kind == "highlight_table":
        row, col, *detail = dims
        out["mark"] = "Square"
        out["rows"], out["cols"] = book.ref(row), book.ref(col)
        out["encodings"] = [("color", measure, "measure"), ("text", measure, "measure")]
        out["encodings"] += [("lod", d, "dim") for d in detail]
        out["used"] = [(row, "dim"), (col, "dim"), (measure, "measure")]
        out["used"] += [(d, "dim") for d in detail]
        return out
    if kind == "bar":
        (row,) = dims
        out["mark"] = "Bar"
        out["rows"], out["cols"] = book.ref(row), book.ref(measure)
        out["used"] = [(row, "dim"), (measure, "measure")]
        out["sort"] = (book.ref(row), book.ref(measure))
        return out
    raise ValueError(f"no shelves for the kind {kind!r}")


def _worksheet(book: Book, parent: ET.Element, sheet: dict[str, Any]) -> None:
    shelves = _shelves(book, sheet)
    used = list(shelves["used"])
    used += [(k, "dim") for k in GLOBAL_FIELDS]
    used += [(k, "dim") for k in sheet["chart_filters"]]
    used += [(k, "dim") for k in sheet["filters"]]
    item = _el(parent, "worksheet", {"name": sheet["name"]})
    options = _el(item, "layout-options")
    tile = shelves["kind"] in {"tile", "text"}
    title_look = (
        {"fontcolor": GREY, "fontsize": SIZES["tile"]}
        if tile
        else {"fontname": BOLD, "fontsize": SIZES["chart"]}
    )
    runs = [(sheet["title"], title_look)]
    subtitle = book.sheet_look(sheet["name"]).get("subtitle")
    if subtitle:  # what the rows and columns are, under the title
        runs += [("Æ\n", {}), (subtitle, {"fontcolor": GREY, "fontsize": SIZES["subtitle"]})]
    _formatted(_el(options, "title"), runs)
    table = _el(item, "table")
    view = _el(table, "view")
    book.dependencies(view, used)
    if shelves["sort"]:
        column, using = shelves["sort"]
        _el(view, "computed-sort", {"column": column, "direction": "DESC", "using": using})
    refs = _filters(book, view, sheet)
    slices = _el(view, "slices")
    for ref in refs:
        _text(slices, "column", ref)
    _el(view, "aggregation", {"value": "true"})
    _sheet_style(book, _el(table, "style"), sheet, shelves)
    panes = _el(table, "panes")
    pane = _el(
        panes, "pane", {"id": PANE, "selection-relaxation-option": "selection-relaxation-allow"}
    )
    _el(_el(pane, "view"), "breakdown", {"value": "auto"})
    _el(pane, "mark", {"class": shelves["mark"]})
    if shelves["encodings"]:
        encodings = _el(pane, "encodings")
        for tag, key, how in shelves["encodings"]:
            _el(encodings, tag, {"column": book.ref(key, how)})
    for number, marker in enumerate(sheet["event_markers"]):
        axis = book.ref(sheet["dimensions"][0], "date")
        _el(
            pane,
            "reference-line",
            {
                "axis-column": axis,
                "enable-instant-analytics": "false",
                "formula": "constant",
                "id": f"refline{number}",
                "label": marker["label"],
                "label-type": "custom",
                "scope": "per-table",
                "tooltip": book.events[marker["event"]],  # the event's full title
                "tooltip-type": "custom",
                "value": _date(marker["date"]),
                "value-column": axis,
                "z-order": number + 1,
            },
        )
    lines = [(_label(book, k), book.ref(k, h)) for k, h in shelves["used"] if k != sheet["field"]]
    lines.append((sheet["field"], book.ref(sheet["field"], "measure")))
    _tooltip(pane, sheet, lines)
    if shelves["kind"] in {"tile", "text"}:
        value = f"<{book.ref(sheet['field'])}>"
        if shelves["kind"] == "text":
            small = {"fontcolor": GREY, "fontsize": SIZES["note"]}
            runs = [(f"{sheet['title']} ", small), (value, small)]  # "Data as of 30 November 2026"
        else:
            runs = [(value, {"fontname": BOLD, "fontsize": SIZES["number"]})]
        _formatted(_el(pane, "customized-label"), runs)
    # labels on: the rate printed in each cell, and the tiles' custom labels
    if shelves["kind"] in {"highlight_table", "tile", "text"}:
        rule = _el(_el(pane, "style"), "style-rule", {"element": "mark"})
        _el(rule, "format", {"attr": "mark-labels-show", "value": "true"})
    single = shelves["kind"] in {"line", "bar"} and not any(
        tag == "color" for tag, _, _ in shelves["encodings"]
    )
    if single and book.look.get("neutral_colour"):  # one series: a neutral colour, never a site's
        rule = _el(_el(pane, "style"), "style-rule", {"element": "mark"})
        _el(rule, "format", {"attr": "mark-color", "value": book.look["neutral_colour"]})
    for tag in ("rows", "cols"):
        _text(table, tag, shelves[tag]) if shelves[tag] else _el(table, tag)
    _el(item, "simple-id", {"uuid": _uuid("worksheet", sheet["name"])})


def _label(book: Book, key: str) -> str:
    return key if book.is_calc(key) else book.column(key).column


class _Rules:
    """A worksheet's `<style>`: one `<style-rule>` per element, made when first needed."""

    def __init__(self, style: ET.Element):
        self.style, self.rules = style, {}

    def __call__(self, element: str, attr: str, value: str, **more: str) -> ET.Element:
        if element not in self.rules:
            self.rules[element] = _el(self.style, "style-rule", {"element": element})
        return _el(self.rules[element], "format", {"attr": attr, **more, "value": value})

    def rule(self, element: str) -> ET.Element:
        if element not in self.rules:
            self.rules[element] = _el(self.style, "style-rule", {"element": element})
        return self.rules[element]


def _sheet_style(book: Book, style: ET.Element, sheet: dict[str, Any], shelves: dict) -> None:
    kind, look, fmt = shelves["kind"], book.sheet_look(sheet["name"]), _Rules(style)
    measure = book.ref(sheet["field"], "measure")
    titles = look.get("axis_titles") or {}
    if kind == "line":  # ticks from the first month of data (not "Nov 1, 22"), every six months
        date = book.ref(sheet["dimensions"][0], "date")
        origin = _date(book.params["date_from"]["min"])
        space = {"attr": "space", "class": "0", "field": date, "field-type": "quantitative"}
        every = str(look.get("tick_months", 6))  # months between date ticks
        ticks = {"major-origin": origin, "major-spacing": every, "major-units": "months"}
        _el(fmt.rule("axis"), "encoding", {**space, **ticks, "scope": "cols", "type": "space"})
    tick = (book.look.get("tick_formats") or {}).get(book.field_format(sheet["field"]))
    if tick and kind in {"line", "bar"}:  # axis ticks without pointless decimals
        fmt("label", "text-format", tick, field=measure)
    for scope, word in titles.items():  # plain axis titles; no field is renamed
        field = book.ref(sheet["dimensions"][0], "date") if scope == "cols" else measure
        if kind == "bar":
            field = measure
        fmt("axis", "title", word, **{"class": "0", "field": field, "scope": scope})
    markers = look.get("markers") or {}
    for number, marker in enumerate(sheet["event_markers"]):  # each label where no line runs
        line = f"refline{number}"  # both names, as Tableau's style attributes list them
        place = markers.get(marker["event"], "top")
        fmt("refline", "vertical-align", place, id=line)
        fmt("refline", "valign", place, id=line)
    if kind == "heatmap":  # month headers, turned on their side so each month has a column
        month = book.ref(
            next(d for d in sheet["dimensions"] if d.endswith("month_start_date")), "month"
        )
        fmt("label", "text-orientation", "-90", field=month)
        fmt("label", "font-size", "7", field=month)
        fmt("header", "width", "150", field=book.ref(DEPARTMENT_FIELD))
    if kind == "highlight_table":  # the short band names need a narrow row header
        fmt("header", "width", "60", field=book.ref(sheet["dimensions"][0]))
        fmt("cell", "text-align", "center")  # each rate in the middle of its cell
        fmt("cell", "vertical-align", "center")
    if kind in {"heatmap", "bar", "highlight_table"}:  # no raw field names over the headers
        for scope in ("rows", "cols"):
            fmt("worksheet", "display-field-labels", "false", scope=scope)
    if look.get("legend_title"):  # the colour scale says what it measures
        fmt("legend-title-text", "color", look["legend_title"], field=measure)
    if kind == "tile":  # the number, big and bold, under the tile's title
        fmt("cell", "font-size", SIZES["number"])
        fmt("cell", "font-weight", "bold")
        fmt("cell", "text-align", "left")
    if kind == "text":
        day = book.look.get("day_format")  # "30 November 2026"
        if day:
            fmt("cell", "text-format", day, field=book.ref(sheet["field"]))
        fmt("cell", "font-size", SIZES["note"])
        fmt("cell", "text-align", "right")
    for key in GLOBAL_FIELDS:  # the controls' titles
        fmt("quick-filter", "title", book.control_title(key), field=book.ref(key))
    if sheet["colour"]:
        _palette(book, fmt.rule("mark"), sheet["colour"])


def _palette(book: Book, rule: ET.Element, key: str, local: bool = False) -> None:
    """Site colours. In the data source the field is named without the data source, as Tableau
    writes it there; in a worksheet, with it."""
    field = book.instance(key)[0] if local else book.ref(key)
    encoding = _el(rule, "encoding", {"attr": "color", "field": field, "type": "palette"})
    for value, colour in book.spec["colours"][key].items():
        _text(_el(encoding, "map", {"to": str(colour).lower()}), "bucket", f'"{value}"')


# ---------------------------------------------------------------------------- the dashboards


def _units(value: int, total: int) -> int:
    """A pixel position or size as Tableau's zone units (100000 is the whole dashboard)."""
    return round(value * 100000 / total)


def _margins(zones: list[dict[str, int]], width: int, height: int) -> dict[str, int]:
    """The empty band around all the zones, as `layout.yml` draws it.

    Tableau Cloud stretches the zones' outer box to fill its container (seen on our renders,
    5 December 2026: the layout's 28 px margins came out as 0 and everything 4% wider, so the
    right-most charts touched the edge). The root zone gets these margins as its padding, so the
    box is stretched to exactly where the layout puts it.
    """
    return {
        "padding-left": min(z["x"] for z in zones),
        "padding-top": min(z["y"] for z in zones),
        "padding-right": width - max(z["x"] + z["w"] for z in zones),
        "padding-bottom": height - max(z["y"] + z["h"] for z in zones),
    }


def _dashboard(book: Book, parent: ET.Element, board: dict[str, Any]) -> None:
    layout = book.layout["dashboards"][board["sketch"]]
    width, height = layout["size"]["width"], layout["size"]["height"]
    item = _el(parent, "dashboard", {"name": board["name"]})
    title = _el(_el(item, "layout-options"), "title")
    _formatted(title, [(board["title"], {"fontname": BOLD, "fontsize": "16"})])
    _el(item, "style")
    size = {"maxheight": height, "maxwidth": width, "minheight": height, "minwidth": width}
    _el(item, "size", {**size, "sizing-mode": "fixed"})
    used = [(k, "dim") for k in GLOBAL_FIELDS] + [(p, "dim") for p in book.params]
    legends: dict[str, str] = {}
    for zone in layout["zones"]:
        if zone["item"].startswith("legend:"):
            key, how = _legend_field(book.sheets[zone["item"][len("legend:") :]])
            legends[zone["item"]] = book.ref(key, how)
            used.append((key, how))
    book.dependencies(item, used)
    whole = {"h": 100000, "w": 100000, "x": 0, "y": 0}
    root = _el(_el(item, "zones"), "zone", {**whole, "id": 1, "type-v2": "layout-basic"})
    anchor = next(s for s in board["worksheets"] if book.sheets[s]["dimensions"])
    for number, zone in enumerate(layout["zones"], start=2):
        box = {
            "h": _units(zone["h"], height),
            "id": number,
            "w": _units(zone["w"], width),
            "x": _units(zone["x"], width),
            "y": _units(zone["y"], height),
        }
        name = zone["item"]
        if name == "title":
            _el(root, "zone", {**box, "type-v2": "title"})
        elif name == "headline":
            text = _el(root, "zone", {**box, "type-v2": "text"})
            _formatted(text, [(board["headline"], {"fontcolor": GREY, "fontsize": "12"})])
        elif name in book.params:
            attrs = {"custom-title": "true", "mode": "compact", "type-v2": "paramctrl"}
            ctrl = _el(root, "zone", {**box, **attrs, "param": f"[Parameters].[{name}]"})
            _formatted(ctrl, [(book.params[name]["title"], {"fontsize": SIZES["control"]})])
            _zone_style(ctrl)
        elif name in GLOBAL_FIELDS:
            attrs = {"custom-title": "true", "mode": "dropdown", "type-v2": "filter"}
            if name == DEPARTMENT_FIELD:  # "Only Relevant Values": the list follows the site
                attrs["values"] = "relevant"
            # A card with `from` takes its values from that chart, and only what is relevant there.
            if "from" in zone:
                attrs["values"] = "relevant"
            source = zone.get("from", anchor)
            ctrl = _el(root, "zone", {**box, **attrs, "name": source, "param": book.ref(name)})
            _formatted(ctrl, [(book.control_title(name), {"fontsize": SIZES["control"]})])
            _zone_style(ctrl)
        elif name.startswith("legend:"):
            # the site legend needs no "site_id" title; a colour scale says what it measures
            sheet = name[len("legend:") :]
            titled = "true" if book.sheet_look(sheet).get("legend_title") else "false"
            attrs = {"pane-specification-id": PANE, "show-title": titled, "type-v2": "color"}
            _zone_style(_el(root, "zone", {**box, **attrs, "name": sheet, "param": legends[name]}))
        else:
            show = None if book.sheet_look(name).get("show_title", True) else "false"
            _zone_style(_el(root, "zone", {**box, "name": name, "show-title": show}))
    padding = _el(root, "zone-style")  # the layout's margins (see _margins)
    for attr, value in _margins(layout["zones"], width, height).items():
        _el(padding, "format", {"attr": attr, "value": value})
    _el(item, "simple-id", {"uuid": _uuid("dashboard", board["name"])})


def _zone_style(zone: ET.Element) -> None:
    """No border, and a small margin so nothing touches its zone's edge."""
    style = _el(zone, "zone-style")
    for attr, value in (("border-style", "none"), ("border-width", "0"), ("margin", "4")):
        _el(style, "format", {"attr": attr, "value": value})


def _legend_field(sheet: dict[str, Any]) -> tuple[str, str]:
    if sheet["colour"]:
        return sheet["colour"], "dim"
    return sheet["field"], "measure"


def _actions(book: Book, parent: ET.Element) -> None:
    actions = _el(parent, "actions")
    number = 0
    for board in book.spec["workbook"]["dashboards"]:
        for action in board["actions"]:
            number += 1
            exclude = [s for s in board["worksheets"] if s not in action["targets"]]
            name = f"[Action{number}_{_hex('action', action['name'])}]"
            item = _el(actions, "action", {"caption": action["name"], "name": name})
            _el(item, "activation", {"auto-clear": "true", "type": "on-select"})
            source = {"dashboard": board["name"], "type": "sheet", "worksheet": action["source"]}
            _el(item, "source", source)
            captions = ",".join(
                f if book.is_calc(f) else book.column(f).name for f in action["fields"]
            )
            if action["kind"] == "filter":
                pairs = "&".join(
                    f"%5B{quote(book.ds)}%5D.%5B{quote(book.name(f))}%5D~s0=<[{book.name(f)}]~na>"
                    for f in action["fields"]
                )
                link = {
                    "caption": action["name"],
                    "delimiter": ",",
                    "escape": "\\",
                    "expression": f"tsl:{quote(board['name'])}?{pairs}",
                    "include-null": "true",
                    "multi-select": "true",
                    "url-escape": "true",
                }
                _el(item, "link", link)
            kind = "tsc:tsl-filter" if action["kind"] == "filter" else "tsc:brush"
            command = _el(item, "command", {"command": kind})
            _el(command, "param", {"name": "exclude", "value": ",".join(exclude)})
            _el(command, "param", {"name": "field-captions", "value": captions})
            _el(command, "param", {"name": "target", "value": board["name"]})


def _windows(book: Book, parent: ET.Element) -> None:
    windows = _el(parent, "windows", {"source-height": "30"})
    first = book.spec["workbook"]["dashboards"][0]["name"]
    for board in book.spec["workbook"]["dashboards"]:
        attrs = {"class": "dashboard", "name": board["name"]}
        window = _el(
            windows, "window", {**attrs, "maximized": "true" if board["name"] == first else None}
        )
        points = _el(window, "viewpoints")
        for sheet in board["worksheets"]:
            point = _el(points, "viewpoint", {"name": sheet})
            _el(point, "zoom", {"type": book.sheet_look(sheet).get("zoom", "entire-view")})
        _el(window, "active", {"id": "-1"})
        _el(window, "simple-id", {"uuid": _uuid("window", board["name"])})
    for sheet in book.spec["workbook"]["worksheets"]:
        # `published: false` marks the worksheet's window hidden, so Tableau lists it as no view
        hidden = "true" if sheet.get("published", True) is False else None
        window = _el(
            windows, "window", {"class": "worksheet", "name": sheet["name"], "hidden": hidden}
        )
        cards = _el(window, "cards")
        left = _el(_el(cards, "edge", {"name": "left"}), "strip", {"size": "160"})
        for card in ("pages", "filters", "marks"):
            _el(left, "card", {"type": card})
        top = _el(cards, "edge", {"name": "top"})
        for card in ("columns", "rows"):
            _el(_el(top, "strip", {"size": "31"}), "card", {"type": card})
        _el(window, "simple-id", {"uuid": _uuid("window", sheet["name"])})


EXPLANATIONS = (
    "number-of-records",
    "average-of-records",
    "aggregated-dimensions",
    "distribution-of-records",
    "unvisualized-measures",
    "extreme-values",
    "null-value",
    "tvd-single-value",
    "ad-single-value",
)


def _explain_data(parent: ET.Element) -> None:
    """Explain Data off for viewers, as Tableau writes it (the XSD requires the element)."""
    attrs = {"enabled-for-viewer": "false", "extreme-values-enabled-for-all": "false"}
    types = _el(_el(parent, "explain-data", attrs), "explanation-types")
    for kind in EXPLANATIONS:
        _el(types, "explanation-type", {"enabled": "true", "type": kind})


def workbook_xml(spec: dict[str, Any], layout: dict[str, Any], site: dict[str, Any]) -> str:
    """The workbook (`.twb`) on the published data source that `site` names.

    `site` holds the Tableau `server` (its URL), the `site` (its content URL) and the
    `datasource_url` Tableau gave the published data source. Nothing else is connected.
    """
    book = Book(spec, layout, site)
    attrs = {"source-build": SOURCE_BUILD, "source-platform": "win", "version": VERSION}
    root = _el(None, "workbook", attrs)
    manifest = _el(root, "document-format-change-manifest")
    for feature in BOOK_FEATURES:
        _el(manifest, feature)
    _el(root, "preferences")
    sources = _el(root, "datasources")
    params = {"hasconnection": "false", "inline": "true", "name": "Parameters", "version": VERSION}
    parameters = _el(sources, "datasource", params)
    _el(parameters, "aliases", {"enabled": "yes"})
    for name in book.params:
        book.param_el(parameters, name)
    _proxy(book, sources)
    _actions(book, root)
    sheets = _el(root, "worksheets")
    for sheet in spec["workbook"]["worksheets"]:
        _worksheet(book, sheets, sheet)
    boards = _el(root, "dashboards")
    for board in spec["workbook"]["dashboards"]:
        _dashboard(book, boards, board)
    _windows(book, root)
    _explain_data(root)
    return _serialise(root)


def _proxy(book: Book, parent: ET.Element) -> None:
    """The workbook's one data source: a connection to the published data source, no more."""
    site = book.site
    host = urlparse(str(site["server"])).netloc or str(site["server"])
    url, site_url = str(site["datasource_url"]), str(site.get("site") or "")
    path = f"/t/{site_url}/datasources" if site_url else "/datasources"
    attrs = {"caption": book.caption, "inline": "true", "name": book.ds, "version": VERSION}
    item = _el(parent, "datasource", attrs)
    location = {"id": url, "path": path, "revision": "1.0", "site": site_url or None}
    _el(item, "repository-location", location)
    connection = _el(
        item,
        "connection",
        {
            "channel": "https",
            "class": PROXY,
            "dbname": url,
            "directory": "dataserver",
            "port": "443",
            "server": host,
            "server-ds-friendly-name": book.caption,
            "username": "",
        },
    )
    collection = _el(connection, "relation", {"type": "collection"})
    proxy = {"connection": book.ds, "name": PROXY, "table": f"[{PROXY}]", "type": "table"}
    _el(collection, "relation", proxy)
    records = _el(connection, "metadata-records")
    for ordinal, column in enumerate(sorted(book.m.visible, key=lambda c: c.name)):
        record = _el(records, "metadata-record", {"class": "column"})
        _text(record, "remote-name", column.name)
        _text(record, "remote-type", str(REMOTE_TYPES.get(column.datatype, 129)))
        _text(record, "local-name", f"[{column.name}]")
        _text(record, "parent-name", f"[{PROXY}]")
        _text(record, "remote-alias", column.name)
        _text(record, "ordinal", str(ordinal))
        _text(record, "layered", "true")
        _text(record, "local-type", column.datatype)
        _text(record, "aggregation", AGGREGATIONS.get(column.datatype, "Count"))
        _text(record, "contains-null", "true")
    _el(item, "aliases", {"enabled": "yes"})
    for key in sorted(book.m.calcs, key=lambda c: book.m.calcs[c].name):
        book.column_el(item, key)
    for column in sorted(book.m.visible, key=lambda c: c.name):
        book.column_el(item, column.qualified)
    for key in book.spec["colours"]:  # the instance the colour map below is keyed on
        book.instance_el(item, key, "dim")
    order = {"dim-ordering": "alphabetic", "measure-ordering": "alphabetic"}
    _el(item, "layout", {**order, "show-structure": "true"})
    rule = _el(_el(item, "style"), "style-rule", {"element": "mark"})
    for key in book.spec["colours"]:
        _palette(book, rule, key, local=True)


# ------------------------------------------------------------------------------- validation


_SCHEMA: Any = None


def _schema() -> Any:
    global _SCHEMA
    if _SCHEMA is None:
        import xmlschema

        locations = [(USER_NS, str(USER_STUB))]
        _SCHEMA = xmlschema.XMLSchema(str(XSD), locations=locations, allow="local")
    return _SCHEMA


def validate(workbook_text: str) -> list[str]:
    """The problems Tableau's XSD finds in a workbook, as element paths and reasons, never values.

    Offline: the vendored XSD and its stub, nothing fetched. An empty list means valid.
    """
    problems = []
    for error in _schema().iter_errors(workbook_text):
        reason = re.sub(r"'[^']*'", "'…'", str(error.reason or "invalid"))
        reason = re.sub(r'"[^"]*"', '"…"', reason)
        problems.append(f"{error.path or '/'}: {reason}")
    return problems


def validate_source(source_text: str) -> list[str]:
    """The data source checked against the same XSD, as the one data source of a workbook."""
    source = ET.fromstring(source_text)
    for manifest in source.findall("document-format-change-manifest"):
        source.remove(manifest)  # a file-level element: a workbook's data sources don't repeat it
    root = ET.Element("workbook", {"source-build": SOURCE_BUILD, "version": VERSION})
    ET.SubElement(root, "datasources").append(source)
    _explain_data(root)
    return validate(ET.tostring(root, encoding="unicode"))


def with_refresh_record(source_text: str, moment: str) -> ET.Element:
    """The generated data source as the site's copy reads after a refresh: Tableau adds the
    extract and its refresh record, which T4's check 5 reads. `moment` is UTC, as Tableau writes
    it (`2000-01-02 00:00:00.000`). Only the offline checks use it; nothing is published from
    it."""
    root = ET.fromstring(source_text)
    extract = ET.SubElement(root, "extract", {"count": "-1", "enabled": "true", "units": "records"})
    event = {"increment-value": "%null%", "refresh-type": "create", "timestamp-start": moment}
    ET.SubElement(ET.SubElement(extract, "refresh"), "refresh-event", event)
    return root


def offline_checks(
    spec: dict[str, Any], source_text: str, book_text: str, datasource_url: str | None = None
) -> list[tuple]:
    """T4's 14 checks on the generated files, read by T4's parser, with the REST facts of a
    published extract and the refresh record the site adds to the data source: what the site will
    hold if Tableau keeps the files as sent. With the data source's content URL (a workbook
    publish has it), check 3 also requires the workbook's `sqlproxy` to name it."""
    from tab import check

    sheets = spec["workbook"]["worksheets"]  # a hidden worksheet is no view
    names = [w["name"] for w in sheets if w.get("published", True) is not False]
    names += [d["name"] for d in spec["workbook"]["dashboards"]]
    records = {
        "workbooks": [spec["workbook"]["name"]],
        "data_sources": [spec["data_source"]["name"]],
        "source": {
            "name": spec["data_source"]["name"],
            "kind": "snowflake",
            "has_extract": True,
            **({"content_url": datasource_url} if datasource_url else {}),
        },
        "book": {"name": spec["workbook"]["name"]},
        "views": names,
        "built_at": "2000-01-01T00:00:00+00:00",
    }
    source = with_refresh_record(source_text, "2000-01-02 00:00:00.000")
    model_ = check.parse(records, source, ET.fromstring(book_text))
    glossary = yaml.safe_load((ROOT / "spec" / "glossary.yml").read_text())
    palette = yaml.safe_load((ROOT / "tableau" / "sketches" / "palette.yml").read_text())
    return check.check(model_, spec, glossary, palette)


# ------------------------------------------------------------------------------------ the guard


class Refused(Exception):
    """An operation on the site that ADR-015 doesn't allow. The message names the operation."""


class Guard:
    """The only way this module changes the Tableau site (ADR-015).

    It allows exactly: creating the project; publishing, with overwrite and into that project, the
    data source and the workbook named in `workbook.yml`; creating or refreshing that data
    source's extract; and the REST API's validate-only Validate Workbook. "That project" is the
    top-level project of that name, by its id: a nested project of the same name never counts.
    Every call that changes the site is made inside `change`, after its checks; any other
    operation, name or project is refused before anything reaches the server.
    """

    def __init__(self, server: Any, spec: dict[str, Any], post: Callable[..., Any] | None = None):
        self.server = server
        self.project = spec["project"]
        self.source = spec["data_source"]["name"]
        self.book = spec["workbook"]["name"]
        self._post = post
        self.names = {  # the one name each operation may act on
            "create_project": self.project,
            "publish_datasource": self.source,
            "publish_workbook": self.book,
            "create_extract": self.source,
            "refresh_extract": self.source,
            "validate_workbook": self.book,
        }

    def _allow(self, operation: str, item: Any) -> None:
        """Refuses unless `item` is the one thing `operation` may touch, where it may touch it."""
        if operation not in self.names or getattr(item, "name", None) != self.names[operation]:
            raise Refused(operation)
        if operation == "create_project":
            if getattr(item, "parent_id", None) or self.find_project() is not None:
                raise Refused(operation)  # only the missing top-level project
            return
        if operation == "validate_workbook":
            return  # validate-only: nothing is stored, in no project
        project = self.find_project()
        if project is None or getattr(item, "project_id", None) != project.id:
            raise Refused(operation)

    def change(self, operation: str, item: Any, path: Path | None = None, text: str = "") -> Any:
        """The site's one door: checks (operation, item), then makes that one call."""
        import tableauserverclient as tsc

        self._allow(operation, item)
        overwrite = tsc.Server.PublishMode.Overwrite
        if operation == "create_project":
            return self.server.projects.create(item)
        if operation == "publish_datasource":
            return self.server.datasources.publish(item, str(path), overwrite)
        if operation == "publish_workbook":
            return self.server.workbooks.publish(item, str(path), overwrite)
        if operation == "create_extract":
            return self.server.datasources.create_extract(item, encrypt=False)
        if operation == "refresh_extract":
            return self.server.datasources.refresh(item)
        post = self._post
        if post is None:
            import requests

            post = requests.post
        response = post(  # validate-only Validate Workbook (3.29+), never "and Upload"
            f"{self.server.workbooks.baseurl}/validateWorkbook",
            headers={"x-tableau-auth": self.server.auth_token, "Accept": "application/json"},
            files={"tableau_workbook": ("workbook.twb", text.encode(), "application/xml")},
            timeout=300,
        )
        body = response.json() if response.content else {}
        return {"status": response.status_code, **(body if isinstance(body, dict) else {})}

    # -- reading (no guard needed)

    def find_project(self) -> Any:
        """The top-level project of the spec's name, or None. Nested projects never count."""
        import tableauserverclient as tsc

        found = [
            p
            for p in tsc.Pager(self.server.projects)
            if p.name == self.project and not getattr(p, "parent_id", None)
        ]
        return found[0] if found else None

    def find_source(self) -> Any:
        """The spec's data source in that project, by the project's id, or None."""
        import tableauserverclient as tsc

        project = self.find_project()
        if project is None:
            return None
        for item in tsc.Pager(self.server.datasources):
            if item.name == self.source and getattr(item, "project_id", None) == project.id:
                return item
        return None

    # -- changing, each through `change`

    def ensure_project(self) -> Any:
        import tableauserverclient as tsc

        project = self.find_project()
        if project is not None:
            return project
        return self.change("create_project", tsc.ProjectItem(name=self.project))

    def publish_source(self, path: Path) -> Any:
        import tableauserverclient as tsc

        item = tsc.DatasourceItem(self.ensure_project().id, name=self.source)
        return self.change("publish_datasource", item, path=path)

    def publish_workbook(self, path: Path) -> Any:
        import tableauserverclient as tsc

        item = tsc.WorkbookItem(self.ensure_project().id, name=self.book, show_tabs=False)
        return self.change("publish_workbook", item, path=path)

    def extract(self) -> Any:
        """Creates the data source's extract, or refreshes it if it has one; waits for the job."""
        source = self.find_source()
        if source is None:
            raise LookupError("the data source is not in the project")
        operation = "refresh_extract" if source.has_extracts else "create_extract"
        return self.wait(self.change(operation, source).id)

    def wait(self, job_id: str, pause: float = 15, tries: int = 240) -> str:
        """The job's final status, read from the site's job list. (The REST API's Query Job
        refuses the job type `create_extracts`, so tableauserverclient's `wait_for_job` can't.)"""
        import time

        for _ in range(tries):
            jobs, _ = self.server.jobs.get()
            status = next((j.status for j in jobs if j.id == job_id), None)
            if status in {"Success", "Failed", "Cancelled"}:
                return status
            time.sleep(pause)
        return "Timeout"

    def validate_workbook(self, text: str) -> dict[str, Any]:
        """The REST API's validate-only Validate Workbook: nothing is stored on the site."""
        from types import SimpleNamespace

        return self.change("validate_workbook", SimpleNamespace(name=self.book), text=text)


# ------------------------------------------------------------------------------------- the CLI


NINE = (
    "Itay's step (N9): in Tableau Cloud, Data Sources > {name} > Connections > Edit Connection;"
    " paste the Snowflake token as the password, tick Embed, Save."
)


def read_connection() -> dict[str, str]:
    """The named Snowflake connection's server, warehouse, role and user, read in memory only."""
    sys.path.insert(0, str(ROOT / "scripts" / "gates"))
    from sfconn import connect

    with connect() as conn:
        cursor = conn.cursor()
        cursor.execute("select current_user(), current_role(), current_warehouse()")
        user, role, warehouse = cursor.fetchone()
        return {"server": conn.host, "warehouse": warehouse, "role": role, "user": user}


class Hidden:
    """Replaces any of the given values in a text: a message from a server may hold them."""

    def __init__(self, values: list[Any]):
        found: set[str] = set()
        for value in (str(v) for v in values if v):
            host = urlparse(value).netloc or value
            found |= {value, host, *(part for part in re.split(r"[.:/]", host) if len(part) > 3)}
        self.values = sorted((v for v in found if len(v) > 2), key=len, reverse=True)

    def __call__(self, text: str) -> str:
        text = re.sub(r"https?://\S+", "<set>", text)
        text = re.sub(r"\b[\w-]+(\.[\w-]+)+\.[a-z]{2,}\b", "<set>", text)  # any host name
        for value in self.values:
            text = re.sub(re.escape(value), "<set>", text, flags=re.IGNORECASE)
        return text


def _write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def _site(settings_: Any, datasource_url: str) -> dict[str, str]:
    return {
        "server": settings_.server_url,
        "site": settings_.site,
        "datasource_url": datasource_url,
    }


def _default_url(spec: dict[str, Any]) -> str:
    """The content URL Tableau gives a data source it hasn't seen: its name without spaces."""
    return re.sub(r"[^A-Za-z0-9_-]", "", spec["data_source"]["name"])


def _summary(spec: dict[str, Any], source: str, book: str) -> list[str]:
    m = model(spec)
    root = ET.fromstring(book)
    return [
        f"data source: {spec['data_source']['name']}, {len(m.tables)} tables, "
        f"{len(m.visible)} visible and {len(m.columns) - len(m.visible)} hidden columns, "
        f"{len(source.encode()) // 1024} KB",
        f"workbook: {spec['workbook']['name']}, {len(root.findall('worksheets/worksheet'))} "
        f"worksheets, {len(root.findall('dashboards/dashboard'))} dashboards, "
        f"{len(root.findall('actions/action'))} actions, {len(m.calcs)} calculated fields, "
        f"{len(book.encode()) // 1024} KB",
    ]


def _offline(
    spec: dict[str, Any],
    source: str,
    book: str,
    out: Callable[[str], None],
    datasource_url: str | None = None,
) -> bool:
    problems = validate(book)
    source_problems = validate_source(source)
    out(f"schema: workbook {len(problems)} problems, data source {len(source_problems)} problems")
    for problem in (problems + source_problems)[:10]:
        out(f"  {problem}")
    results = offline_checks(spec, source, book, datasource_url)
    passed = sum(1 for _, ok, _ in results if ok)
    for name, ok, detail in results:
        if not ok:
            out(f"  fail {name}: {detail}")
    out(f"offline checks: {passed} ok of {len(results)}")
    return not problems and not source_problems and passed == len(results)


def _online_validation(guard: Guard, book: str, hide: Hidden, out: Callable[[str], None]) -> None:
    """Tableau's validate-only Validate Workbook, reported for information only.

    On 5 December 2026 the service, for a workbook declaring 26.3, also rejected Tableau's own
    sample workbooks once their version was set to 26.3, and reported errors in its own schema
    (groups without a compositor). Its findings are printed, grouped; they don't block a publish.
    The offline XSD check, T4's checks and the published views are the gates.
    """
    try:
        found = guard.validate_workbook(book)
        errors, warnings = list(found.get("errors") or []), list(found.get("warnings") or [])
        counts: dict[str, int] = {}
        for item in errors + warnings:
            message = hide(str(item.get("message", "")))[:300]
            key = f"{item.get('severity')} <{item.get('elementName')}>: {message}"
            counts[key] = counts.get(key, 0) + 1
        status = found["status"]
    except Exception as exc:  # information only: it never stops a publish; the type only
        out(f"Tableau's Validate Workbook (information only): could not validate ({_why(exc)})")
        return
    out(
        f"Tableau's Validate Workbook (information only): status {status}, "
        f"{len(errors)} errors, {len(warnings)} warnings"
    )
    for key, count in list(counts.items())[:20]:
        out(f"  {count} x {key}")


@dataclass
class Run:
    """What one action needs: the spec, the site, the guard, and a temporary folder."""

    spec: dict[str, Any]
    layout: dict[str, Any]
    guard: Guard
    signed: Any
    connection: dict[str, str]
    work: Path
    hide: Hidden
    out: Callable[[str], None]
    replace: bool = False

    def files(self) -> tuple[str, str]:
        published = self.guard.find_source()
        url = published.content_url if published is not None else _default_url(self.spec)
        source = datasource_xml(self.spec, self.connection) if self.connection else ""
        return source, workbook_xml(self.spec, self.layout, _site(self.signed, url))


def _dry_run(r: Run) -> int:
    source, book = r.files()
    for line in _summary(r.spec, source, book):
        r.out(line)
    _write(r.work, "source.tds", source)
    _write(r.work, "workbook.twb", book)
    ok = _offline(r.spec, source, book, r.out)
    _online_validation(r.guard, book, r.hide, r.out)
    r.out("published nothing")
    return 0 if ok else 1


REPLACING = (
    "not published: {name!r} is already on the site. Replacing it wipes the embedded credential"
    " (and the extract, if it has one), and Itay must embed his token again (N9). To replace it"
    " anyway: make tableau-build ARGS='--publish-source --replace-source'"
)


def _publish_source(r: Run) -> int:
    # Once the data source exists it may hold Itay's token (N9), with or without an extract.
    if r.guard.find_source() is not None and not r.replace:
        r.out(REPLACING.format(name=r.spec["data_source"]["name"]))
        return 1
    source, book = r.files()
    if not _offline(r.spec, source, book, r.out):
        r.out("not published: the generated files fail offline")
        return 1
    item = r.guard.publish_source(_write(r.work, "source.tds", source))
    r.out(
        f"published the data source {item.name!r} into {r.spec['project']!r} without a "
        f"credential; its content URL is {item.content_url!r}"
    )
    r.out(NINE.format(name=r.spec["data_source"]["name"]))
    return 0


def _extract(r: Run) -> int:
    status = r.guard.extract()
    r.out(f"extract job finished: {status}")
    return 0 if status == "Success" else 1


def _publish_workbook(r: Run) -> int:
    published = r.guard.find_source()
    if published is None:
        r.out("not published: the data source is not on the site yet")
        return 1
    source, book = r.files()
    if not _offline(r.spec, source, book, r.out, published.content_url):
        r.out("not published: the generated files fail offline")
        return 1
    _online_validation(r.guard, book, r.hide, r.out)
    item = r.guard.publish_workbook(_write(r.work, "workbook.twb", book))
    r.out(f"published the workbook {item.name!r} into {r.spec['project']!r}")
    return 0


ACTIONS = {
    "dry-run": _dry_run,
    "publish-source": _publish_source,
    "extract": _extract,
    "publish-workbook": _publish_workbook,
}


def _why(exc: Exception) -> str:
    """An error as its type, and the REST status code if it has one: never its message."""
    code = getattr(exc, "code", None)
    return (
        f"{type(exc).__name__} {code}"
        if isinstance(code, int | str) and code
        else (type(exc).__name__)
    )


def run(
    action: str,
    *,
    tableau: Callable[[], Any],
    snowflake: Callable[[], dict[str, str]],
    out: Callable[[str], None] = print,
    folder: Path | None = None,
    post: Callable[..., Any] | None = None,
    replace: bool = False,
) -> int:
    """One `make tableau-build` action. `tableau` opens a signed-in server (a context manager
    giving (server, settings)); `snowflake` reads the connection's four fields; `post` sends the
    validate-only request (`requests.post` unless a test gives a fake); `replace` lets
    `publish-source` overwrite a data source that already exists."""
    from tab import settings

    spec = yaml.safe_load(WORKBOOK.read_text())
    layout = yaml.safe_load(LAYOUT.read_text())
    with tempfile.TemporaryDirectory(prefix="tab-build-", dir=folder) as tmp:
        try:
            # read for the data source, and so that a server's message is printed without them
            connection = snowflake() if action != "extract" else {}
            with tableau() as (server, signed):
                secrets = [signed.server_url, signed.site, signed.token_name, signed.token_secret]
                hide = Hidden([*connection.values(), *secrets, getattr(server, "auth_token", "")])
                guard = Guard(server, spec, post)
                r = Run(spec, layout, guard, signed, connection, Path(tmp), hide, out, replace)
                return ACTIONS[action](r)
        except (settings.MissingSetting, settings.SignInFailed) as exc:
            out(f"cannot run: {exc}")
        except Refused as exc:
            out(f"refused by the guard: {exc}")
        except Exception as exc:  # a message may name a server or an account: the type only
            out(f"cannot run: {_why(exc)}")
    return 1


@contextmanager
def _signed_in() -> Iterator[tuple[Any, Any]]:
    from tab import settings

    values = settings.read_settings()
    with settings.connect(values) as server:
        yield server, values


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="make tableau-build ARGS=…", description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--dry-run", "--publish-source", "--extract", "--publish-workbook"):
        group.add_argument(flag, action="store_true")
    parser.add_argument(
        "--replace-source",
        action="store_true",
        help="with --publish-source: overwrite the data source if it already exists "
        "(wipes the embedded credential; Itay must embed it again, N9)",
    )
    args = parser.parse_args(argv)
    if args.replace_source and not args.publish_source:
        parser.error("--replace-source goes with --publish-source only")
    flags = {k: v for k, v in vars(args).items() if k != "replace_source"}
    action = next(k for k, v in flags.items() if v).replace("_", "-")
    return run(action, tableau=_signed_in, snowflake=read_connection, replace=args.replace_source)


if __name__ == "__main__":
    sys.exit(main())
