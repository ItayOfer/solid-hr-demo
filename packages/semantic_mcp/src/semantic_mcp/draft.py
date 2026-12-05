"""The draft: a semantic layer written by fixed rules from what the client already has.

`draft(config, inputs)` reads the warehouse input, the dbt input, the glossary and the vocabulary
packs, and returns the layer as plain data (format v1, semantic/README.md) with the notes the
review page shows. The same inputs always give the same draft. Wherever a rule can't settle a
choice, the draft says so: in the metric's `flags`, or, for a table or a dimension (which have no
flags field), in the notes.

The rules, in short:

- **Tables:** every table whose name starts with a layer prefix (`core_`, `mart_`), with its
  comment, columns, primary key (dbt `unique` tests), lineage (`built_from` for a mart, `feeds`
  for a core table) and each column's privacy, from its name, type and comment.
- **Privacy:** person names, birth dates, gender and the like are `personal`; email, phone and
  postal addresses are `contact`; money columns about pay (pay, salary, wage, bonus, a rate in a
  currency) are `pay`, but only on a table with the person column, so a department's pay cost is
  organisational finance, not personal.
- **Joins:** the mart `relationships` tests.
- **Facts:** marts whose names start with `fact_prefix`. A fact's time column is its date column in
  the primary key, else the finest-grained date column with a relationship; its grain is `month`
  when every date is the first of a month, else `day`.
- **Dimensions:** each foreign key of a fact (but not the person column or a date), named after
  its role (`manager_employee_id` is `manager`); each short text column of a fact; each whole
  number of months, weeks, years or levels; and each attribute of a dimension table (except the
  person's own table), reached through the same-named foreign key, else through a key the rule
  picks and flags. Values and labels come from the warehouse.
- **Glossary metrics:** from each worked example's SQL, parsed with sqlglot (see
  `GlossaryReader`).
- **Warehouse metrics:** a sum of each additive hours, days or dollars column of each fact, and a
  row count per fact, each flagged as not in the glossary.
- **Tableau fields** (`map_tableau`), when `inputs.tableau` names a file: each calculated field by
  the kind its formula's first line gives. A glossary field joins its metric's `sources.tableau`,
  flagged when the glossary id is missing or unknown, or when its formula reads other columns than
  the metric; a band field joins the `sources.tableau` of the dimension on its column; a helper
  field is only listed, in the review page's table notes.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import sqlglot
import yaml
from sqlglot import exp

VOCABULARIES = Path(__file__).resolve().parent / "vocabularies"

# --- small helpers -------------------------------------------------------------------------------


def tokens(name: str) -> list[str]:
    return [t for t in re.split(r"[^a-z0-9]+", name.lower()) if t]


def words(text: str) -> str:
    """Lower case, with hyphens, underscores and apostrophes as spaces, single-spaced."""
    return " ".join(re.sub(r"[-_'’]", " ", text.lower()).split())


def contains(text: str, phrase: str) -> bool:
    """Whether `phrase` starts a word in `text` (both put through `words`)."""
    phrase = words(phrase)
    return bool(phrase) and re.search(r"(?<![a-z0-9])" + re.escape(phrase), words(text)) is not None


def sql_text(node: exp.Expression) -> str:
    """sqlglot's Snowflake text of an expression, with keywords and functions in lower case.
    Quoted text and quoted names keep their case. `not x is null` is written `x is not null`."""
    if isinstance(node, exp.Not) and isinstance(node.this, exp.Is):
        if isinstance(node.this.expression, exp.Null):
            return f"{sql_text(node.this.this)} is not null"
    text = node.sql(dialect="snowflake")
    out, quote = [], None
    for char in text:
        if quote:
            out.append(char)
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
            out.append(char)
        else:
            out.append(char.lower())
    return "".join(out)


def unparen(node: exp.Expression) -> exp.Expression:
    while isinstance(node, exp.Paren):
        node = node.this
    return node


def conjuncts(node: exp.Expression | None) -> list[exp.Expression]:
    if node is None:
        return []
    if isinstance(node, exp.Where):
        node = node.this
    if isinstance(node, exp.And):
        return conjuncts(node.left) + conjuncts(node.right)
    inner = unparen(node)
    if isinstance(inner, exp.And):
        return conjuncts(inner)
    return [node]


def literal_value(node: exp.Expression) -> Any:
    """A literal's Python value (text, number, boolean or date); raises ValueError otherwise."""
    node = unparen(node)
    if isinstance(node, exp.Boolean):
        return bool(node.this)
    if isinstance(node, exp.Cast) and node.to.is_type("date"):
        return dt.date.fromisoformat(literal_value(node.this))
    if isinstance(node, exp.Neg):
        return -literal_value(node.this)
    if isinstance(node, exp.Literal):
        if node.is_string:
            return node.this
        number = float(node.this)
        return int(number) if number.is_integer() and "." not in node.this else number
    raise ValueError(f"not a literal: {node.sql()}")


def month_end(day: dt.date) -> dt.date:
    following = dt.date(day.year + day.month // 12, day.month % 12 + 1, 1)
    return following - dt.timedelta(days=1)


def sentence_case(text: str) -> str:
    return text[:1].upper() + text[1:]


def name_of(identifier: str) -> str:
    return sentence_case(identifier.replace("_", " "))


def first_sentence(text: str) -> str:
    text = " ".join(text.split())
    match = re.match(r"(.+?[.!?])(\s|$)", text)
    return match.group(1) if match else text


def clauses(text: str) -> list[str]:
    """A text cut at sentence ends and semicolons."""
    parts = re.split(r"(?<=[.;!?])\s+|;\s*", " ".join(str(text).split()))
    return [p.strip() for p in parts if p.strip()]


# --- vocabulary ----------------------------------------------------------------------------------


@dataclass
class Vocabulary:
    terms: dict[str, list[str]] = field(default_factory=dict)
    areas: dict[str, list[str]] = field(default_factory=dict)

    def synonyms(self, name: str, limit: int = 4) -> list[str]:
        """Synonyms for a name: each term it contains, replaced by each of the term's synonyms.
        A term inside a longer term already found is skipped ("overtime" in "overtime hours")."""
        base = words(re.sub(r"\(.*?\)", "", name))
        found: list[str] = []
        matched: list[str] = []
        for term in sorted(self.terms, key=lambda t: (-len(words(t)), t)):
            phrase = words(term)
            pattern = r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])"
            if not re.search(pattern, base) or any(
                re.search(pattern, longer) for longer in matched
            ):
                continue
            matched.append(phrase)
            for synonym in self.terms[term]:
                candidate = " ".join(re.sub(pattern, synonym, base).split())
                if candidate != base and candidate not in found:
                    found.append(candidate)
        return found[:limit]

    def area(self, *texts: str) -> str | None:
        for area, keys in self.areas.items():
            if any(key in text for text in texts for key in keys):
                return area
        return None


