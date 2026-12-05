"""Reads the XML of a downloaded data source and workbook into the pieces of the parsed workbook.

The files come from Tableau's REST API without their extract. They are untrusted input: they are
read with `defusedxml`, only their one XML member is read out of a package, and nothing in them is
run. Tableau's internal names (`[Calculation_123]`, `[Parameters].[Parameter 1]`, `[none:X:nk]`)
are turned into the names of `tableau/workbook.yml` before anything is compared
(docs/phases/P4.md, "The parsed workbook").
"""

from __future__ import annotations

import datetime as dt
import re
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import unquote
from xml.etree.ElementTree import Element

from defusedxml import ElementTree as ET

MAX_XML_BYTES = 100 * 1024 * 1024
ROOT_FIELDS = ("site_id", "department_id")  # the root's, which the dashboards filter globally


# ------------------------------------------------------------------------------ reading files


def read_xml(path: Path) -> Element:
    """The XML of a `.twb`, `.tds`, or the one XML member of a `.twbx` or `.tdsx` package."""
    if path.suffix.lower() in {".twbx", ".tdsx"}:
        with zipfile.ZipFile(path) as package:
            members = [
                info
                for info in package.infolist()
                if info.filename.lower().endswith((".twb", ".tds")) and "/" not in info.filename
            ]
            if len(members) != 1:
                raise ValueError(f"expected one XML member, found {len(members)}")
            if members[0].file_size > MAX_XML_BYTES:
                raise ValueError("the XML member is too large")
            return ET.fromstring(package.read(members[0]))
    if path.stat().st_size > MAX_XML_BYTES:
        raise ValueError("the XML file is too large")
    return ET.fromstring(path.read_bytes())


# ------------------------------------------------------------------------------------ names


def _brackets(ref: str) -> list[str]:
    return re.findall(r"\[([^\]]*)\]", ref or "")


def base_name(ref: str) -> str:
    """The field inside a reference: `[ds].[none:SITE_ID:nk]` gives `SITE_ID`."""
    groups = _brackets(ref)
    if not groups:
        return ref or ""
    last = groups[-1]
    parts = last.split(":")
    if len(parts) == 3:
        return parts[1]
    if len(parts) == 2 and parts[0] == "":
        return last  # :Measure Names and friends
    return last


class Names:
    """Maps Tableau's internal field names to the names of `workbook.yml`."""

    def __init__(self, root: Element | None, columns: dict[str, tuple[str, str]] | None = None):
        # internal name (no brackets) -> caption, from every <column> that has both
        self.captions: dict[str, str] = {}
        self.parameters: dict[str, str] = {}
        # caption -> (table, column), from the data source's own column list
        self.columns = columns or {}
        if root is not None:
            for datasource in root.iter("datasource"):
                is_parameters = datasource.get("name") == "Parameters"
                for column in datasource.findall("column"):
                    name = (column.get("name") or "")[1:-1]
                    caption = column.get("caption") or name
                    (self.parameters if is_parameters else self.captions)[name] = caption
            for column in root.iter("column"):  # worksheets repeat the columns they use
                name = (column.get("name") or "")[1:-1]
                if name and column.get("caption") and name not in self.captions:
                    if name not in self.parameters:
                        self.captions[name] = column.get("caption") or name

    def caption(self, ref: str) -> str:
        """The display name (caption) of a field reference."""
        name = base_name(ref)
        if ref.startswith("[Parameters]."):
            return self.parameters.get(name, name)
        return self.captions.get(name, name)

    def qualified(self, ref: str) -> str:
        """`table.column` for a mart column, the caption for anything else (calculations)."""
        caption = self.caption(ref)
        found = self.columns.get(caption)
        return f"{found[0]}.{found[1]}" if found else caption

    def formula(self, text: str) -> str:
        """A formula in the Tableau names of decision 2 (captions in place of internal names)."""

        def parameter(match: re.Match[str]) -> str:
            return f"[{self.parameters.get(match.group(1), match.group(1))}]"

        def field(match: re.Match[str]) -> str:
            return f"[{self.captions.get(match.group(1), match.group(1))}]"

        text = re.sub(r"\[Parameters\]\.\[([^\]]+)\]", parameter, text)
        return re.sub(r"\[([^\]]+)\]", field, text)


# -------------------------------------------------------------------------- the data source


def _datasources(root: Element) -> list[Element]:
    """The root's <datasource> elements that hold a connection (the parameters' one does not)."""
    found = [d for d in root.iter("datasource") if d.get("name") != "Parameters"]
    if root.tag == "datasource":
        return [root]
    return [d for d in found if d.find("connection") is not None]


