"""`semantic-mcp introspect tableau`: the published workbook into `inputs/tableau.json`.

`run` signs in to Tableau once with a personal access token, downloads the workbook and its
published data source (without their extracts) into a temporary folder that is deleted after the
run, signs out, and writes what the layer needs from them (docs/phases/P3.md, P3-T9):

- `data_source`: its name, every visible field with the mart table and column it reads, and the
  relationships between the tables;
- `parameters`: each parameter's name, type and default;
- `calculated_fields`: each one's internal name, caption, formula (in captions), the mart columns
  it reads, its `kind` from the formula's first line (`// glossary: <id>`, `// band: <column>` or
  `// helper: <purpose>`), and the worksheets that use it (`used_by`);
- `worksheets`: the fields on each worksheet's shelves and its filters;
- `dashboards`: the worksheets on each dashboard.

The four sign-in values are read from an env file (`TABLEAU_SERVER_URL`,
`TABLEAU_SITE_CONTENT_URL`, `TABLEAU_PAT_NAME`, `TABLEAU_PAT_SECRET`); nothing else in the file is
kept, and no value is ever printed. The output holds no server, site, token, user or connection
detail. A failure prints only this module's own message or the error's type, since a library's
message may name the server.

The downloaded files are untrusted input: they are parsed with `defusedxml`, only the one XML
member of a package is read, and nothing in them is run.
"""

from __future__ import annotations

import re
import tempfile
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree.ElementTree import Element

KEYS = (
    "TABLEAU_SERVER_URL",
    "TABLEAU_SITE_CONTENT_URL",
    "TABLEAU_PAT_NAME",
    "TABLEAU_PAT_SECRET",
)
MAX_XML_BYTES = 100 * 1024 * 1024
KIND_LINE = re.compile(r"^\s*//\s*(glossary|band|helper)\s*:\s*(.*?)\s*$", re.IGNORECASE)
REFERENCE = re.compile(r"\[([^\]]+)\]")
SHELF_REFERENCE = re.compile(r"\[([^\]]+)\]\.\[([^\]]+)\]")


class TableauError(Exception):
    """Something this module can explain. Its message is this module's own, so it may be printed:
    it never holds a server address, a site, a token or a library's message."""


class MissingSetting(TableauError):
    """A sign-in key is absent or empty. The message names only the key."""


class SignInFailed(TableauError):
    """The sign-in failed. The message holds only the type of the underlying error."""


# --- settings and sign-in ------------------------------------------------------------------------


@dataclass(frozen=True)
class Settings:
    """The four sign-in values. Their `repr` and `str` show none of them."""

    server_url: str = field(repr=False)
    site: str = field(repr=False)
    token_name: str = field(repr=False)
    token_secret: str = field(repr=False)


def _values(path: Path) -> dict[str, str]:
    """The four keys from an env file; every other line is skipped without being kept."""
    found: dict[str, str] = {}
    if not path.is_file():
        return found
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or key not in KEYS:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        found[key] = value.strip()
    return found


def read_settings(path: str | Path) -> Settings:
    """The four sign-in values from an env file; `MissingSetting` names the first missing key."""
    values = _values(Path(path))
    for key in KEYS:
        if not values.get(key):
            raise MissingSetting(f"the env file has no {key}")
    return Settings(
        server_url=values["TABLEAU_SERVER_URL"],
        site=values["TABLEAU_SITE_CONTENT_URL"],
        token_name=values["TABLEAU_PAT_NAME"],
        token_secret=values["TABLEAU_PAT_SECRET"],
    )


@contextmanager
def signed_in(settings: Settings) -> Iterator[Any]:
    """One signed-in `tableauserverclient` server, signed out on exit. A second sign-in with the
    same token ends the first session, so a run signs in once and does everything inside."""
    import tableauserverclient as tsc

    server = tsc.Server(settings.server_url, use_server_version=True)
    auth = tsc.PersonalAccessTokenAuth(
        settings.token_name, settings.token_secret, site_id=settings.site
    )
    try:
        server.auth.sign_in(auth)
    except Exception as error:  # the message may hold the server address: the type only
        raise SignInFailed(f"the sign-in failed ({type(error).__name__})") from None
    try:
        yield server
    finally:
        try:
            server.auth.sign_out()
        except Exception:  # noqa: BLE001 - signing out is best effort; the session expires anyway
            pass