def load_vocabulary(names: list[str]) -> Vocabulary:
    vocabulary = Vocabulary()
    for name in names:
        data = yaml.safe_load((VOCABULARIES / f"{name}.yml").read_text(encoding="utf-8")) or {}
        for term, synonyms in (data.get("terms") or {}).items():
            vocabulary.terms.setdefault(str(term), []).extend(str(s) for s in synonyms)
        for area, keys in (data.get("areas") or {}).items():
            vocabulary.areas.setdefault(str(area), []).extend(str(k) for k in keys)
    return vocabulary


# --- privacy -------------------------------------------------------------------------------------

PERSONAL_NAMES = {
    "first_name",
    "last_name",
    "middle_name",
    "full_name",
    "given_name",
    "family_name",
    "maiden_name",
    "preferred_name",
    "surname",
}
PERSONAL_TOKENS = {"birth", "dob", "gender", "sex", "ethnicity", "nationality", "ssn", "passport"}
PERSONAL_PHRASES = ("date of birth", "given name", "family name", "first name", "last name")
CONTACT_TOKENS = {"email", "phone", "mobile", "address", "postcode", "postal", "zip"}
CONTACT_PHRASES = ("email", "phone number", "postal address", "home address")
PAY_TOKENS = {"pay", "salary", "wage", "wages", "compensation", "bonus"}
CURRENCY_TOKENS = {"usd", "eur", "gbp", "amount"}


def column_privacy(name: str, type_kind: str, comment: str, person_grain: bool) -> str:
    """`personal`, `contact`, `pay` or `none`, from a column's name, type and comment."""
    parts = set(tokens(name))
    if name in PERSONAL_NAMES or parts & PERSONAL_TOKENS:
        return "personal"
    if any(contains(comment, p) for p in PERSONAL_PHRASES):
        return "personal"
    if parts & CONTACT_TOKENS or any(contains(comment, p) for p in CONTACT_PHRASES):
        return "contact"
    money = parts & PAY_TOKENS or ("rate" in parts and parts & CURRENCY_TOKENS)
    identifier = name.endswith(("_id", "_key"))
    if person_grain and type_kind == "number" and money and not identifier:
        return "pay"
    return "none"


# --- reading the inputs --------------------------------------------------------------------------


def type_kind(type_text: str) -> str:
    from semantic_mcp.layer import type_kind as kind

    return kind(type_text)


@dataclass
class Draft:
    """The drafted layer (plain data) and the notes only the review page shows."""

    data: dict[str, Any]
    table_notes: dict[str, list[str]]
    dimension_notes: dict[str, list[str]]
    glossary: dict[str, dict[str, Any]] = field(default_factory=dict)
    outside_grain: dict[str, list[str]] = field(default_factory=dict)


class Schema:
    """The warehouse and dbt inputs, read together."""

    def __init__(self, config: Any, warehouse: dict, dbt: dict) -> None:
        self.config = config
        layers = config.data["layers"]
        self.core_prefix, self.mart_prefix = layers["core"], layers["mart"]
        self.fact_prefix = config.data["fact_prefix"]
        self.dim_prefix = config.data.get("dimension_prefix", "")
        self.person = config.data["privacy"]["person_column"]
        calendar = config.warehouse["calendar"]
        self.calendar = calendar["table"]
        self.max_values = config.max_category_values
        self.tables = {
            t["name"].lower(): t
            for t in warehouse["tables"]
            if t["name"].lower().startswith((self.core_prefix, self.mart_prefix))
        }
        self.models = {m["name"]: m for m in dbt["models"]}
        self.relations: dict[tuple[str, str], tuple[str, str]] = {}
        for model in dbt["models"]:
            if model["name"] not in self.tables:
                continue
            for column in model["columns"]:
                for test in column["tests"]:
                    target = test.get("to")
                    if test["name"] == "relationships" and target in self.tables:
                        self.relations[(model["name"], column["name"])] = (target, test["field"])

    # tables and columns

    def columns(self, table: str) -> list[dict[str, Any]]:
        return self.tables[table]["columns"]

    def column(self, table: str, name: str) -> dict[str, Any] | None:
        return next((c for c in self.columns(table) if c["name"] == name), None)

    def is_integer(self, table: str, name: str) -> bool:
        column = self.column(table, name)
        whole = r"NUMBER\(\d+,\s*0\)|INT|INTEGER|BIGINT|SMALLINT|TINYINT|BYTEINT"
        return column is not None and bool(re.fullmatch(whole, column["type"].upper()))

    def person_grain(self, table: str) -> bool:
        return self.column(table, self.person) is not None

    def is_mart(self, table: str) -> bool:
        return table.startswith(self.mart_prefix)

    def facts(self) -> list[str]:
        return sorted(t for t in self.tables if t.startswith(self.fact_prefix))

    def dimension_tables(self) -> list[str]:
        return sorted(
            t
            for t in self.tables
            if t.startswith(self.dim_prefix) and t not in self.facts() and self.is_mart(t)
        )

    def primary_key(self, table: str) -> list[str]:
        model = self.models.get(table)
        if model is None:
            return []
        for column in model["columns"]:
            if any(t["name"] == "unique" for t in column["tests"]):
                return [column["name"]]
        for test in model["tests"]:
            if test["name"] == "unique" and test.get("column_name"):
                try:
                    tree = sqlglot.parse_one(test["column_name"], read="snowflake")
                except sqlglot.errors.SqlglotError:
                    continue
                found = tree.find_all(exp.Column, bfs=False)  # in the order written
                names = list(dict.fromkeys(c.name.lower() for c in found))
                if names and all(self.column(table, n) for n in names):
                    return names
        return []

    def lineage(self, table: str) -> list[str]:
        model = self.models.get(table)
        return sorted(p for p in (model or {}).get("depends_on", []) if p in self.tables)

    def foreign_keys(self, table: str) -> dict[str, tuple[str, str]]:
        """column → (table, column) it points to, in column order."""
        return {
            c["name"]: self.relations[(table, c["name"])]
            for c in self.columns(table)
            if (table, c["name"]) in self.relations
        }

    def values(self, table: str, column: str) -> list[str] | None:
        found = self.column(table, column)
        return None if found is None else found.get("values")

    def label_column(self, table: str, key: str) -> str | None:
        for suffix in ("_name", "_title"):
            for column in self.columns(table):
                if column["name"] != key and column["name"].endswith(suffix):
                    return column["name"]
        return None

    def labelled_values(self, table: str, key: str) -> list[dict[str, Any]] | None:
        """The key's values with their display names, from a small table's rows."""
        rows = self.tables[table].get("rows")
        label = self.label_column(table, key)
        if rows is None:
            values = self.values(table, key)
            return None if values is None else [{"value": v, "label": v} for v in values]
        out = {}
        for row in rows:
            value = row.get(key)
            if value is not None:
                out[value] = row.get(label) or value if label else value
        return [{"value": v, "label": out[v]} for v in sorted(out)] or None

    # time

    def time_column(self, table: str) -> tuple[str, str] | None:
        """The fact's time column and its grain, by the rules in the module docstring."""
        dates = [c for c in self.columns(table) if type_kind(c["type"]) == "date" and "first" in c]
        if not dates:
            return None
        key = self.primary_key(table)
        in_key = [c for c in dates if c["name"] in key]
        related = [c for c in dates if (table, c["name"]) in self.relations]
        pool = in_key or related or dates
        pool = sorted(pool, key=lambda c: (bool(c.get("month_starts_only")),))
        chosen = pool[0]
        return chosen["name"], "month" if chosen.get("month_starts_only") else "day"

    def time_range(self, table: str, column: str) -> tuple[dt.date, dt.date]:
        found = self.column(table, column)
        return dt.date.fromisoformat(found["first"]), dt.date.fromisoformat(found["last"])