_MOMENT_FORMS = (
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S",
    "%m/%d/%Y %I:%M:%S %p",  # `update-time` on the extract's connection
)
_FAILED = {"failed", "failure", "error", "cancelled", "canceled"}


def _moment(text: str | None) -> dt.datetime | None:
    """A time as Tableau writes it in an extract's record (UTC), or None if it is not one."""
    cleaned = (text or "").strip().rstrip("Z")
    for form in _MOMENT_FORMS:
        try:
            return dt.datetime.strptime(cleaned, form).replace(tzinfo=dt.UTC)
        except ValueError:
            continue
    return None


def _succeeded(event: Element) -> bool:
    """A refresh event counts unless it is marked as failed (Tableau writes none for a failure)."""
    marks = (event.get(key) or "" for key in ("status", "result", "state"))
    if any(mark.strip().lower() in _FAILED for mark in marks):
        return False
    return not any(event.get(key) for key in ("error", "error-message", "failure"))


def extract_refreshed_at(extract: Element | None) -> str | None:
    """When the extract was last refreshed, in ISO UTC, from the extract's own record.

    That is the end (else the start) of the latest successful `<refresh-event>`; with no event, the
    `update-time` of the extract's connection. A republish or a connection edit moves neither.
    None when the record holds neither.
    """
    if extract is None:
        return None
    moments = [
        _moment(event.get("timestamp-end") or event.get("timestamp-start"))
        for event in extract.iter("refresh-event")
        if _succeeded(event)
    ]
    found = [m for m in moments if m is not None]
    if not found:
        found = [
            m for m in (_moment(c.get("update-time")) for c in extract.iter("connection")) if m
        ]
    return max(found).isoformat() if found else None


def parse_source(root: Element) -> dict[str, Any]:
    """The data source's file as: kind, extract, root, relationships, visible columns, fields."""
    source = _datasources(root)[0]
    kinds = {c.get("class") for c in source.iter("connection") if c.get("class")}
    kind = "snowflake" if "snowflake" in kinds else (sorted(kinds - {"federated"}) or [None])[0]
    extract = source.find("extract")
    has_extract = extract is not None and extract.get("enabled", "true") != "false"
    hidden = {c.get("name") for c in source.findall("column") if c.get("hidden") == "true"}
    captions = {c.get("name"): c.get("caption") for c in source.findall("column")}

    cols = source.find("connection/cols")
    fields: dict[str, tuple[str, str]] = {}
    visible: dict[str, list[str]] = {}
    for item in cols.findall("map") if cols is not None else []:
        key, value = item.get("key"), item.get("value")
        pair = _brackets(value)
        if key in hidden or len(pair) != 2:
            continue
        table = pair[0].lower()
        caption = captions.get(key) or key[1:-1]
        # `site_id (mart_fct_employee_day)` is the column `site_id` of that table (decision 2)
        shown = caption[: -len(f" ({table})")] if caption.endswith(f" ({table})") else caption
        visible.setdefault(table, []).append(shown)
        fields[caption] = (table, shown)

    graph = source.find("object-graph")
    objects: dict[str, str] = {}
    relationships: list[dict[str, str]] = []
    if graph is not None:
        for item in graph.findall("objects/object"):
            objects[item.get("id") or ""] = (item.get("caption") or "").lower()
        for rel in graph.findall("relationships/relationship"):
            ends = [
                rel.find("first-end-point").get("object-id"),
                rel.find("second-end-point").get("object-id"),
            ]
            ops = [e.get("op") or "" for e in rel.findall("expression/expression")]
            if len(ops) != 2:
                continue
            relationships.append(
                {
                    "parent": f"{objects[ends[0]]}.{_column(ops[0], objects[ends[0]], source)}",
                    "child": f"{objects[ends[1]]}.{_column(ops[1], objects[ends[1]], source)}",
                }
            )
    children = {r["child"].split(".")[0] for r in relationships}
    roots = [
        r["parent"].split(".")[0]
        for r in relationships
        if r["parent"].split(".")[0] not in children
    ]
    return {
        "kind": kind,
        "has_extract": has_extract,
        "refreshed_at": extract_refreshed_at(extract) if has_extract else None,
        "root": roots[0] if roots else None,
        "relationships": relationships,
        "visible_columns": visible,
        "fields": fields,
    }


def _column(op: str, table: str, source: Element) -> str:
    """The column a relationship expression names: through the data source's own column map."""
    cols = source.find("connection/cols")
    key = f"[{base_name(op)}]"
    if cols is not None:
        for item in cols.findall("map"):
            if item.get("key") == key:
                pair = _brackets(item.get("value"))
                return pair[-1].lower()
    return base_name(op).lower()


