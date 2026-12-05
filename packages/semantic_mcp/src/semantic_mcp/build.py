"""`semantic-mcp build`: the draft, plus corrections, plus certifications (semantic/README.md).

`main(argv)` takes `--config PATH` (default `semantic/build.yml`), `--check`, `--no-corrections`,
`--corrections PATH` and `--out DIR`. It drafts the layer from the inputs, the glossary and the
vocabulary packs (`semantic_mcp.draft`), applies the corrections in order (refusing a stale one),
copies in the certifications, checks the result against format v1, and writes `hr.semantic.yml`
and `review.md`, the page Itay certifies from. It returns 0 on success; 1 on a stale or broken
correction, a layer that doesn't validate, or, with `--check`, when either file would change.

Nothing here reaches the warehouse: the build reads only the committed inputs, so CI can run it.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG = Path("semantic/build.yml")


class ConfigError(ValueError):
    """build.yml, an input or a corrections file is missing or malformed."""


class CorrectionError(ValueError):
    """A correction is stale or can't be applied."""


# --- settings ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Config:
    """The builder's settings, from build.yml. Paths in it are relative to its folder."""

    file: Path
    data: dict[str, Any]

    @property
    def folder(self) -> Path:
        return self.file.parent

    @property
    def warehouse(self) -> dict[str, Any]:
        return self.data["warehouse"]

    @property
    def max_category_values(self) -> int:
        return int(self.data.get("max_category_values", 50))

    def path(self, *keys: str) -> Path:
        """The path a setting names, resolved from build.yml's folder."""
        value: Any = self.data
        for key in keys:
            value = value[key]
        return (self.folder / value).resolve()

    def optional_path(self, key: str) -> Path | None:
        return self.path(key) if self.data.get(key) else None

    def paths(self, key: str) -> list[Path]:
        value = self.data.get(key) or []
        return [(self.folder / v).resolve() for v in ([value] if isinstance(value, str) else value)]

    def shown(self, path: Path) -> str:
        """A path for messages: relative to the working folder when inside it, else its name."""
        try:
            return str(Path(path).resolve().relative_to(Path.cwd().resolve()))
        except ValueError:
            return Path(path).name


REQUIRED = ("name", "description", "warehouse", "layers", "fact_prefix", "privacy", "inputs")


def load_config(path: str | Path) -> Config:
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError:
        raise ConfigError(f"can't read the build settings {path}") from None
    except yaml.YAMLError as error:
        raise ConfigError(f"{path} is not valid YAML: {error}") from None
    if not isinstance(data, dict):
        raise ConfigError(f"{path} must be a mapping")
    missing = [key for key in REQUIRED if key not in data]
    if missing:
        raise ConfigError(f"{path} has no {', '.join(missing)}")
    for key in ("database", "schema", "queryable_prefix", "calendar"):
        if key not in data["warehouse"]:
            raise ConfigError(f"{path}: warehouse has no {key}")
    return Config(file=path.resolve(), data=data)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        raise ConfigError(f"can't read {path.name}; run `make semantic-inputs` first") from None
    except ValueError as error:
        raise ConfigError(f"{path.name} is not valid JSON: {error}") from None


def _read_yaml(path: Path, what: str) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError:
        raise ConfigError(f"can't read the {what} {path.name}") from None
    except yaml.YAMLError as error:
        raise ConfigError(f"the {what} {path.name} is not valid YAML: {error}") from None


# --- corrections ---------------------------------------------------------------------------------

KEYED = ("id", "name")


def _find(items: list[Any], key: str) -> int | None:
    for index, item in enumerate(items):
        if isinstance(item, dict) and any(item.get(k) == key for k in KEYED):
            return index
    return None