# --- the drafter ---------------------------------------------------------------------------------

ADDITIVE_UNITS = {"hours": "hours", "days": "days", "usd": "usd"}
NOT_ADDITIVE = {
    "annualized",
    "annual",
    "yearly",
    "rate",
    "pct",
    "avg",
    "average",
    "level",
    "tenure",
    "streak",
    "minutes",
    "headcount",
    "count",
}
NUMBER_DIMENSION_WORDS = {"months", "weeks", "years", "level"}
GRAIN_STOPWORDS = {"or", "and", "the", "of", "by", "a", "an"}
CHOICE = re.compile(r"(?<![a-z])(filter|filters|filtered|filtering|usually|optionally)(?![a-z])")


class Drafter:
    def __init__(self, config: Any, schema: Schema, glossary: dict, vocabulary: Vocabulary):
        self.config = config
        self.schema = schema
        self.glossary = glossary
        self.vocabulary = vocabulary
        self.table_notes: dict[str, list[str]] = {}
        self.dimension_notes: dict[str, list[str]] = {}
        self.dimensions: dict[str, dict[str, Any]] = {}
        self.outside: dict[str, list[str]] = {}
        self.path_choices: dict[tuple[str, str, tuple[str, ...]], list[str]] = {}

    def fact_flags(self, table: str) -> list[str]:
        """Flags every metric on a fact carries: the dimension paths a rule had to pick."""
        out = []
        for (fact, chosen, others), names in sorted(self.path_choices.items()):
            if fact != table:
                continue
            listed = ", ".join(sorted(names))
            said = (self.schema.column(fact, chosen) or {}).get("comment") or ""
            out.append(
                f"Dimensions {listed} reach {fact} through {chosen}"
                + (f" (not {', '.join(others)})" if others else "")
                + f", because {fact} has no same-named key."
                + (f" {chosen}: {said}" if said else "")
                + f" Rows with no {chosen} fall into the empty group for these dimensions;"
                " check the path."
            )
        start = self.history_start(table)
        if start is not None:
            first, common = start
            comment = " ".join(str(self.schema.tables[table].get("comment") or "").split())
            out.append(
                f"Data may be incomplete before {common.isoformat()}: {table} starts on "
                f"{first.isoformat()}, the other facts on {common.isoformat()}, so a request "
                f"with no range takes in the earlier years. Its description: {comment}"
            )
        return out

    def history_start(self, table: str) -> tuple[dt.date, dt.date] | None:
        """`(first, common start)` when the fact's data starts earlier than the month the other
        facts all have data from (their latest first date, taken to its month's start, so a fact
        starting on 3 January doesn't flag one starting on 1 January). None otherwise."""
        firsts = {}
        for fact in self.schema.facts():
            time = self.time_of(fact)
            if time is not None:
                firsts[fact] = time["first"]
        if table not in firsts or len(firsts) < 2:
            return None
        common = max(day for fact, day in firsts.items() if fact != table).replace(day=1)
        return (firsts[table], common) if firsts[table] < common else None

    # tables

    def privacy_of(self, table: str, column: dict[str, Any]) -> str:
        return column_privacy(
            column["name"],
            type_kind(column["type"]),
            column.get("comment") or "",
            self.schema.person_grain(table),
        )

    def table(self, name: str) -> dict[str, Any]:
        schema = self.schema
        source = schema.tables[name]
        model = schema.models.get(name) or {}
        out: dict[str, Any] = {
            "name": name,
            "layer": "mart" if schema.is_mart(name) else "core",
            "description": source.get("comment") or model.get("description") or "",
            "primary_key": schema.primary_key(name),
        }
        if not out["primary_key"]:
            self.table_notes.setdefault(name, []).append(
                "No dbt unique test names its primary key; no join can point to it."
            )
        if schema.is_mart(name):
            out["built_from"] = schema.lineage(name)
        else:
            out["feeds"] = sorted(
                t for t in schema.tables if schema.is_mart(t) and name in schema.lineage(t)
            )
        out["columns"] = [
            {
                "name": c["name"],
                "type": c["type"],
                "description": c.get("comment") or "",
                "privacy": self.privacy_of(name, c),
            }
            for c in source["columns"]
        ]
        if schema.is_mart(name) and not name.startswith(schema.fact_prefix):
            referenced = any(
                target == name
                for (src, _), (target, _) in schema.relations.items()
                if src in schema.facts()
            )
            if not referenced and name != schema.calendar:
                out["notes"] = (
                    "No fact joins to this table. Read it through the ad hoc SQL fallback, "
                    "for example to explain a change in a metric."
                )
        return out

    def joins(self) -> list[dict[str, str]]:
        schema = self.schema
        return [
            {"from": f"{table}.{column}", "to": f"{target}.{field}"}
            for (table, column), (target, field) in sorted(schema.relations.items())
            if schema.is_mart(table) and schema.is_mart(target)
        ]

    # dimensions

    def _dimension(self, dim_id: str, kind: str, description: str) -> dict[str, Any]:
        if dim_id not in self.dimensions:
            self.dimensions[dim_id] = {
                "id": dim_id,
                "name": name_of(dim_id),
                "description": description,
                "kind": kind,
                "via": {},
                "_values": {},
                "_descriptions": [],
            }
        return self.dimensions[dim_id]

    def _role(self, column: str) -> str:
        stem = re.sub(r"_id$", "", column)
        person = re.sub(r"_id$", "", self.schema.person)
        if stem.endswith("_" + person):
            stem = stem[: -len(person) - 1]
        return stem

    def _add_values(self, dimension: dict[str, Any], values: list[dict[str, Any]] | None) -> None:
        if values is None:
            dimension["_values"] = None
        elif dimension["_values"] is not None:
            for item in values:
                dimension["_values"].setdefault(item["value"], item["label"])

    def draft_dimensions(self) -> None:
        schema = self.schema
        facts = schema.facts()
        for fact in facts:
            keys = schema.foreign_keys(fact)
            for column in schema.columns(fact):
                name = column["name"]
                if name == schema.person or self.privacy_of(fact, column) != "none":
                    continue
                comment = column.get("comment") or ""
                if name in keys:
                    target, key = keys[name]
                    if type_kind(column["type"]) == "date":
                        continue  # time, reached through the time grains
                    dimension = self._dimension(self._role(name), "category", comment)
                    dimension["via"][fact] = {"column": name}
                    dimension["_descriptions"].append(comment)
                    self._add_values(dimension, schema.labelled_values(target, key))
                elif type_kind(column["type"]) == "text" and column.get("values"):
                    dimension = self._dimension(self._role(name), "category", comment)
                    dimension["via"][fact] = {"column": name}
                    dimension["_descriptions"].append(comment)
                    self._add_values(
                        dimension, [{"value": v, "label": v} for v in column["values"]]
                    )
                elif schema.is_integer(fact, name) and set(tokens(name)) & NUMBER_DIMENSION_WORDS:
                    dimension = self._dimension(name, "number", comment)
                    dimension["via"][fact] = {"column": name}
                    dimension["_descriptions"].append(comment)
                    dimension["_values"] = None
        for table in schema.dimension_tables():
            key = schema.primary_key(table)
            if len(key) != 1 or key[0] == schema.person or table == schema.calendar:
                continue
            if type_kind(schema.column(table, key[0])["type"]) == "date":
                continue
            label = schema.label_column(table, key[0])
            own_keys = schema.foreign_keys(table)
            for column in schema.columns(table):
                name = column["name"]
                if name in (key[0], label) or name in own_keys:
                    continue
                if self.privacy_of(table, column) != "none":
                    continue
                if type_kind(column["type"]) == "text" and column.get("values"):
                    kind = "category"
                    values = [{"value": v, "label": v} for v in column["values"]]
                elif schema.is_integer(table, name) and set(tokens(name)) & NUMBER_DIMENSION_WORDS:
                    kind, values = "number", None
                else:
                    continue
                self._attribute(table, key[0], name, kind, values, column.get("comment") or "")

    def _attribute(
        self, table: str, key: str, name: str, kind: str, values: Any, comment: str
    ) -> None:
        schema = self.schema
        paths: dict[str, dict[str, str]] = {}
        for fact in schema.facts():
            keys = [c for c, (target, _) in schema.foreign_keys(fact).items() if target == table]
            if not keys:
                continue
            if schema.column(fact, name) is not None:
                continue  # the fact has the column itself; a direct dimension covers it
            if key in keys:
                paths[fact] = {"column": key, "attribute": f"{table}.{name}"}
                continue
            preferred = sorted(keys, key=lambda c: (not c.startswith(("to_", "new_")), c))
            chosen = preferred[0]
            paths[fact] = {"column": chosen, "attribute": f"{table}.{name}"}
            others = [c for c in keys if c != chosen]
            said = (schema.column(fact, chosen) or {}).get("comment") or ""
            note = (
                f"On {fact} it goes through {chosen}"
                + (f", chosen over {', '.join(others)}" if others else "")
                + f": {fact} has no {key}."
                + (f" {chosen}: {said}" if said else "")
                + f" Rows with no {chosen} fall into the empty group. Check the path."
            )
            self.dimension_notes.setdefault(name, []).append(note)
            self.path_choices.setdefault((fact, chosen, tuple(others)), []).append(name)
        if not paths:
            return
        dimension = self._dimension(name, kind, comment)
        if dimension["kind"] != kind:
            self.dimension_notes.setdefault(name, []).append(
                f"The column {table}.{name} is a {kind}, but the fact columns are "
                f"{dimension['kind']}s."
            )
        for fact, via in paths.items():
            dimension["via"].setdefault(fact, via)
        dimension["_descriptions"].append(comment)
        if kind == "category":
            self._add_values(dimension, values)

    def finish_dimensions(self) -> list[dict[str, Any]]:
        out = []
        for dim_id in sorted(self.dimensions):
            d = self.dimensions[dim_id]
            descriptions = [t for t in d.pop("_descriptions") if t]
            counts = {t: descriptions.count(t) for t in descriptions}
            description = (
                max(counts, key=lambda t: (counts[t], -descriptions.index(t)))
                if counts
                else d["description"]
            )
            values = d.pop("_values")
            item = {
                "id": dim_id,
                "name": d["name"],
                "description": description or d["name"],
                "synonyms": self.vocabulary.synonyms(d["name"]) or [words(dim_id)],
                "kind": d["kind"],
                "via": dict(sorted(d["via"].items())),
            }
            if d["kind"] == "category" and values and len(values) <= self.schema.max_values:
                item["values"] = [{"value": v, "label": values[v]} for v in sorted(values)]
            if item["synonyms"] == [words(item["name"])]:
                item["synonyms"] = [f"by {words(item['name'])}"]
            out.append(item)
        return out

    def dimensions_for(self, table: str) -> list[str]:
        return sorted(d for d, v in self.dimensions.items() if table in v["via"])

    def direct_dimension(self, table: str, column: str) -> str | None:
        for dim_id, dimension in sorted(self.dimensions.items()):
            if dimension["via"].get(table) == {"column": column}:
                return dim_id
        return None

    # metrics

    def time_of(self, table: str) -> dict[str, Any] | None:
        found = self.schema.time_column(table)
        if found is None:
            return None
        column, grain = found
        first, last = self.schema.time_range(table, column)
        return {"column": column, "grain": grain, "first": first, "last": last}

    def pay_filters(self, table: str, parts: list[str], filters: list[str]) -> list[str]:
        """Each pay column the computation reads gets `<column> is not null`."""
        out = list(filters)
        have = {words(f) for f in out}
        for text in parts:
            tree = sqlglot.parse_one(text, read="snowflake")
            for column in dict.fromkeys(c.name.lower() for c in tree.find_all(exp.Column)):
                found = self.schema.column(table, column)
                if found is None or self.privacy_of(table, found) != "pay":
                    continue
                predicate = f"{column} is not null"
                if words(predicate) not in have:
                    out.append(predicate)
                    have.add(words(predicate))
        return out

    def columns_read(self, metric: dict[str, Any], extra: list[str]) -> list[str]:
        names: set[str] = set(extra)
        for key in ("expression", "numerator", "denominator"):
            if metric.get(key):
                tree = sqlglot.parse_one(metric[key], read="snowflake")
                names |= {c.name.lower() for c in tree.find_all(exp.Column)}
        for text in metric.get("filters") or []:
            tree = sqlglot.parse_one(text, read="snowflake")
            names |= {c.name.lower() for c in tree.find_all(exp.Column)}
        if metric.get("time"):
            names.add(metric["time"]["column"])
        if metric.get("per"):
            names.add(metric["per"]["entity"])
        return sorted(names)

    def glossary_metrics(self) -> list[dict[str, Any]]:
        reader = GlossaryReader(self)
        return [reader.metric(item) for item in self.glossary.get("metrics") or []]

    def outside_grain(self, item: dict[str, Any], dimensions: list[str]) -> list[str] | None:
        """The dimensions the glossary's `grain` doesn't name. A grain with no "by" or "per"
        part (or none at all) names no breakdown, so every dimension is outside it.

        The grain reads like "month, by site, department, manager or pay basis (month-end
        placement)": the words after "by", without parentheses, cut at commas. A dimension is
        named when every word of its name, its id or one of its synonyms (but "or", "the", "of",
        "by" and "and") is in one of those parts: "by the department or site moved from or to"
        names site, department, from_site, to_site, from_department and to_department."""
        grain = words(re.sub(r"\(.*?\)", "", str(item.get("grain") or "")))
        found = re.search(r"(?<![a-z0-9])(by|per)(?![a-z0-9])", grain)
        if found is None:
            return list(dimensions)  # names no breakdown: every dimension is outside it
        rest = grain[found.end() :]
        parts = [set(tokens(p)) - GRAIN_STOPWORDS for p in rest.split(",") if p.strip()]
        outside = []
        for dim_id in dimensions:
            dimension = self.dimensions[dim_id]
            phrases = [dim_id, dimension["name"], *self.vocabulary.synonyms(dimension["name"])]
            wanted = [set(tokens(words(p))) - GRAIN_STOPWORDS for p in phrases]
            named = any(w and w <= part for w in wanted for part in parts)
            if not named:
                outside.append(dim_id)
        return outside

    def warehouse_metrics(self, existing: list[dict[str, Any]]) -> list[dict[str, Any]]:
        schema = self.schema
        taken = {m["id"] for m in existing}
        same = {
            (m["table"], words(m.get("expression") or ""))
            for m in existing
            if not m.get("filters") and m.get("expression")
        }
        candidates: list[tuple[str, str, str]] = []  # (table, column, unit)
        for fact in schema.facts():
            for column in schema.columns(fact):
                parts = tokens(column["name"])
                unit = ADDITIVE_UNITS.get(parts[-1])
                if unit is None or type_kind(column["type"]) != "number":
                    continue
                if set(parts) & NOT_ADDITIVE or column["name"] == schema.person:
                    continue
                if (fact, words(f"sum({column['name']})")) in same:
                    continue
                candidates.append((fact, column["name"], unit))
        counts: dict[str, int] = {}
        for _, column, _ in candidates:
            counts[column] = counts.get(column, 0) + 1
        out = []
        for fact, column, unit in candidates:
            stem = fact[len(schema.fact_prefix) :]
            metric_id = f"sum_{column}" + (f"_{stem}" if counts[column] > 1 else "")
            if metric_id in taken:
                metric_id = f"sum_{column}_{stem}"
            label = " ".join(tokens(column)[:-1] if unit == "usd" else tokens(column))
            name = f"Total {label}" + (" in US dollars" if unit == "usd" else "")
            if counts[column] > 1:
                name += f" ({words(stem)})"
            found = schema.column(fact, column)
            flag = (
                f"Not in the glossary: drafted from the warehouse as the sum of {fact}.{column}. "
                "Certify it only if HR uses this number."
            )
            twins = sorted(
                m["id"]
                for m in existing
                if m["table"] != fact
                and words(m.get("expression") or "") == words(f"sum({column})")
            )
            if twins:
                flag += (
                    f" The glossary's {', '.join(twins)} sums the same column on another table, "
                    "so this may repeat it."
                )
            metric = self.warehouse_metric(
                metric_id,
                name,
                f"Sum of {column} in {fact}: {found.get('comment') or ''}".strip(),
                fact,
                unit,
                expression=f"sum({column})",
                flag=flag,
            )
            out.append(metric)
            taken.add(metric_id)
        for fact in schema.facts():
            stem = fact[len(schema.fact_prefix) :]
            if (fact, words("count(*)")) in same:
                continue
            metric_id = f"{stem}_count"
            if metric_id in taken:
                continue
            comment = first_sentence(schema.tables[fact].get("comment") or "")
            out.append(
                self.warehouse_metric(
                    metric_id,
                    f"{name_of(stem)} count",
                    f"The number of rows of {fact}. {comment}".strip(),
                    fact,
                    "count",
                    expression="count(*)",
                    flag=(
                        "Not in the glossary: drafted from the warehouse as a row count of "
                        f"{fact}. "
                        "Certify it only if HR uses this number."
                    ),
                )
            )
            taken.add(metric_id)
        return out

    def warehouse_metric(
        self,
        metric_id: str,
        name: str,
        description: str,
        table: str,
        unit: str,
        *,
        expression: str,
        flag: str,
    ) -> dict[str, Any]:
        stem = table[len(self.schema.fact_prefix) :]
        area = self.vocabulary.area(metric_id, stem)
        flags = [flag]
        if area is None:
            area = "R1"
            flags.append("No vocabulary word places it in a data area; R1 is a guess.")
        metric: dict[str, Any] = {
            "id": metric_id,
            "name": name,
            "description": description,
            "area": area,
            "unit": unit,
            "synonyms": self.vocabulary.synonyms(name) or [words(metric_id)],
            "table": table,
            "time": self.time_of(table),
            "expression": expression,
            "filters": self.pay_filters(table, [expression], []),
            "dimensions": self.dimensions_for(table),
            "origin": "warehouse",
        }
        metric["sources"] = {
            "glossary": None,
            "dbt": table,
            "tableau": [],
            "columns": self.columns_read(metric, []),
        }
        metric["flags"] = flags + self.fact_flags(table)
        metric["certified"] = None
        return {k: v for k, v in metric.items() if v is not None or k == "certified"}

    # the whole layer

    def layer(self) -> dict[str, Any]:
        schema = self.schema
        config = self.config
        tables = [self.table(name) for name in sorted(schema.tables)]
        self.draft_dimensions()
        glossary_metrics = self.glossary_metrics()
        metrics = glossary_metrics + self.warehouse_metrics(glossary_metrics)
        dimensions = self.finish_dimensions()
        ends = []
        for fact in schema.facts():
            time = self.time_of(fact)
            if time is not None:
                ends.append(month_end(time["last"]) if time["grain"] == "month" else time["last"])
        warehouse = dict(config.warehouse)
        warehouse["data_through"] = max(ends)
        return {
            "version": 1,
            "name": config.data["name"],
            "description": " ".join(str(config.data["description"]).split()),
            "warehouse": {
                "database": warehouse["database"],
                "schema": warehouse["schema"],
                "queryable_prefix": warehouse["queryable_prefix"],
                "calendar": dict(warehouse["calendar"]),
                "data_through": warehouse["data_through"],
            },
            "privacy": {
                "person_column": schema.person,
                "min_group_size": int(config.data["privacy"]["min_group_size"]),
            },
            "tables": tables,
            "joins": self.joins(),
            "dimensions": dimensions,
            "metrics": sorted(metrics, key=lambda m: m["id"]),
        }