# ------------------------------------------------------------------------------- the workbook


def _text(runs: Element | None) -> str:
    """The text of a <formatted-text>, with Tableau's line markers and field references removed."""
    if runs is None:
        return ""
    text = "".join((run.text or "") for run in runs.findall("run"))
    text = re.sub(r"<\[[^>]*\]>", "", text).replace("Æ", "")
    return text


def _unquote(member: str) -> str:
    text = member or ""
    if len(text) >= 2 and text[0] == text[-1] == '"':
        text = text[1:-1]
    return text.replace("\\%", "%")


def _filter_values(element: Element) -> list[str]:
    values: list[str] = []
    for group in element.iter("groupfilter"):
        function = group.get("function")
        if function == "member":
            values.append(_unquote(group.get("member") or ""))
        elif function == "except":
            values.append(
                "not "
                + ",".join(
                    _unquote(m.get("member") or "")
                    for m in group.iter("groupfilter")
                    if m.get("function") == "member"
                )
            )
    return values


def _worksheet(sheet: Element, names: Names, calc: set[str]) -> dict[str, Any]:
    view = sheet.find("table/view")
    filters: list[str] = []
    context: list[str] = []
    chart: dict[str, list[str]] = {}
    globals_: set[str] = set()
    for element in view.findall("filter") if view is not None else []:
        column = element.get("column") or ""
        if not column or ":Measure Names" in column or "[Action (" in column:
            continue
        caption = names.caption(column)
        values = _filter_values(element)
        if caption in calc:
            # a helper counts as set only when it is on True; left on all values it does not
            label = caption if values == ["true"] else f"{caption} = {','.join(values) or '(all)'}"
            filters.append(label)
            if element.get("context") == "true":
                context.append(label)
            continue
        qualified = names.qualified(column)
        is_root = qualified.split(".")[-1] in ROOT_FIELDS and qualified.startswith(
            "mart_dim_department"
        )
        if is_root and not values:  # left on all values: the dashboard's control reaches it
            globals_.add(qualified)
            continue
        chart[qualified] = values or ["(all)"]
    colours: dict[str, dict[str, str]] = {}
    for style in sheet.iter("encoding"):
        if style.get("attr") != "color" or style.get("type") != "palette":
            continue
        field = names.qualified(style.get("field") or "")
        mapping = colours.setdefault(field, {})
        for item in style.findall("map"):
            for bucket in item.findall("bucket"):
                mapping[_unquote(bucket.text or "")] = (item.get("to") or "").upper()
    tooltips = [_text(tip.find("formatted-text")) for tip in sheet.iter("customized-tooltip")]
    return {
        "name": sheet.get("name"),
        "filters": filters,
        "context": context,
        "chart_filters": chart,
        "colours": colours,
        "tooltip": "\n".join(t for t in tooltips if t),
        "_global": globals_,
    }


def _dashboard_sheets(board: Element) -> list[str]:
    found: list[str] = []
    for zone in board.iter("zone"):
        name = zone.get("name")
        if name and not zone.get("type-v2") and name not in found:
            found.append(name)
    return found


def _dashboard(board: Element, names: Names, sheets: dict[str, dict[str, Any]]) -> dict[str, Any]:
    name = board.get("name") or ""
    on_board = _dashboard_sheets(board)
    title = ""
    if any(z.get("type-v2") == "title" for z in board.iter("zone")):
        title = _text(board.find("layout-options/title/formatted-text"))
    controls: list[str] = []
    for zone in board.iter("zone"):
        kind, param = zone.get("type-v2"), zone.get("param") or ""
        if kind == "paramctrl":
            label = names.caption(param)
        elif kind == "filter":
            label = names.qualified(param)
            # every filter control is reported; one that does not reach every worksheet, on all
            # values, is not the specified control and is named as such
            if any(label not in sheets.get(s, {}).get("_global", set()) for s in on_board):
                label += " (not on every worksheet)"
        else:
            continue
        if label not in controls:
            controls.append(label)
    return {
        "name": name,
        "title": title,
        "worksheets": on_board,
        "controls": controls,
        "actions": [],
    }