def _resolve(data: dict[str, Any], target: str) -> tuple[Any, Any]:
    """The container and the key (dict key or list index) a dotted target names. The last part
    may be a field the draft leaves empty; every part before it must exist."""
    parts = target.split(".")
    if not all(parts):
        raise CorrectionError(f"bad target {target!r}")
    node: Any = data
    for depth, part in enumerate(parts):
        last = depth == len(parts) - 1
        if isinstance(node, list):
            index = _find(node, part)
            if index is None:
                raise CorrectionError(f"stale: {target}: there is no {part!r} in the draft")
            if last:
                return node, index
            node = node[index]
        elif isinstance(node, dict):
            if last:
                if depth == 0 and part not in node:
                    raise CorrectionError(f"stale: {target}: there is no {part!r} in the draft")
                return node, part
            if node.get(part) is None:
                raise CorrectionError(f"stale: {target}: there is no {part!r} in the draft")
            node = node[part]
        else:
            raise CorrectionError(f"stale: {target}: {parts[depth - 1]!r} has no parts")
    raise CorrectionError(f"bad target {target!r}")  # pragma: no cover


def _drop_dimension_uses(data: dict[str, Any], dimension_id: Any) -> None:
    for metric in data.get("metrics") or []:
        if dimension_id in (metric.get("dimensions") or []):
            metric["dimensions"] = [d for d in metric["dimensions"] if d != dimension_id]


def apply_correction(data: dict[str, Any], correction: Any) -> None:
    """Applies one correction in place, or raises CorrectionError (stale or malformed)."""
    if not isinstance(correction, dict):
        raise CorrectionError("each correction must be a mapping")
    target = correction.get("target")
    actions = [k for k in ("set", "drop", "add") if k in correction]
    if not isinstance(target, str) or len(actions) != 1:
        raise CorrectionError(f"{target!r}: give a target and exactly one of set, drop or add")
    if not str(correction.get("reason") or "").strip():
        raise CorrectionError(f"{target}: every correction needs a reason")
    action = actions[0]
    container, key = _resolve(data, target)
    if action == "set":
        current = container[key] if isinstance(container, list) else container.get(key)
        if current == correction["set"]:
            raise CorrectionError(f"stale: {target} already is {correction['set']!r} in the draft")
        container[key] = copy.deepcopy(correction["set"])
    elif action == "drop":
        if correction["drop"] is not True:
            raise CorrectionError(f"{target}: drop must be true")
        if isinstance(container, list):
            removed = container.pop(key)
            if target.count(".") == 1 and target.startswith("dimensions."):
                _drop_dimension_uses(data, removed.get("id"))
        elif container.get(key) is not None:
            del container[key]
        else:
            raise CorrectionError(f"stale: {target}: there is nothing to drop in the draft")
    else:
        if isinstance(container, list):
            raise CorrectionError(f"{target}: add to a list, not to one item")
        items = container.get(key)
        if items is None:
            items = container[key] = []
        if not isinstance(items, list):
            raise CorrectionError(f"{target}: add works on lists only")
        value = correction["add"]
        if isinstance(value, dict) and any(k in value for k in KEYED):
            name = next(value[k] for k in KEYED if k in value)
            if _find(items, name) is not None:
                raise CorrectionError(f"stale: {target} already has {name!r} in the draft")
        elif value in items:
            raise CorrectionError(f"stale: {target} already has {value!r} in the draft")
        items.append(copy.deepcopy(value))


def load_corrections(path: Path | None) -> list[dict[str, Any]]:
    if path is None or not path.exists():
        return []
    data = _read_yaml(path, "corrections")
    if data is None:
        return []
    if not isinstance(data, dict) or not isinstance(data.get("corrections") or [], list):
        raise ConfigError(f"{path.name} must hold `corrections: [...]`")
    return list(data.get("corrections") or [])


# --- certifications ------------------------------------------------------------------------------


def load_certifications(path: Path | None) -> dict[str, dict[str, Any]]:
    if path is None or not path.exists():
        return {}
    data = _read_yaml(path, "certifications") or {}
    entries = data.get("certifications") or {} if isinstance(data, dict) else None
    if not isinstance(entries, dict) or not all(isinstance(e, dict) for e in entries.values()):
        raise ConfigError(f"{path.name} must hold `certifications: {{metric: {{by, on, hash}}}}`")
    return entries


