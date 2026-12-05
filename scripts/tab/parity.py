"""Parity: every view's numbers against the reference SQL (docs/phases/P4.md, "Reference SQL and
parity").

`read_view` reads a view's CSV into rows, `compare` matches them with the reference's rows, and
`export` writes the CSV that `make tableau-parity` leaves in the git-ignored
`tableau/parity/export/`, for a local look. `main` runs the 17 checks in three states: it reads
each view through Tableau's REST API (read-only) and runs the rendered SQL on Snowflake. Nothing
here prints a server address, a site or a token name.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import re
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

from tab import reference, settings

ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "tableau" / "parity" / "export"
PROJECT = "Parcelo HR"
WORKBOOK = "Parcelo HR dashboards"
TOLERANCE = {"count": 0.0, "percent": 0.0001, "hours": 0.01, "days": 0.01, "usd": 0.01, "date": 0.0}
_PARTS = ("year of ", "quarter of ", "month of ", "week of ", "day of ")
_DATE_FORMS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%B %Y",
    "%B %d, %Y",
    "%d %B %Y",
    "%b %Y",
    "%b %d, %Y",
    "%d %b %Y",
)

Rows = list[dict[str, Any]]


class ViewError(ValueError):
    """A problem with a view's data. Its message is this module's own, so it may be printed."""


class NotInProject(LookupError):
    """The workbook is not in the project. Its message is this module's own."""


def normalise(name: str) -> str:
    """A column name as the matching rules see it: lower case, no date-part prefix, no brackets."""
    text = (name or "").lstrip("﻿").lower()
    text = re.sub(r"\([^)]*\)", "", text).strip()
    for part in _PARTS:
        if text.startswith(part):
            text = text[len(part) :]
            break
    return re.sub(r"[\s-]+", "_", text.strip())


def parse_date(text: str) -> dt.date:
    """A date in any of the forms Tableau shows (and ISO); ValueError if it is none of them."""
    cleaned = re.sub(r"\s+\d{1,2}:\d{2}(:\d{2})?(\s*[AP]M)?$", "", text.strip(), flags=re.I)
    for form in _DATE_FORMS:
        try:
            return dt.datetime.strptime(cleaned, form).date()
        except ValueError:
            continue
    raise ViewError(f"not a date: {text!r}")


def _number(text: str) -> float | None:
    cleaned = text.strip()
    if not cleaned or cleaned.lower() in {"null", "%null%"}:
        return None
    percent = cleaned.endswith("%")
    cleaned = cleaned.rstrip("%").replace(",", "").replace("$", "").strip()
    value = float(cleaned)
    return value / 100 if percent else value


def _dimension(column: str, text: str) -> Any:
    """A dimension cell: a date for a date column, an integer for a whole number, else the text."""
    cleaned = text.strip()
    if column.endswith("date") and cleaned:
        return parse_date(cleaned)
    plain = cleaned.replace(",", "")
    if re.fullmatch(r"-?\d+", plain):
        return int(plain)
    return cleaned


def read_view(view_csv: str, check: dict[str, Any], value_name: str) -> Rows:
    """A view's CSV as rows keyed by the check's columns.

    A view column matches a check column when their names are equal after `normalise`; `value_name`
    (the metric's name, or `data as of`) names the value column. Extra view columns are ignored.
    """
    reader = csv.reader(io.StringIO(view_csv.lstrip("﻿")))
    table = [row for row in reader if row]
    if not table:
        raise ViewError("the view has no header")
    header = [normalise(cell) for cell in table[0]]
    wanted = {
        column: (normalise(value_name) if column == "value" else column)
        for column in check["columns"]
    }
    position: dict[str, int] = {}
    for column, target in wanted.items():
        if target not in header:
            raise ViewError(f"no column matches {column!r}")
        position[column] = header.index(target)
    unit = check["unit"]
    rows: Rows = []
    for cells in table[1:]:
        row: dict[str, Any] = {}
        for column in check["columns"]:
            cell = cells[position[column]] if position[column] < len(cells) else ""
            if column != "value":
                row[column] = _dimension(column, cell) if cell.strip() else None
            elif unit == "date":
                row[column] = parse_date(cell) if cell.strip() else None
            else:
                row[column] = _number(cell)
        rows.append(row)
    return rows