# --- glossary metrics ----------------------------------------------------------------------------

# A month metric counted at one point of the month ...
SNAPSHOT_POINT = ("last day of the month", "end of the month", "at month end")
# ... and words that say a longer period takes its last month. Without them: a flag.
SNAPSHOT_LAST = ("last month's number", "last month of the period")
OPS = {exp.EQ: "eq", exp.NEQ: "not_in", exp.GTE: "gte", exp.LTE: "lte"}
FLIPPED = {exp.GTE: exp.LTE, exp.LTE: exp.GTE, exp.GT: exp.LT, exp.LT: exp.GT}


class GlossaryReader:
    """One glossary metric from its worked example's SQL.

    - The projection is the expression; a division at the top is a ratio (numerator and
      denominator). A subquery in FROM grouped by a column and a week makes a two-step metric
      (`per`): the inner aggregate is the expression, averaged over entity-weeks.
    - Each WHERE condition on the time column becomes the example's time range. A condition
      `column op literal` on a column that is a dimension of the table is a request filter or a
      built-in filter, decided by the glossary's words (`classify`). Any other condition is a
      built-in filter.
    - A month metric whose definition counts "on the last day" or "at the end" of the month is a
      snapshot (`last_period`).
    """

    def __init__(self, drafter: Drafter) -> None:
        self.drafter = drafter
        self.schema = drafter.schema

    def metric(self, item: dict[str, Any]) -> dict[str, Any]:
        flags: list[str] = []
        example = item.get("worked_example") or {}
        table = item["table"]
        try:
            tree = sqlglot.parse_one(example.get("sql") or "", read="snowflake")
        except sqlglot.errors.SqlglotError as error:
            tree = None
            flags.append(f"Its worked example's SQL doesn't parse ({str(error).splitlines()[0]}).")
        computation: dict[str, Any] = {}
        conditions: list[exp.Expression] = []
        if isinstance(tree, exp.Select):
            computation, conditions, read_table = self.read_select(tree, flags)
            if read_table and read_table != table:
                flags.append(
                    f"The glossary names {table} but its example reads {read_table}; "
                    f"drafted on {table}."
                )
        elif tree is not None:
            flags.append("Its worked example is not one SELECT; no computation drafted.")
        if not computation:
            computation = {"expression": "count(*)"}
            flags.append(
                "No computation could be read from the example; count(*) is a placeholder."
            )
        if table not in self.schema.tables:
            flags.append(f"The glossary's table {table} is not in the warehouse.")
        time = self.drafter.time_of(table) if table in self.schema.tables else None
        request: dict[str, Any] = {"metric": item["id"]}
        filters: list[str] = []
        request_filters: list[dict[str, Any]] = []
        example_columns: list[str] = []
        for condition in conditions:
            placed = self.place(item, table, time, condition, request, flags)
            if placed is _TIME:
                continue
            if placed is None:
                filters.append(
                    sql_text(unparen(condition) if self._plain(condition) else condition)
                )
            else:
                request_filters.append(placed[0])
                example_columns.append(placed[1])
        if request_filters:
            request["filters"] = sorted(request_filters, key=lambda f: f["dimension"])
        if "time_to" in request and time is not None and time["grain"] == "month":
            request["time_to"] = month_end(request["time_to"])
        snapshot = self.snapshot(item, time, flags)
        parts = [
            computation[k] for k in ("expression", "numerator", "denominator") if k in computation
        ]
        filters = (
            self.drafter.pay_filters(table, parts, filters)
            if table in self.schema.tables
            else filters
        )
        if "denominator" in computation and time is not None:
            denominator = sqlglot.parse_one(computation["denominator"], read="snowflake")
            for node in denominator.find_all(exp.Count):
                inner = node.this
                if isinstance(inner, exp.Distinct) and any(
                    c.name.lower() == time["column"] for c in inner.find_all(exp.Column)
                ):
                    flags.append(
                        f"Its denominator counts distinct {time['column']} among the rows "
                        "selected, so a group with no rows in some period divides by fewer "
                        "periods than the request covers."
                    )
        metric: dict[str, Any] = {
            "id": item["id"],
            "name": item.get("name") or name_of(item["id"]),
            "description": " ".join(str(item.get("definition") or "").split()),
            "area": item.get("area"),
            "unit": item.get("unit"),
            "synonyms": self.drafter.vocabulary.synonyms(item.get("name") or item["id"])
            or [words(item["id"])],
            "table": table,
            "time": time,
            **computation,
        }
        if snapshot:
            metric["snapshot"] = "last_period"
        metric["filters"] = filters
        metric["dimensions"] = self.drafter.dimensions_for(table)
        outside = self.drafter.outside_grain(item, metric["dimensions"])
        if outside:
            self.drafter.outside[item["id"]] = outside
            flags.append(
                f"Dimensions outside the glossary's grain ({item.get('grain') or 'none given'}): "
                f"{', '.join(outside)}; keep or drop at certification."
            )
        metric["example"] = {"request": request, "expected": example.get("expected")}
        metric["origin"] = "glossary"
        metric["sources"] = {
            "glossary": item["id"],
            "dbt": table if table in self.schema.models else None,
            "tableau": [],
            "columns": self.drafter.columns_read(metric, example_columns)
            if table in self.schema.tables
            else [],
        }
        metric["flags"] = flags + self.drafter.fact_flags(table)
        metric["certified"] = None
        return {k: v for k, v in metric.items() if v is not None or k == "certified"}

    @staticmethod
    def _plain(condition: exp.Expression) -> bool:
        """Whether the condition's outer parentheses can go (they only wrap one comparison)."""
        return not isinstance(unparen(condition), exp.Connector)

    def read_select(self, tree: exp.Select, flags: list[str]):
        source = tree.args.get("from") or tree.args.get("from_")
        source = source.this if source is not None else None
        if len(tree.expressions) != 1:
            flags.append("Its example selects more than one value; only the first is drafted.")
        projection = unparen(tree.expressions[0].unalias()) if tree.expressions else None
        if isinstance(source, exp.Subquery) and isinstance(source.this, exp.Select):
            return self.read_two_step(tree, source.this, projection, flags)
        table = source.name.lower() if isinstance(source, exp.Table) else None
        if tree.args.get("joins"):
            flags.append("Its example joins tables; only the first table is drafted.")
        if tree.args.get("group"):
            flags.append("Its example groups rows; the grouping is left out of the draft.")
        computation: dict[str, Any] = {}
        if isinstance(projection, exp.Div):
            computation["numerator"] = sql_text(unparen(projection.this))
            computation["denominator"] = sql_text(unparen(projection.expression))
        elif projection is not None:
            computation["expression"] = sql_text(projection)
        return computation, conjuncts(tree.args.get("where")), table

    def read_two_step(self, outer: exp.Select, inner: exp.Select, projection, flags: list[str]):
        source = inner.args.get("from") or inner.args.get("from_")
        table = source.this.name.lower() if source is not None else None
        if not isinstance(projection, exp.Avg):
            flags.append(
                "Its example aggregates a subquery with something other than avg(); drafted as "
                "the average over entity-weeks."
            )
        reference = None
        if projection is not None:
            column = projection.find(exp.Column)
            reference = column.name.lower() if column is not None else None
        aggregate = next(
            (
                e.unalias()
                for e in inner.expressions
                if e.alias_or_name.lower() == reference and e.unalias().find(exp.AggFunc)
            ),
            None,
        )
        if aggregate is None:
            aggregate = next((e.unalias() for e in inner.expressions if e.find(exp.AggFunc)), None)
        group = (inner.args.get("group") or exp.Group()).expressions
        entity = next((g.name.lower() for g in group if isinstance(g, exp.Column)), None)
        week = any(
            isinstance(g, (exp.DateTrunc, exp.TimestampTrunc, exp.Anonymous))
            and "week" in g.sql().lower()
            for g in group
        )
        computation: dict[str, Any] = {}
        if aggregate is not None:
            computation["expression"] = sql_text(aggregate)
        if entity and week:
            computation["per"] = {"entity": entity, "period": "week"}
        else:
            flags.append(
                "Its example's subquery is not grouped by one column and a week; drafted as a "
                "plain expression."
            )
        if outer.args.get("where") is not None:
            flags.append("Its example filters outside the subquery; those conditions are left out.")
        return computation, conjuncts(inner.args.get("where")), table

    # conditions

    def place(self, item, table, time, condition, request, flags):
        """Where a WHERE condition goes: the time range (recorded in `request`; returns `_TIME`),
        a request filter (returns `(filter, column)`), or a built-in filter (returns None)."""
        node = unparen(condition)
        if time is not None:
            span = self.time_span(node, time["column"])
            if span is not None:
                lo, hi = span
                if lo is not None:
                    request["time_from"] = max(lo, request.get("time_from", lo))
                if hi is not None:
                    request["time_to"] = min(hi, request.get("time_to", hi))
                return _TIME
        found = self.dimension_condition(table, node)
        if found is None:
            return None
        column, op, values = found
        dim_id = self.drafter.direct_dimension(table, column)
        if dim_id is None:
            return None
        verdict, reason = self.classify(item, dim_id, column, values)
        dimension = self.drafter.dimensions[dim_id]
        known = dimension["_values"]
        if verdict == "request" and known is not None and any(v not in known for v in values):
            flags.append(
                f"The condition {sql_text(node)} uses a value the warehouse doesn't have; "
                "kept as a built-in filter."
            )
            return None
        if reason:
            flags.append(reason)
        if verdict == "built_in":
            return None
        return {"dimension": dim_id, "op": op, "values": list(values)}, column

    def time_span(self, node: exp.Expression, column: str):
        def is_time(side):
            return isinstance(side, exp.Column) and side.name.lower() == column

        try:
            if isinstance(node, exp.Between) and is_time(node.this):
                return literal_value(node.args["low"]), literal_value(node.args["high"])
            if isinstance(node, (exp.EQ, exp.GTE, exp.LTE)):
                left, right = node.this, node.expression
                kind = type(node)
                if is_time(right):
                    left, right = right, left
                    kind = FLIPPED.get(kind, kind)
                if not is_time(left):
                    return None
                value = literal_value(right)
                if not isinstance(value, dt.date):
                    return None
                if kind is exp.EQ:
                    return value, value
                return (value, None) if kind is exp.GTE else (None, value)
        except (ValueError, KeyError):
            return None
        return None

    def dimension_condition(self, table: str, node: exp.Expression):
        """`(column, op, values)` for `column op literal(s)`, or None."""
        try:
            if isinstance(node, exp.Not) and isinstance(unparen(node.this), exp.In):
                inner = unparen(node.this)
                if isinstance(inner.this, exp.Column) and not inner.args.get("query"):
                    values = [literal_value(v) for v in inner.expressions]
                    return inner.this.name.lower(), "not_in", values
                return None
            if isinstance(node, exp.In) and isinstance(node.this, exp.Column):
                if node.args.get("query"):
                    return None
                return node.this.name.lower(), "in", [literal_value(v) for v in node.expressions]
            if isinstance(node, exp.Between) and isinstance(node.this, exp.Column):
                low, high = literal_value(node.args["low"]), literal_value(node.args["high"])
                return node.this.name.lower(), "between", [low, high]
            kind = type(node)
            if kind in OPS or kind in (exp.GT, exp.LT):
                left, right = node.this, node.expression
                if isinstance(right, exp.Column) and not isinstance(left, exp.Column):
                    left, right = right, left
                    kind = FLIPPED.get(kind, kind)
                if not isinstance(left, exp.Column) or kind not in OPS:
                    return None
                return left.name.lower(), OPS[kind], [literal_value(right)]
        except (ValueError, KeyError):
            return None
        return None

    def mentions(self, text: str, dim_id: str, column: str, values: list[Any]) -> bool:
        dimension = self.drafter.dimensions[dim_id]
        labels = dimension["_values"] or {}
        phrases = [column, re.sub(r"_id$", "", column)]
        for value in values:
            phrases.append(str(value))
            if value in labels:
                phrases.append(str(labels[value]))
        return any(contains(text, p) for p in phrases if len(words(p)) >= 2)

    def classify(self, item, dim_id, column, values) -> tuple[str, str | None]:
        """`request` or `built_in`, with a flag when no rule settles it.

        The glossary's own words decide: a clause that mentions the condition (its column, value
        or label) and says it is a choice ("filter on", "usually filtered") makes a request
        filter; a filters or definition clause that mentions it otherwise makes it built in; the
        worked example's question mentioning it makes a request filter. Nothing mentioning it:
        built in, flagged."""
        own = [c for f in item.get("filters") or [] for c in clauses(str(f))]
        own += clauses(str(item.get("definition") or ""))
        question = str((item.get("worked_example") or {}).get("question") or "")
        choice = builtin = False
        for clause in own:
            if not self.mentions(clause, dim_id, column, values):
                continue
            text = words(clause).replace("no filter", "")
            if CHOICE.search(text):
                choice = True
            else:
                builtin = True
        shown = f"{column} {'/'.join(str(v) for v in values)}"
        if choice:
            reason = (
                f"The glossary says both that {shown} is a choice and that it is part of the "
                "metric; drafted as a request filter."
                if builtin
                else None
            )
            return "request", reason
        if builtin:
            return "built_in", None
        if self.mentions(question, dim_id, column, values):
            return "request", None
        return "built_in", (
            f"Nothing in the glossary's words says whether {shown} is part of the metric or the "
            "example's choice; drafted as a built-in filter."
        )

    def snapshot(self, item, time, flags) -> bool:
        if time is None or time["grain"] != "month":
            return False
        # Column names are left out: `is_active_at_month_end` is not a definition's words.
        raw = " ".join(str(item.get(k) or "") for k in ("definition", "formula"))
        text = words(" ".join(w for w in raw.split() if "_" not in w))
        point = any(contains(text, p) for p in SNAPSHOT_POINT)
        last = any(contains(text, p) for p in SNAPSHOT_LAST)
        if not point and not last:
            return False
        if not point:
            flags.append(
                "Its definition takes the last month of a period but doesn't say it counts at "
                "one point of the month; drafted as a snapshot (the last month's number)."
            )
        elif not last:
            flags.append(
                "Its definition counts at the end of the month but doesn't say what a period of "
                "several months gives; drafted as a snapshot (the last month's number)."
            )
        return True


