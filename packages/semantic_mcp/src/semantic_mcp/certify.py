"""`semantic-mcp certify [--metric ID]`: a person certifies metrics, in a terminal only
(docs/phases/P3.md, decision 3; semantic/README.md, "Certifications").

It refuses to run without a terminal, before it reads or writes any file, so no script or agent
can certify. In a terminal it shows each metric as the review page does, asks y or n, and writes
`certifications.yml`: `by` is git's `user.name`, `on` is today, `hash` is `layer.metric_hash`
over the layer as it stands. Then `make semantic-build` puts the certifications into the layer.

- Without `--metric` it asks about every metric that isn't certified yet (or whose certification
  no longer matches). With `--metric` it asks about that one, certified or not.
- y or yes certifies; n or no leaves the metric uncertified (removing a certification it had);
  q stops and keeps the answers given so far. Any other answer is asked again.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml

from semantic_mcp import compiler
from semantic_mcp.layer import Layer, LayerError, Metric, is_pay_metric, load, metric_hash

DEFAULT_LAYER = Path("semantic") / "hr.semantic.yml"
DEFAULT_CERTIFICATIONS = Path("semantic") / "certifications.yml"
HEADER = (
    "# Written only by `make certify`, run by a person in a terminal. Do not edit by hand.\n"
    "# Each entry: who certified the metric, when, and the hash of everything that makes its\n"
    '# number (semantic/README.md, "Certifications").\n'
)


# The only answers taken; anything else is asked again, so `yikes` never certifies.
ANSWERS = {"y": "y", "yes": "y", "n": "n", "no": "n", "q": "q"}


class CertifyError(Exception):
    """Certification can't go ahead; the message says why."""


# --- reading and writing certifications.yml -------------------------------------------------------


def read_certifications(path: Path) -> dict[str, dict[str, Any]]:
    """The entries of a certifications file, by metric id; empty when the file doesn't exist."""
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError as error:
        raise CertifyError(f"{path} is not valid YAML: {error}") from None
    if not isinstance(data, dict) or data.get("version", 1) != 1:
        raise CertifyError(f"{path} is not a version 1 certifications file")
    entries = data.get("certifications") or {}
    if not isinstance(entries, dict):
        raise CertifyError(f"{path}: certifications must be a mapping of metric id to entry")
    out: dict[str, dict[str, Any]] = {}
    for metric_id, entry in entries.items():
        if not isinstance(entry, dict):
            raise CertifyError(f"{path}: the entry for {metric_id} must be a mapping")
        entry = dict(entry)
        if True in entry and "on" not in entry:  # YAML 1.1 reads a bare `on:` key as true
            entry["on"] = entry.pop(True)
        out[str(metric_id)] = entry
    return out


def certifications_text(entries: dict[str, dict[str, Any]]) -> str:
    """The file's canonical text: entries sorted by metric id, one per line."""
    lines = [HEADER, "version: 1\n"]
    if not entries:
        lines.append("certifications: {}\n")
        return "".join(lines)
    lines.append("certifications:\n")
    for metric_id in sorted(entries):
        entry = entries[metric_id]
        on = entry["on"]
        value = {
            "by": str(entry["by"]),
            "on": on if isinstance(on, dt.date) else dt.date.fromisoformat(str(on)),
            "hash": str(entry["hash"]),
        }
        text = yaml.safe_dump(
            {metric_id: value}, default_flow_style=None, sort_keys=False, width=1000
        )
        # {id: {by: …, on: …, hash: …}} renders as `id: {…}`: one line per metric.
        lines.append("  " + text.strip() + "\n")
    return "".join(lines)


def write_certifications(path: Path, entries: dict[str, dict[str, Any]]) -> None:
    """Write the file in one step, so a stopped run never leaves half a file."""
    text = certifications_text(entries)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(text)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


# --- showing a metric -----------------------------------------------------------------------------