def find_workbook(server: Any, name: str, project: str | None = None) -> Any:
    """The one workbook of that name (in that project, if given); TableauError otherwise."""
    import tableauserverclient as tsc

    found = [
        book
        for book in tsc.Pager(server.workbooks)
        if book.name == name and (project is None or book.project_name == project)
    ]
    where = f" in the project {project!r}" if project else ""
    if not found:
        raise TableauError(f"no workbook named {name!r}{where}")
    if len(found) > 1:
        raise TableauError(f"{len(found)} workbooks are named {name!r}{where}; give --project")
    return found[0]


def error_text(error: Exception) -> str:
    """What to print for a failure: this module's own message, else the type and any REST code."""
    if isinstance(error, TableauError):
        return str(error)
    code = getattr(error, "code", None)
    return f"{type(error).__name__} {code}" if code else type(error).__name__


# --- reading the files ---------------------------------------------------------------------------


def read_xml(path: str | Path) -> Element:
    """The XML of a `.twb` or `.tds`, or the one XML member of a `.twbx` or `.tdsx` package."""
    from defusedxml import ElementTree

    path = Path(path)
    if path.suffix.lower() in {".twbx", ".tdsx"}:
        with zipfile.ZipFile(path) as package:
            members = [
                info
                for info in package.infolist()
                if info.filename.lower().endswith((".twb", ".tds")) and "/" not in info.filename
            ]
            if len(members) != 1:
                raise TableauError(f"the package holds {len(members)} XML files, not one")
            if members[0].file_size > MAX_XML_BYTES:
                raise TableauError("the package's XML file is too large")
            return ElementTree.fromstring(package.read(members[0]))
    if path.stat().st_size > MAX_XML_BYTES:
        raise TableauError("the XML file is too large")
    return ElementTree.fromstring(path.read_bytes())


def _inner(ref: str) -> str:
    """`[name]` without its brackets."""
    ref = (ref or "").strip()
    return ref[1:-1] if ref.startswith("[") and ref.endswith("]") else ref


def _instance_parts(instance: str) -> tuple[str, str]:
    """`none:site_id:nk` gives `('none', 'site_id')`; a plain name gives `('', name)`."""
    parts = instance.split(":")
    if len(parts) >= 3:
        return parts[0], ":".join(parts[1:-1])
    return "", instance


DERIVATIONS = {
    "none": "None",
    "usr": "User",
    "tmn": "Month-Trunc",
    "tqr": "Quarter-Trunc",
    "tyr": "Year-Trunc",
    "twk": "Week-Trunc",
    "tdy": "Day-Trunc",
    "mn": "Month",
    "qr": "Quarter",
    "yr": "Year",
    "wk": "Week",
    "dy": "Day",
    "sum": "Sum",
    "avg": "Avg",
    "cnt": "Count",
    "ctd": "CountD",
    "min": "Min",
    "max": "Max",
}


def parse_source(root: Element) -> dict[str, Any]:
    """The published data source: its visible fields (name → mart table and column) and the
    relationships between its tables."""
    source = root if root.tag == "datasource" else root.find(".//datasource")
    if source is None:
        raise TableauError("the data source file has no data source")
    hidden = {c.get("name") for c in source.findall("column") if c.get("hidden") == "true"}
    captions = {c.get("name"): c.get("caption") for c in source.findall("column")}
    fields: dict[str, dict[str, str]] = {}
    by_key: dict[str, tuple[str, str]] = {}
    cols = source.find("connection/cols")
    for item in cols.findall("map") if cols is not None else []:
        key, value = item.get("key") or "", item.get("value") or ""
        pair = REFERENCE.findall(value)
        if len(pair) != 2:
            continue
        table, column = pair[0].lower(), pair[1].lower()
        by_key[_inner(key)] = (table, column)
        if key in hidden:
            continue
        name = captions.get(key) or _inner(key)
        fields[_inner(key)] = {"name": name, "table": table, "column": column}
    objects: dict[str, str] = {}
    relationships: list[dict[str, str]] = []
    graph = source.find("object-graph")
    if graph is not None:
        for item in graph.iter("object"):
            objects[item.get("id") or ""] = (item.get("caption") or "").lower()
        for relation in graph.iter("relationship"):
            first, second = relation.find("first-end-point"), relation.find("second-end-point")
            ops = [e.get("op") or "" for e in relation.findall("expression/expression")]
            if first is None or second is None or len(ops) != 2:
                continue
            ends = []
            for end, op in ((first, ops[0]), (second, ops[1])):
                table = objects.get(end.get("object-id") or "", "")
                found = by_key.get(_inner(op))
                ends.append(f"{table}.{found[1] if found else _inner(op).lower()}")
            relationships.append({"parent": ends[0], "child": ends[1]})
    return {"fields": fields, "relationships": relationships}