class _Time:
    """Marks a condition read as the time range."""


_TIME = _Time()


# --- Tableau fields ------------------------------------------------------------------------------


def _read_columns(metric: dict[str, Any]) -> set[str]:
    """The columns of its table a metric's computation reads (`table.column`), its time column
    left out: the expression or the ratio, the built-in filters and the `per` entity."""
    names: set[str] = set()
    for key in ("expression", "numerator", "denominator"):
        if metric.get(key):
            tree = sqlglot.parse_one(metric[key], read="snowflake")
            names |= {c.name.lower() for c in tree.find_all(exp.Column)}
    for text in metric.get("filters") or []:
        tree = sqlglot.parse_one(text, read="snowflake")
        names |= {c.name.lower() for c in tree.find_all(exp.Column)}
    if metric.get("per"):
        names.add(metric["per"]["entity"])
    names.discard((metric.get("time") or {}).get("column"))
    return {f"{metric['table']}.{name}" for name in names}


def _shown(columns: set[str]) -> str:
    return ", ".join(sorted(columns)) or "none"


def map_tableau(
    data: dict[str, Any], tableau: dict[str, Any], calendar_table: str
) -> dict[str, list[str]]:
    """Maps the workbook's calculated fields onto the drafted layer, in place, and returns the
    notes for the review page by table: the helper fields, the band mappings, and any field that
    has no metric or dimension to carry its flag.

    - `glossary`: the metric drafted from that glossary id takes the field's caption in its
      `sources.tableau`. The formula must read the same columns as the metric's computation, its
      time column and the calendar's columns left out; otherwise the metric is flagged.
    - `band`: the dimension whose path on the field's table is the band's column takes the
      caption in its `sources.tableau`.
    - `helper`: listed, never mapped.
    Every flag and note names Tableau, so that an open one is easy to find."""
    notes: dict[str, list[str]] = {}
    metrics = {
        m["sources"].get("glossary"): m for m in data["metrics"] if m.get("origin") == "glossary"
    }

    def note(item: dict[str, Any], text: str) -> None:
        tables = [r.split(".")[0] for r in item.get("reads") or []]
        table = next((t for t in tables if t != calendar_table), tables[0] if tables else None)
        notes.setdefault(table or "(no table)", []).append(text)

    for item in sorted(tableau.get("calculated_fields") or [], key=lambda f: f["caption"]):
        caption, kind = item["caption"], item.get("kind")
        reads = set(item.get("reads") or [])
        if kind == "glossary":
            glossary_id = item.get("glossary_id")
            metric = metrics.get(glossary_id)
            if metric is None:
                said = f"names the glossary metric {glossary_id!r}" if glossary_id else "names no"
                note(
                    item,
                    f"Tableau flag: the calculated field `{caption}` {said} glossary metric "
                    "the layer has; it is not mapped.",
                )
                continue
            sources = metric["sources"]
            sources["tableau"] = sorted(set(sources.get("tableau") or []) | {caption})
            time_column = (metric.get("time") or {}).get("column")
            formula = {
                r
                for r in reads
                if r.split(".")[0] != calendar_table and r != f"{metric['table']}.{time_column}"
            }
            computation = _read_columns(metric)
            if formula != computation:
                metric["flags"].append(
                    f"The Tableau field `{caption}` reads {_shown(formula)}; the metric reads "
                    f"{_shown(computation)}. Check that they compute the same number."
                )
        elif kind == "band":
            column = item.get("band_column")
            tables = sorted({r.split(".")[0] for r in reads if r.split(".")[1] == column})
            found = [
                d
                for d in data["dimensions"]
                if any(d["via"].get(t) == {"column": column} for t in tables)
            ]
            if len(found) != 1:
                note(
                    item,
                    f"Tableau flag: the band field `{caption}` groups {column!r}, and "
                    f"{len(found)} dimensions have that column as their path; it is not mapped.",
                )
                continue
            dimension = found[0]
            sources = dimension.setdefault("sources", {})
            sources["tableau"] = sorted(set(sources.get("tableau") or []) | {caption})
            note(
                item,
                f"Tableau band `{caption}` groups {column}; mapped to the dimension "
                f"`{dimension['id']}`.",
            )
        elif kind == "helper":
            purpose = item.get("purpose") or "no purpose given"
            note(item, f"Tableau helper `{caption}` ({purpose}): listed, not mapped.")
        else:
            note(
                item,
                f"Tableau flag: the calculated field `{caption}` has no `// glossary:`, "
                "`// band:` or `// helper:` first line; it is not mapped.",
            )
    return notes


