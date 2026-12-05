"""The `semantic-mcp` command line. Each subcommand loads its module only when it runs, and hands
it the rest of the command line: `semantic-mcp compile --help` is the compiler's own help.

`python -m semantic_mcp.cli` is the same as the console script.
"""

from __future__ import annotations

import argparse
import importlib
import sys
from collections.abc import Sequence

# Subcommand → (module in semantic_mcp, one-line help).
SUBCOMMANDS: dict[str, tuple[str, str]] = {
    "introspect": ("introspect", "read the warehouse and dbt into semantic/inputs/"),
    "build": ("build", "draft the layer from the inputs, corrections and certifications"),
    "validate": ("validate", "check a layer file against format v1"),
    "compile": ("compiler", "compile a metric request to SQL"),
    "certify": ("certify", "certify metrics, in a terminal only"),
    "serve": ("server", "serve the certified layer over MCP on stdio"),
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="semantic-mcp",
        description="Draft a semantic layer, certify it, and serve it over MCP.",
    )
    commands = parser.add_subparsers(dest="command", metavar="command", required=True)
    for name, (_, text) in SUBCOMMANDS.items():
        commands.add_parser(name, help=text, add_help=False)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one subcommand; returns its exit code."""
    args = list(sys.argv[1:] if argv is None else argv)
    parser = _parser()
    # Parse only the subcommand name; everything after it belongs to the subcommand's module.
    split = next((i for i, a in enumerate(args) if a in SUBCOMMANDS), None)
    head, rest = (args, []) if split is None else (args[: split + 1], args[split + 1 :])
    parsed = parser.parse_args(head)
    module_name, _ = SUBCOMMANDS[parsed.command]
    try:
        module = importlib.import_module(f"semantic_mcp.{module_name}")
    except ModuleNotFoundError as error:
        if error.name != f"semantic_mcp.{module_name}":
            raise
        print(f"semantic-mcp {parsed.command}: not available yet", file=sys.stderr)
        return 1
    run = getattr(module, "main", None)
    if run is None:
        print(f"semantic-mcp {parsed.command}: not available yet", file=sys.stderr)
        return 1
    code = run(rest)
    return int(code or 0)


if __name__ == "__main__":
    sys.exit(main())