def apply_certifications(data: dict[str, Any], entries: dict[str, dict[str, Any]]) -> list[str]:
    """Copies each certification into its metric; returns the ids that name no metric."""
    unknown = []
    metrics = {m["id"]: m for m in data.get("metrics") or []}
    for metric_id, entry in sorted(entries.items()):
        metric = metrics.get(metric_id)
        if metric is None:
            unknown.append(metric_id)
            continue
        metric["certified"] = {k: entry.get(k) for k in ("by", "on", "hash")}
    return unknown


# --- the review page -----------------------------------------------------------------------------


def _pretty(sql: str) -> str:
    import sqlglot

    return sqlglot.transpile(sql, read="snowflake", write="snowflake", pretty=True)[0]


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _request_text(request: dict[str, Any]) -> str:
    return json.dumps(request, default=str, ensure_ascii=False)


def review_page(
    layer: Any,
    drafted: Any,
    applied: list[dict[str, Any]],
    unknown_certifications: list[str],
    fixture_dirs: list[Path],
) -> str:
    """The page Itay certifies from (semantic/README.md, "The review page")."""
    from semantic_mcp import compiler, validate
    from semantic_mcp import layer as layer_module

    certified = set(layer_module.certified_metrics(layer))
    corrected: dict[str, list[dict[str, Any]]] = {}
    for correction in applied:
        parts = str(correction["target"]).split(".")
        if parts[0] in ("metrics", "dimensions") and len(parts) > 1:
            corrected.setdefault(f"{parts[0]}.{parts[1]}", []).append(correction)
    backend = None
    if fixture_dirs and all(Path(d).is_dir() for d in fixture_dirs):
        backend = validate.fixture_backend(layer, fixture_dirs)
    metrics = sorted(layer.metrics, key=lambda m: (m.origin != "glossary", m.area, m.id))
    flagged = sum(bool(m.flags) for m in layer.metrics)
    glossary_count = sum(m.origin == "glossary" for m in layer.metrics)
    lines = [
        f"# Review: the semantic layer `{layer.name}`",
        "",
        "Written by `make semantic-build` from `semantic/inputs/`, the glossary and the "
        "vocabulary packs; never edited by hand. Correct the draft in `semantic/corrections.yml` "
        "(each correction with its reason) and certify with `make certify` "
        "(semantic/README.md).",
        "",
        f"- Metrics: {len(layer.metrics)} ({glossary_count} from the glossary, "
        f"{len(layer.metrics) - glossary_count} suggested by the warehouse)",
        f"- Metrics with open flags: {flagged}",
        f"- Corrections applied: {len(applied)}",
        f"- Certified: {len(certified)} of {len(layer.metrics)}",
        f"- Dimensions: {len(layer.dimensions)}; tables: {len(layer.tables)}; "
        f"joins: {len(layer.joins)}",
        f"- Data through: {layer.warehouse.data_through.isoformat()}",
        "",
        "Fixture results compile each worked example with privacy off, on the glossary's "
        "hand-made data, as the glossary checks the computation. The server always compiles with "
        "privacy on.",
        "",
        "## Metrics",
    ]
    try:
        for metric in metrics:
            lines += _metric_section(
                layer,
                metric,
                metric.id in certified,
                corrected.get(f"metrics.{metric.id}", []),
                backend,
                compiler,
                validate,
                drafted,
            )
    finally:
        if backend is not None:
            backend.close()

    lines += [
        "",
        "## Privacy",
        "",
        "Every column whose privacy isn't `none`. Personal and contact columns are never read; "
        "pay columns only through a certified metric, with groups of fewer than "
        f"{layer.privacy.min_group_size} people hidden.",
        "",
        "| Table | Column | Privacy | Description |",
        "| --- | --- | --- | --- |",
    ]
    for table in sorted(layer.tables, key=lambda t: t.name):
        for column in table.columns:
            if column.privacy != "none":
                lines.append(
                    f"| {table.name} | {column.name} | {column.privacy} | "
                    f"{_cell(column.description)} |"
                )
    lines += [
        "",
        "## Dimensions",
        "",
        "| Dimension | Kind | Synonyms | Paths | Values |",
        "| --- | --- | --- | --- | --- |",
    ]
    for dimension in sorted(layer.dimensions, key=lambda d: d.id):
        paths = "; ".join(
            f"{table}: {via.column}" + (f" → {via.attribute}" if via.attribute else "")
            for table, via in sorted(dimension.via.items())
        )
        values = len(dimension.values) if dimension.values else "none listed"
        lines.append(
            f"| {dimension.id} | {dimension.kind} | {_cell(', '.join(dimension.synonyms))} | "
            f"{_cell(paths)} | {values} |"
        )
    notes = {k: v for k, v in drafted.dimension_notes.items() if layer.dimension(k)}
    if notes:
        lines += ["", "Paths a rule had to pick:", ""]
        for dimension_id, items in notes.items():
            for item in items:
                lines.append(f"- `{dimension_id}`: {item}")
    table_notes = [
        (t.name, t.notes) for t in sorted(layer.tables, key=lambda t: t.name) if t.notes
    ] + [(name, " ".join(items)) for name, items in drafted.table_notes.items()]
    if table_notes:
        lines += ["", "## Table notes", ""]
        lines += [f"- `{name}`: {text}" for name, text in table_notes]
    lines += ["", "## Corrections", "", f"{len(applied)} corrections applied to the draft."]
    if applied:
        lines.append("")
        for correction in applied:
            action = next(k for k in ("set", "drop", "add") if k in correction)
            lines.append(f"- `{correction['target']}` ({action}): {correction['reason']}")
    if unknown_certifications:
        lines += [
            "",
            "Certifications that name no metric in the layer: "
            + ", ".join(f"`{m}`" for m in unknown_certifications),
        ]
    return "\n".join(lines) + "\n"