def _tableau_input(config: Any) -> dict[str, Any] | None:
    import json

    name = (config.data.get("inputs") or {}).get("tableau")
    if not name:
        return None
    path = config.folder / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def draft(config: Any, warehouse: dict, dbt: dict, glossary: dict, vocabulary: Vocabulary) -> Draft:
    """The draft layer from the inputs, by the rules in this module."""
    schema = Schema(config, warehouse, dbt)
    drafter = Drafter(config, schema, glossary, vocabulary)
    data = drafter.layer()
    tableau = _tableau_input(config)
    if tableau is not None:
        calendar = config.warehouse["calendar"]["table"]
        for table, items in map_tableau(data, tableau, calendar).items():
            drafter.table_notes.setdefault(table, []).extend(items)
    for fact in schema.facts():
        start = drafter.history_start(fact)
        if start is not None:
            drafter.table_notes.setdefault(fact, []).append(
                f"Its data starts on {start[0].isoformat()}, before the other facts' "
                f"{start[1].isoformat()}; every metric on it carries a flag."
            )
    return Draft(
        data=data,
        glossary={m["id"]: m for m in glossary.get("metrics") or []},
        outside_grain=dict(sorted(drafter.outside.items())),
        table_notes={k: v for k, v in sorted(drafter.table_notes.items())},
        dimension_notes={
            k: list(dict.fromkeys(v)) for k, v in sorted(drafter.dimension_notes.items())
        },
    )