def _norm_value(value: Any) -> Any:
    """One cell as the comparison sees it: a date, an integer for whole numbers, or the text."""
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, str):
        plain = value.strip().replace(",", "")
        return int(plain) if re.fullmatch(r"-?\d+", plain) else value.strip()
    if isinstance(value, bool):
        return value
    return value


def _key(row: dict[str, Any], dims: list[str]) -> tuple[Any, ...]:
    return tuple(_norm_value(row[d]) for d in dims)


def _sort_key(key: tuple[Any, ...]) -> tuple[Any, ...]:
    ranks = []
    for part in key:
        if part is None:
            ranks.append((0, 0, ""))
        elif isinstance(part, dt.date):
            ranks.append((1, part.toordinal(), ""))
        elif isinstance(part, int | float):
            ranks.append((2, float(part), ""))
        else:
            ranks.append((3, 0, str(part)))
    return tuple(ranks)


def _index(rows: Rows, dims: list[str]) -> tuple[dict[tuple[Any, ...], Any], list[tuple[Any, ...]]]:
    found: dict[tuple[Any, ...], Any] = {}
    repeated: list[tuple[Any, ...]] = []
    for row in rows:
        key = _key(row, dims)
        if key in found:
            repeated.append(key)
        found[key] = row.get("value")
    return found, repeated


def _same_value(view: Any, ref: Any, unit: str) -> bool:
    if view is None or ref is None:
        return view is None and ref is None
    if unit == "date":
        return _norm_value(view) == _norm_value(ref)
    return abs(float(view) - float(ref)) <= TOLERANCE[unit] + 1e-12


def _show(key: tuple[Any, ...]) -> str:
    return "(" + ", ".join(str(part) for part in key) + ")" if key else "(the one row)"


def compare(view_rows: Rows, ref_rows: Rows, check: dict[str, Any]) -> tuple[bool, str]:
    """Match the view's rows with the reference's on their dimension values, then their values."""
    dims = [c for c in check["columns"] if c != "value"]
    view, view_repeats = _index(view_rows, dims)
    ref, ref_repeats = _index(ref_rows, dims)
    problems: list[str] = []
    if view_repeats:
        problems.append(f"the view repeats {_show(view_repeats[0])}")
    if ref_repeats:
        problems.append(f"the reference repeats {_show(ref_repeats[0])}")
    missing = sorted(set(ref) - set(view), key=_sort_key)
    extra = sorted(set(view) - set(ref), key=_sort_key)
    if missing:
        problems.append(
            f"{len(missing)} reference rows missing from the view, first {_show(missing[0])}"
        )
    if extra:
        problems.append(f"{len(extra)} view rows not in the reference, first {_show(extra[0])}")
    wrong = [
        key
        for key in sorted(set(view) & set(ref), key=_sort_key)
        if not _same_value(view[key], ref[key], check["unit"])
    ]
    for key in wrong[:3]:
        problems.append(f"{_show(key)}: view {view[key]}, reference {ref[key]}")
    if len(wrong) > 3:
        problems.append(f"{len(wrong)} values differ in all")
    if problems:
        return False, "; ".join(problems)
    return True, f"{len(ref)} rows"


def _cell(column: str, value: Any, unit: str) -> str:
    if value is None:
        return ""
    value = _norm_value(value)
    if isinstance(value, dt.date):
        return value.isoformat()
    if column == "value" and unit != "date":
        return str(int(round(float(value)))) if unit == "count" else f"{float(value):.6f}"
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def export(view_rows: Rows, check: dict[str, Any]) -> str:
    """The view's rows as the exported CSV: the check's columns as header, sorted by dimension."""
    dims = [c for c in check["columns"] if c != "value"]
    ordered = sorted(view_rows, key=lambda row: _sort_key(_key(row, dims)))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(check["columns"])
    for row in ordered:
        writer.writerow([_cell(c, row[c], check["unit"]) for c in check["columns"]])
    return out.getvalue()


# ---------------------------------------------------------------------------- the live run