def _metric_section(layer, metric, is_certified, corrections, backend, compiler, validate, drafted):
    lines = ["", f"### `{metric.id}`: {metric.name}", ""]
    status = "not certified"
    if metric.certified is not None:
        status = (
            f"certified by {metric.certified.by} on {metric.certified.on.isoformat()}"
            if is_certified
            else "certification out of date (the hash no longer matches)"
        )
    lines.append(
        f"- **Area** {metric.area} · **unit** {metric.unit} · **origin** {metric.origin} · "
        f"**table** `{metric.table}` · **{status}**"
    )
    lines.append(f"- **Definition:** {metric.description}")
    entry = (
        drafted.glossary.get(metric.sources.glossary or "") if metric.origin == "glossary" else None
    )
    if entry:
        lines.append(f"- **Glossary formula:** {entry.get('formula') or 'none'}")
        said = [" ".join(str(f).split()) for f in entry.get("filters") or []]
        lines.append(f"- **Glossary filters:** {' '.join(said) or 'none'}")
        lines.append(f"- **Glossary grain:** {entry.get('grain') or 'none'}")
    if metric.expression is not None:
        lines.append(f"- **Computation:** `{metric.expression}`")
    else:
        lines.append(f"- **Computation:** `{metric.numerator}` ÷ `{metric.denominator}`")
    if metric.snapshot:
        lines.append("- **Snapshot:** the last period of each time bucket")
    if metric.per is not None:
        lines.append(f"- **Two-step:** averaged over {metric.per.entity} by {metric.per.period}")
    filters = ", ".join(f"`{f}`" for f in metric.filters) or "none"
    lines.append(f"- **Always-on filters:** {filters}")
    if metric.time is not None:
        lines.append(
            f"- **Time:** `{metric.time.column}` by {metric.time.grain}, "
            f"{metric.time.first.isoformat()} to {metric.time.last.isoformat()}"
        )
    lines.append(f"- **Dimensions:** {', '.join(metric.dimensions) or 'none'}")
    if entry:
        outside = [d for d in metric.dimensions if d in drafted.outside_grain.get(metric.id, [])]
        lines.append(
            "- **Dimensions outside the glossary's grain:** "
            + (", ".join(outside) if outside else "none")
        )
    if metric.example is not None:
        lines.append(f"- **Worked example:** `{_request_text(metric.example.request)}`")
        if backend is not None:
            value, sql, error = validate.run_example(layer, backend, metric)
        else:
            value, sql, error = None, None, "no fixture"
        if sql is None:
            try:
                sql = compiler.compile(layer, metric.example.request, enforce_privacy=False)
            except Exception:  # noqa: BLE001 - the error is shown below
                sql = None
        expected = metric.example.expected
        if error is None:
            verdict = "matches" if validate.matches(value, expected) else "DIFFERS"
            lines.append(
                f"- **On the glossary fixture:** {value:.4f} against {expected} expected: {verdict}"
            )
        else:
            lines.append(f"- **On the glossary fixture:** {error} (expected {expected})")
        if sql:
            lines += ["", "```sql", _pretty(sql), "```", ""]
    if metric.flags:
        lines.append("- **Flags:**")
        lines += [f"  - {flag}" for flag in metric.flags]
    else:
        lines.append("- **Flags:** none")
    sources = metric.sources
    parts = []
    if sources.glossary:
        parts.append(f"glossary `{sources.glossary}`")
    if sources.dbt:
        parts.append(f"dbt `{sources.dbt}`")
    if sources.tableau:
        parts.append("Tableau " + ", ".join(f"`{t}`" for t in sources.tableau))
    if sources.columns:
        parts.append("columns " + ", ".join(sources.columns))
    lines.append(f"- **Sources:** {'; '.join(parts) or 'none'}")
    for correction in corrections:
        lines.append(f"- **Corrected** `{correction['target']}`: {correction['reason']}")
    return lines