def _kind(formula: str) -> dict[str, Any]:
    """`kind` and its argument from the formula's first non-empty line."""
    first = next((line for line in formula.splitlines() if line.strip()), "")
    match = KIND_LINE.match(first)
    out: dict[str, Any] = {"kind": None, "glossary_id": None, "band_column": None, "purpose": None}
    if match is None:
        return out
    kind, argument = match.group(1).lower(), match.group(2) or None
    out["kind"] = kind
    out[{"glossary": "glossary_id", "band": "band_column", "helper": "purpose"}[kind]] = argument
    return out


class _Workbook:
    """The workbook's XML read against the published data source's fields."""

    def __init__(self, root: Element, source: dict[str, Any]) -> None:
        self.root = root
        self.fields: dict[str, dict[str, str]] = source["fields"]
        self.parameters: dict[str, dict[str, Any]] = {}
        self.calcs: dict[str, dict[str, Any]] = {}
        self.captions: dict[str, str] = {}
        self.main: str | None = None
        for datasource in root.findall("datasources/datasource"):
            if datasource.get("name") == "Parameters":
                for column in datasource.findall("column"):
                    name = _inner(column.get("name") or "")
                    value = (column.get("value") or "").strip()
                    if len(value) >= 2 and value[0] == value[-1] == "#":
                        value = value[1:-1]
                    elif len(value) >= 2 and value[0] == value[-1] == '"':
                        value = value[1:-1]
                    self.parameters[name] = {
                        "name": column.get("caption") or name,
                        "type": column.get("datatype"),
                        "default": value,
                    }
                continue
            if datasource.find("connection") is None:
                continue
            if self.main is not None:
                raise TableauError("the workbook has more than one data source")
            self.main = datasource.get("name")
            self.source_name = datasource.get("caption") or datasource.get("name") or ""
            for column in datasource.findall("column"):
                name = _inner(column.get("name") or "")
                if column.get("caption"):
                    self.captions[name] = column.get("caption") or name
                calculation = column.find("calculation")
                if calculation is not None and calculation.get("formula") is not None:
                    if column.get("param-domain-type") is not None:
                        continue
                    self.calcs[name] = {"raw": calculation.get("formula") or ""}
        if self.main is None:
            raise TableauError("the workbook has no data source")

    def caption(self, name: str) -> str:
        if name in self.calcs:
            return self.captions.get(name, name)
        if name in self.fields:
            return self.fields[name]["name"]
        return self.captions.get(name, name)

    def formula(self, raw: str) -> str:
        """A formula with captions in place of internal names."""

        def parameter(match: re.Match[str]) -> str:
            name = match.group(1)
            return f"[{self.parameters.get(name, {}).get('name', name)}]"

        text = re.sub(r"\[Parameters\]\.\[([^\]]+)\]", parameter, raw)
        return REFERENCE.sub(lambda m: f"[{self.caption(m.group(1))}]", text)

    def reads(self, name: str, seen: frozenset[str] = frozenset()) -> list[str]:
        """The mart columns (`table.column`) a calculated field reads, through other calcs."""
        raw = re.sub(r"\[Parameters\]\.\[[^\]]+\]", "", self.calcs[name]["raw"])
        found: set[str] = set()
        for inner in REFERENCE.findall(raw):
            if inner in self.fields:
                item = self.fields[inner]
                found.add(f"{item['table']}.{item['column']}")
            elif inner in self.calcs and inner not in seen:
                found |= set(self.reads(inner, seen | {name}))
        return sorted(found)

    def field_of(self, ref: str) -> tuple[str, str] | None:
        """(internal name, derivation) of a shelf or filter reference to the main data source."""
        match = SHELF_REFERENCE.fullmatch(ref.strip())
        if match is None or match.group(1) != self.main:
            return None
        prefix, name = _instance_parts(match.group(2))
        if not name or name.startswith(":"):
            return None
        return name, DERIVATIONS.get(prefix, prefix or "None")