def describe(layer: Layer, metric: Metric, status: str) -> str:
    """A metric as the review page shows it: definition, computation, the worked example's SQL
    (privacy off, as the review page compiles it) and expected value, flags, sources, status."""
    out = [f"## {metric.id}: {metric.name}", ""]
    out.append(f"Definition: {metric.description}")
    out.append(f"Area {metric.area}, unit {metric.unit}, table {metric.table}")
    if metric.expression is not None:
        out.append(f"Computation: {metric.expression}")
    else:
        out.append(f"Computation: ({metric.numerator}) / ({metric.denominator})")
    if metric.time is not None:
        out.append(
            f"Time: {metric.time.column} by {metric.time.grain}, "
            f"{metric.time.first} to {metric.time.last}"
        )
    if metric.snapshot:
        out.append("Snapshot: the last period of each time bucket")
    if metric.per is not None:
        out.append(f"Two-step: per {metric.per.entity} per {metric.per.period}, then averaged")
    out.append("Always-on filters: " + ("; ".join(metric.filters) or "none"))
    out.append("Dimensions: " + (", ".join(metric.dimensions) or "none"))
    if is_pay_metric(layer, metric):
        out.append(
            f"Privacy: reads pay; served rows need {layer.privacy.min_group_size} or more people"
        )
    if metric.example is not None:
        out.append(f"Worked example: {metric.example.request}")
        try:
            sql = compiler.compile(layer, metric.example.request, enforce_privacy=False)
        except Exception as error:
            sql = f"(does not compile: {error})"
        out.append(f"  SQL: {sql}")
        out.append(
            f"  Expected: {metric.example.expected} (the fixture result is on semantic/review.md)"
        )
    else:
        out.append("Worked example: none")
    out.append("Flags: " + ("; ".join(metric.flags) or "none"))
    sources = metric.sources
    parts = [
        f"glossary {sources.glossary}" if sources.glossary else None,
        f"dbt {sources.dbt}" if sources.dbt else None,
        ("tableau " + ", ".join(sources.tableau)) if sources.tableau else None,
        ("columns " + ", ".join(sources.columns)) if sources.columns else None,
    ]
    out.append(f"Origin: {metric.origin}; sources: " + ("; ".join(p for p in parts if p) or "none"))
    out.append(f"Status: {status}")
    return "\n".join(out)


# --- the run --------------------------------------------------------------------------------------


def _status(entry: dict[str, Any] | None, current: str) -> str:
    if entry is None:
        return "not certified"
    if str(entry.get("hash")) != current:
        return f"certified by {entry.get('by')} on {entry.get('on')}, but the metric has changed"
    return f"certified by {entry.get('by')} on {entry.get('on')}"


def certify(
    layer_path: Path,
    certifications_path: Path,
    *,
    by: str,
    today: dt.date,
    ask: Callable[[str], str],
    show: Callable[[str], None],
    metric_id: str | None = None,
) -> int:
    """Ask about each metric and write the answers. Returns the number of entries changed.

    Raises `CertifyError` before writing anything when the layer, the metric or the file is wrong.
    """
    if not by.strip():
        raise CertifyError("git has no user.name; set it with `git config user.name 'Your Name'`")
    try:
        layer = load(layer_path)
    except (LayerError, OSError) as error:
        raise CertifyError(f"can't load the layer {layer_path}: {error}") from None
    entries = read_certifications(certifications_path)

    if metric_id is not None:
        metric = layer.metric(metric_id)
        if metric is None:
            raise CertifyError(f"unknown metric {metric_id!r}")
        queue = [metric]
    else:
        queue = [
            m
            for m in sorted(layer.metrics, key=lambda m: m.id)
            if m.id not in entries or str(entries[m.id].get("hash")) != metric_hash(layer, m.id)
        ]
    if not queue:
        show("Every metric is already certified; nothing to ask. Use --metric ID to redo one.")
        return 0

    show(f"{len(queue)} metric(s) to review. Answer y to certify, n to leave out, q to stop.\n")
    changed = 0
    for metric in queue:
        current = metric_hash(layer, metric.id)
        show(describe(layer, metric, _status(entries.get(metric.id), current)))
        answer = None
        while answer is None:
            answer = ANSWERS.get(ask(f"Certify {metric.id}? [y/n/q] ").strip().lower())
        show("")
        if answer == "q":
            break
        if answer == "y":
            entries[metric.id] = {"by": by, "on": today, "hash": current}
            changed += 1
        elif metric.id in entries:
            del entries[metric.id]
            changed += 1

    if changed:
        write_certifications(certifications_path, entries)
        show(f"Wrote {changed} change(s) to {certifications_path}.")
        show("Now run `make semantic-build` to put them into the layer, and commit both files.")
    else:
        show("Nothing changed.")
    return changed


def git_user_name() -> str:
    """git's `user.name`, or empty text."""
    try:
        done = subprocess.run(
            ["git", "config", "user.name"], capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def main(argv: list[str] | None = None) -> int:
    """`semantic-mcp certify`: in a terminal only."""
    parser = argparse.ArgumentParser(
        prog="semantic-mcp certify",
        description="Certify metrics of the layer, one by one. A person runs this in a terminal.",
    )
    parser.add_argument("--metric", metavar="ID", help="certify this metric only")
    parser.add_argument("--layer", type=Path, default=DEFAULT_LAYER, help="the layer file")
    parser.add_argument(
        "--certifications",
        type=Path,
        default=DEFAULT_CERTIFICATIONS,
        help="the certifications file to write",
    )
    args = parser.parse_args(argv)

    # First, before any file is read or written: a person at a terminal, or nothing.
    if not sys.stdin.isatty():
        print(
            "semantic-mcp certify: refused: this needs a terminal. A person certifies metrics by "
            "running `make certify` in their own terminal; scripts and agents can't.",
            file=sys.stderr,
        )
        return 1

    try:
        certify(
            args.layer,
            args.certifications,
            by=git_user_name(),
            today=dt.date.today(),
            ask=input,
            show=print,
            metric_id=args.metric,
        )
    except CertifyError as error:
        print(f"semantic-mcp certify: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nStopped; nothing written.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