# --- the build -----------------------------------------------------------------------------------


@dataclass
class Result:
    layer_text: str
    review_text: str


def build(config: Config, corrections_path: Path | None, use_corrections: bool = True) -> Result:
    """The layer and the review page. Raises ConfigError, CorrectionError or LayerError."""
    from semantic_mcp import draft as draft_module
    from semantic_mcp import layer as layer_module

    warehouse = _read_json(config.path("inputs", "warehouse"))
    dbt = _read_json(config.path("inputs", "dbt"))
    glossary = _read_yaml(config.path("glossary"), "glossary") or {}
    vocabulary = draft_module.load_vocabulary(list(config.data.get("vocabularies") or []))
    drafted = draft_module.draft(config, warehouse, dbt, glossary, vocabulary)
    data = copy.deepcopy(drafted.data)
    applied: list[dict[str, Any]] = []
    if use_corrections:
        for correction in load_corrections(corrections_path):
            apply_correction(data, correction)
            applied.append(correction)
    unknown = apply_certifications(
        data, load_certifications(config.optional_path("certifications"))
    )
    layer = layer_module.from_data(data)
    problems = layer_module.validate(layer)
    if problems:
        shown = "; ".join(problems[:10])
        more = f"; and {len(problems) - 10} more" if len(problems) > 10 else ""
        raise layer_module.LayerError(f"the layer doesn't validate: {shown}{more}")
    page = review_page(layer, drafted, applied, unknown, config.paths("glossary_fixture"))
    return Result(layer_text=layer_module.dump(layer), review_text=page)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="semantic-mcp build",
        description="Draft the semantic layer; apply corrections and certifications.",
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="build.yml")
    parser.add_argument("--check", action="store_true", help="exit 1 if the output would change")
    parser.add_argument("--no-corrections", action="store_true", help="the draft alone")
    parser.add_argument("--corrections", type=Path, help="corrections file (default: build.yml's)")
    parser.add_argument("--out", type=Path, help="write into this folder instead")
    args = parser.parse_args(argv)

    from semantic_mcp.layer import LayerError

    try:
        config = load_config(args.config)
        corrections = args.corrections or config.optional_path("corrections")
        result = build(config, corrections, use_corrections=not args.no_corrections)
    except (ConfigError, CorrectionError, LayerError) as error:
        print(f"build: {error}", file=sys.stderr)
        return 1
    layer_path, review_path = config.path("output", "layer"), config.path("output", "review")
    if args.out is not None:
        layer_path, review_path = args.out / layer_path.name, args.out / review_path.name
    targets = {layer_path: result.layer_text, review_path: result.review_text}
    if args.check:
        changed = [
            config.shown(path)
            for path, text in targets.items()
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        for path in changed:
            print(f"build --check: {path} would change", file=sys.stderr)
        return 1 if changed else 0
    for path, text in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"build: wrote {config.shown(path)}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