def _members(element: Element) -> tuple[str, list[str]]:
    """A filter's kind and values: `all` (every value), `values`, `except` or `range`."""
    values: list[str] = []
    excluded: list[str] = []
    every = False
    for group in element.iter("groupfilter"):
        function = group.get("function")
        if function == "level-members":
            every = True
        elif function == "member":
            values.append(_unquote(group.get("member") or ""))
        elif function == "except":
            excluded += [
                _unquote(m.get("member") or "")
                for m in group.iter("groupfilter")
                if m.get("function") == "member"
            ]
    if element.get("class") == "quantitative":
        return "range", [element.findtext("min") or "", element.findtext("max") or ""]
    if excluded:
        return "except", sorted(set(excluded))
    if values:
        return "values", sorted(set(values))
    return ("all" if every else "other"), []


def _unquote(member: str) -> str:
    text = member or ""
    if len(text) >= 2 and text[0] == text[-1] == '"':
        text = text[1:-1]
    return text.replace("\\%", "%")


def _worksheet(book: _Workbook, sheet: Element) -> dict[str, Any]:
    name = sheet.get("name") or ""
    table = sheet.find("table")
    refs: list[str] = []
    if table is not None:
        for tag in ("rows", "cols"):
            refs += [m.group(0) for m in SHELF_REFERENCE.finditer(table.findtext(tag) or "")]
        for encodings in table.iter("encodings"):
            for encoding in encodings:
                if encoding.tag != "tooltip" and encoding.get("column"):
                    refs.append(encoding.get("column") or "")
    shown: dict[tuple[str, str], dict[str, Any]] = {}
    for ref in refs:
        found = book.field_of(ref)
        if found is None:
            continue
        inner, derivation = found
        shown[(inner, derivation)] = {
            "field": book.caption(inner),
            "derivation": derivation,
            "calculated": inner in book.calcs,
        }
    filters: list[dict[str, Any]] = []
    view = table.find("view") if table is not None else None
    for element in view.findall("filter") if view is not None else []:
        column = element.get("column") or ""
        if "[Action (" in column or ":Measure Names" in column:
            filters.append({"field": None, "kind": "action", "values": [], "context": False})
            continue
        found = book.field_of(column)
        if found is None:
            continue
        kind, values = _members(element)
        filters.append(
            {
                "field": book.caption(found[0]),
                "calculated": found[0] in book.calcs,
                "kind": kind,
                "values": values,
                "context": element.get("context") == "true",
            }
        )
    used = set()
    if view is not None:
        for dependencies in view.findall("datasource-dependencies"):
            if dependencies.get("datasource") != book.main:
                continue
            for column in dependencies.findall("column"):
                inner = _inner(column.get("name") or "")
                if inner in book.calcs:
                    used.add(inner)
    used |= {inner for inner, _ in shown if inner in book.calcs}
    return {
        "name": name,
        "fields": sorted(shown.values(), key=lambda f: (f["field"], f["derivation"])),
        "filters": sorted(filters, key=lambda f: (str(f["field"]), f["kind"], f["values"])),
        "_used": used,
    }


def _dashboard(board: Element) -> dict[str, Any]:
    sheets = {
        zone.get("name") or ""
        for zone in board.iter("zone")
        if zone.get("name") and not zone.get("type-v2") and not zone.get("type")
    }
    return {"name": board.get("name") or "", "worksheets": sorted(sheets)}