def _view_options(state: dict[str, Any]) -> Any:
    import tableauserverclient as tsc

    options = tsc.CSVRequestOptions(maxage=1)
    if state["site"] is not None:
        options.vf("site_id", str(state["site"]))
    options.parameter("date_from", _date(state["date_from"]))
    options.parameter("date_to", _date(state["date_to"]))
    return options


def _date(value: Any) -> str:
    return value.isoformat() if isinstance(value, dt.date) else str(value)


def _views(server: Any) -> dict[str, Any]:
    """The published workbook's views by name."""
    import tableauserverclient as tsc

    for book in tsc.Pager(server.workbooks):
        if book.name == WORKBOOK and book.project_name == PROJECT:
            server.workbooks.populate_views(book)
            return {view.name: view for view in book.views}
    raise NotInProject("the workbook is not in the project")


def _read_view_csv(server: Any, view: Any, state: dict[str, Any], defaults: bool) -> str:
    """The view's data. The default state is read as it is; the others send their filters."""
    import tableauserverclient as tsc

    options = tsc.CSVRequestOptions(maxage=1) if defaults else _view_options(state)
    server.views.populate_csv(view, options)
    return b"".join(view.csv).decode("utf-8-sig")


def _reference(cursor: Any, sql: str) -> Rows:
    cursor.execute(sql)
    names = [d[0].lower() for d in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def main(argv: list[str] | None = None) -> int:
    checks = reference.load()
    glossary = yaml.safe_load((ROOT / "spec" / "glossary.yml").read_text())
    names = {m["id"]: m["name"] for m in glossary["metrics"]}
    states = checks["states"]
    total = len(checks["checks"]) * len(states)
    passed = 0
    try:
        with settings.connect() as server:
            views = _views(server)
            sys.path.insert(0, str(ROOT / "scripts" / "gates"))
            from sfconn import connect

            with connect() as conn:
                cursor = conn.cursor()
                cursor.execute("use schema TEST_SANDBOX.ASSIGNMENT_ITAY")
                cursor.execute("alter session set WEEK_START = 1")
                for item in checks["checks"]:
                    passed += _run_check(server, views, cursor, checks, names, item)
    except (settings.MissingSetting, settings.SignInFailed, NotInProject) as exc:
        print(f"cannot run: {type(exc).__name__} {exc}")
        print(f"views: {passed} ok of {total}")
        return 1
    except Exception as exc:  # a message may name the server or the account: print the type only
        print(f"cannot run: {type(exc).__name__}")
        print(f"views: {passed} ok of {total}")
        return 1
    print(f"views: {passed} ok of {total}")
    return 0 if passed == total else 1


def _run_check(
    server: Any, views: dict[str, Any], cursor: Any, checks: dict[str, Any], names: dict, item: dict
) -> int:
    name = item["worksheet"]
    value_name = names[item["metric"]] if item["metric"] else "data as of"
    ok_count = 0
    view = views.get(name)
    for state_name, state in checks["states"].items():
        label = f"{name} {state_name}"
        if view is None:
            print(f"fail {label}: the workbook has no view of that name")
            continue
        try:
            text = _read_view_csv(server, view, state, defaults=state_name == "all")
            rows = read_view(text, item, value_name)
        except Exception as exc:
            print(f"fail {label}: the view's data was not read ({_why(exc)})")
            continue
        try:
            ref = _reference(cursor, reference.render(item["sql"], state_name, checks))
        except Exception as exc:
            print(f"fail {label}: the reference query failed ({type(exc).__name__})")
            continue
        ok, detail = compare(rows, ref, item)
        print(f"{'ok' if ok else 'fail'} {label}: {detail}")
        ok_count += ok
        if ok and state_name == "all":
            EXPORT.mkdir(parents=True, exist_ok=True)
            (EXPORT / f"{name}.csv").write_text(export(rows, item))
    return ok_count


def _why(exc: Exception) -> str:
    """Why a read failed, without anything a library wrote (it can carry a URL): this module's own
    message, or the type and the REST status code."""
    if isinstance(exc, ViewError):
        return str(exc)
    code = getattr(exc, "code", None)
    return f"{type(exc).__name__} {code}" if code else type(exc).__name__


if __name__ == "__main__":
    sys.exit(main())
