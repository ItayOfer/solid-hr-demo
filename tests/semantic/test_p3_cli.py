"""P3-T3 acceptance: the `semantic-mcp` command line (docs/phases/P3.md). It has six subcommands,
each loaded lazily from its module's `main(argv)`: introspect, build, validate, compile, certify,
serve. `python -m semantic_mcp.cli` is the same as the console script. No Snowflake, Tableau or
LLM."""

from __future__ import annotations

import subprocess

import pytest

pytestmark = pytest.mark.xfail(strict=True)

SUBCOMMANDS = ("introspect", "build", "validate", "compile", "certify", "serve")


def test_cli_lists_subcommands(capsys):
    from semantic_mcp import cli

    with pytest.raises(SystemExit) as done:
        cli.main(["--help"])
    assert done.value.code == 0
    out = capsys.readouterr().out
    for name in SUBCOMMANDS:
        assert name in out, name


def test_console_script():
    from oracle import ROOT

    done = subprocess.run(
        ["uv", "run", "semantic-mcp", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert done.returncode == 0, done.stderr[-500:]
    assert all(name in done.stdout for name in SUBCOMMANDS)