def parse(
    book_root: Element,
    source_root: Element,
    *,
    workbook: str,
    project: str | None,
) -> dict[str, Any]:
    """`tableau.json` from the downloaded workbook and data source (see the module's text)."""
    source = parse_source(source_root)
    book = _Workbook(book_root, source)
    sheets = [_worksheet(book, s) for s in book_root.findall("worksheets/worksheet")]
    used_by: dict[str, list[str]] = {}
    for sheet in sheets:
        for inner in sheet.pop("_used"):
            used_by.setdefault(inner, []).append(sheet["name"])
    calculated = []
    for inner, calc in book.calcs.items():
        item = {
            "name": inner,
            "caption": book.caption(inner),
            "formula": book.formula(calc["raw"]),
            "reads": book.reads(inner),
            "used_by": sorted(used_by.get(inner, [])),
        }
        item.update(_kind(item["formula"]))
        calculated.append(item)
    return {
        "version": 1,
        "workbook": workbook,
        "project": project,
        "data_source": {
            "name": book.source_name,
            "fields": sorted(source["fields"].values(), key=lambda f: f["name"]),
            "relationships": sorted(
                source["relationships"], key=lambda r: (r["parent"], r["child"])
            ),
        },
        "parameters": sorted(book.parameters.values(), key=lambda p: p["name"]),
        "calculated_fields": sorted(calculated, key=lambda c: (c["caption"], c["name"])),
        "worksheets": sorted(sheets, key=lambda s: s["name"]),
        "dashboards": sorted(
            (_dashboard(b) for b in book_root.findall("dashboards/dashboard")),
            key=lambda d: d["name"],
        ),
    }


# --- the run -------------------------------------------------------------------------------------


def fetch(server: Any, workbook: str, project: str | None, folder: Path) -> dict[str, Any]:
    """Downloads the workbook and its data source into `folder` (no extracts) and parses them."""
    import tableauserverclient as tsc

    book = find_workbook(server, workbook, project)
    path = server.workbooks.download(
        book.id, filepath=str(folder / "workbook"), include_extract=False
    )
    book_root = read_xml(path)
    captions = [
        d.get("caption") or d.get("name")
        for d in book_root.findall("datasources/datasource")
        if d.get("name") != "Parameters" and d.find("connection") is not None
    ]
    if len(captions) != 1:
        raise TableauError(f"the workbook has {len(captions)} data sources, not one")
    # The workbook's data source is the published one of the same name, in the same project.
    sources = [
        d
        for d in tsc.Pager(server.datasources)
        if d.name == captions[0] and d.project_name == book.project_name
    ]
    if len(sources) != 1:
        raise TableauError(
            f"{len(sources)} published data sources match the workbook's {captions[0]!r}, not one"
        )
    path = server.datasources.download(
        sources[0].id, filepath=str(folder / "source"), include_extract=False
    )
    source_root = read_xml(path)
    return parse(
        book_root,
        source_root,
        workbook=workbook,
        project=book.project_name if project is None else project,
    )


def run(config: Any, workbook: str, project: str | None, env_file: Path, out: Path | None) -> int:
    """`semantic-mcp introspect tableau`: 0 when `tableau.json` is written, 1 otherwise."""
    from semantic_mcp.introspect import write_json

    target = out or config.path("inputs", "tableau")
    try:
        settings = read_settings(env_file)
        with signed_in(settings) as server, tempfile.TemporaryDirectory(prefix="sm-tab-") as tmp:
            data = fetch(server, workbook, project, Path(tmp))
    except Exception as error:  # noqa: BLE001 - every failure prints only what is safe
        print(f"introspect tableau: {error_text(error)}")
        return 1
    write_json(target, data)
    kinds: dict[str, int] = {}
    for item in data["calculated_fields"]:
        kinds[str(item["kind"])] = kinds.get(str(item["kind"]), 0) + 1
    counted = ", ".join(f"{count} {kind}" for kind, count in sorted(kinds.items()))
    print(
        f"introspect tableau: wrote {config.shown(target)}: {len(data['dashboards'])} dashboards, "
        f"{len(data['worksheets'])} worksheets, {len(data['calculated_fields'])} calculated "
        f"fields ({counted})"
    )
    return 0