def _action(
    action: Element, names: Names, boards: dict[str, dict[str, Any]]
) -> dict[str, Any] | None:
    source = action.find("source")
    command = action.find("command")
    if source is None or command is None:
        return None
    board_name = source.get("dashboard") or ""
    board = boards.get(board_name)
    if board is None:
        return None
    params = {p.get("name"): p.get("value") or "" for p in command.findall("param")}
    sheets = board["worksheets"]
    if source.get("worksheet"):
        sources = [source.get("worksheet")]
    else:
        excluded = {e.get("name") for e in source.findall("exclude-sheet")}
        sources = [s for s in sheets if s not in excluded]
    excluded_targets = {s for s in params.get("exclude", "").split(",") if s}
    targets = [s for s in sheets if s not in excluded_targets]
    kind = {"tsc:tsl-filter": "filter", "tsc:brush": "highlight"}.get(
        command.get("command"), command.get("command")
    )
    fields: list[str] = []
    if params.get("field-captions"):
        fields = [names.qualified(f"[{f}]") for f in params["field-captions"].split(",")]
    link = action.find("link")
    if link is not None and not fields:
        # Tableau writes the link as `tsl:<board>?%5B<source>%5D.%5B<field>%5D~s0=<[<field>]~na>`,
        # joined by `&`: decoded, each field is the name after the data source's brackets
        expression = unquote(link.get("expression") or "")
        fields = [
            names.qualified(f"[{m}]") for m in re.findall(r"\]\.\[([^\]]+)\]~s\d*=", expression)
        ]
        fields = fields or [
            names.qualified(f"[{m}]") for m in re.findall(r"=<\[([^\]]+)\]~", expression)
        ]
    if params.get("special-fields") and not fields:
        fields = [f"({params['special-fields']} fields)"]
    return {
        "dashboard": board_name,
        "source": sources[0] if len(sources) == 1 else ",".join(sources),
        "targets": targets,
        "kind": kind,
        "fields": fields,
    }


def _data_source_label(item: Element, published: str | None = None) -> str:
    """A workbook data source's caption when it is the published one, else the caption with its
    kind: a copy that connects on its own is not the published data source.

    It is the published one when its connection is `sqlproxy` and, if `published` (the data
    source's content URL on the site) is given, its `dbname` is not empty and equals that. An
    empty `published` (the site gave none) matches nothing. Without `published` (None: fake
    records) the `dbname` is not checked.
    """
    caption = item.get("caption") or item.get("name") or ""
    connection = item.find("connection")
    kind = (connection.get("class") if connection is not None else None) or "unknown"
    if kind == "sqlproxy":
        dbname = connection.get("dbname") or ""
        if published is None or (dbname and dbname == published):
            return caption
        return f"{caption} (sqlproxy to {dbname or 'no data source'})"
    inner = sorted({c.get("class") or "" for c in item.iter("connection")} - {"federated", ""})
    return f"{caption} (embedded {inner[0] if inner else kind})"


def parse_workbook(
    root: Element, columns: dict[str, tuple[str, str]], published: str | None = None
) -> dict[str, Any]:
    """The workbook's file as: data sources, parameters, calculated fields, sheets, dashboards.

    `published` is the published data source's content URL, which a `sqlproxy` connection must
    name to count as the published data source (None: not checked)."""
    names = Names(root, columns)
    book_sources = [
        d for d in root.findall("datasources/datasource") if d.get("name") != "Parameters"
    ]
    parameters = []
    for datasource in root.findall("datasources/datasource"):
        if datasource.get("name") != "Parameters":
            continue
        for column in datasource.findall("column"):
            if column.get("param-domain-type") is None:
                continue
            value = (column.get("value") or "").strip("#")
            parameters.append(
                {
                    "name": column.get("caption") or (column.get("name") or "")[1:-1],
                    "default": value,
                }
            )
    calculated: list[dict[str, str]] = []
    for datasource in book_sources:
        for column in datasource.findall("column"):
            calculation = column.find("calculation")
            if calculation is None or calculation.get("formula") is None:
                continue
            calculated.append(
                {
                    "caption": column.get("caption") or (column.get("name") or "")[1:-1],
                    "formula": names.formula(calculation.get("formula") or ""),
                }
            )
    calc_names = {c["caption"] for c in calculated}
    sheets = [_worksheet(s, names, calc_names) for s in root.findall("worksheets/worksheet")]
    by_name = {s["name"]: s for s in sheets}
    boards = [_dashboard(b, names, by_name) for b in root.findall("dashboards/dashboard")]
    by_board = {b["name"]: b for b in boards}
    for action in root.findall("actions/action"):
        item = _action(action, names, by_board)
        if item is not None:
            by_board[item.pop("dashboard")]["actions"].append(item)
    for sheet in sheets:
        sheet.pop("_global")
    return {
        "data_sources": [
            _data_source_label(d, published)
            for d in book_sources
            if d.find("connection") is not None
        ],
        "parameters": parameters,
        "calculated_fields": calculated,
        "worksheets": sheets,
        "dashboards": boards,
    }
