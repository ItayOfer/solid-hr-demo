"""`semantic-mcp introspect`: read what the client already has into committed snapshots.

- `introspect warehouse` reads the warehouse's information schema, its small category values and
  its date ranges into `inputs/warehouse.json` (`semantic_mcp.introspect.warehouse`).
- `introspect dbt` reads dbt's manifest (after `dbt parse`) into `inputs/dbt.json`
  (`semantic_mcp.introspect.dbt`).
- `introspect tableau --workbook NAME [--env-file PATH]` reads the published workbook into
  `inputs/tableau.json` (`semantic_mcp.introspect.tableau`).

All three write sorted JSON with no account, user, role, warehouse, host, URL, path or timestamp, so
the same warehouse and project always give the same bytes.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

DEFAULT_CONFIG = Path("semantic/build.yml")


def write_json(path: Path, data: Any) -> None:
    """Sorted, indented JSON ending with a newline."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False, default=str)
    path.write_text(text + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """`semantic-mcp introspect warehouse|dbt|tableau [--config PATH] [--out PATH] …`"""
    parser = argparse.ArgumentParser(
        prog="semantic-mcp introspect",
        description="Read the warehouse, the dbt manifest or the Tableau workbook into "
        "semantic/inputs/.",
    )
    sources = parser.add_subparsers(dest="source", metavar="source", required=True)
    for name, text in (
        ("warehouse", "information schema, small category values and date ranges"),
        ("dbt", "models, descriptions, columns, tests and lineage from dbt's manifest"),
        ("tableau", "fields, calculated fields, worksheets and dashboards of a published workbook"),
    ):
        sub = sources.add_parser(name, help=text, description=text)
        sub.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="build.yml")
        sub.add_argument("--out", type=Path, help="where to write (default: from build.yml)")
        if name == "warehouse":
            sub.add_argument(
                "--connection",
                default="solid_hr",
                help="the named Snowflake connection (default solid_hr)",
            )
        elif name == "dbt":
            sub.add_argument("--manifest", type=Path, help="dbt's manifest.json")
        else:
            sub.add_argument("--workbook", required=True, help="the published workbook's name")
            sub.add_argument("--project", help="its project, when the name alone is ambiguous")
            sub.add_argument(
                "--env-file",
                type=Path,
                default=Path(".env"),
                help="the env file with the four TABLEAU_* sign-in keys (default .env)",
            )
    args = parser.parse_args(argv)

    from semantic_mcp.build import ConfigError, load_config

    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"introspect: {error}", file=sys.stderr)
        return 1
    if args.source == "warehouse":
        from semantic_mcp.introspect import warehouse

        return warehouse.run(config, args.connection, args.out)
    if args.source == "tableau":
        from semantic_mcp.introspect import tableau

        return tableau.run(config, args.workbook, args.project, args.env_file, args.out)
    from semantic_mcp.introspect import dbt

    return dbt.run(config, args.manifest, args.out)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
