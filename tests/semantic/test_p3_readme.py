"""P3-T7 acceptance: the README quickstart and the package README (docs/phases/P3.md, "README
quickstart"). `make fresh-clone` (T7.2) then follows the quickstart for real. No Snowflake, Tableau
or LLM. Every test first requires what it checks to exist."""

from __future__ import annotations

import re

import pytest
from oracle import ROOT

pytestmark = pytest.mark.xfail(strict=True)

START, END = "<!-- quickstart:start -->", "<!-- quickstart:end -->"
ASSIGNMENT = re.compile(
    r'^\s*(account|user|role|warehouse|password|token|authenticator)\s*=\s*"([^"]*)"', re.M
)


def section() -> str:
    text = (ROOT / "README.md").read_text()
    assert START in text and END in text, "the README has no quickstart markers"
    return text.split(START, 1)[1].split(END, 1)[0]


def test_quickstart_section():
    from gates.fresh_clone import FENCE, extract_quickstart

    quick = section()
    lines = [
        line.strip()
        for block in FENCE.findall(quick)
        for line in block.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert 1 <= len(lines) <= 4, lines
    commands, server = extract_quickstart(START + quick + END)
    assert "uv sync --frozen" in commands
    assert "<clone>" in server and "<connection>" in server and "--frozen" in server
    assert "claude mcp add" in quick and '"mcpServers"' in quick
    assert "TEST_SANDBOX" in quick and "ASSIGNMENT_ITAY" in quick
    assert "snowflakecomputing" not in quick
    for name, value in ASSIGNMENT.findall(quick):
        assert re.fullmatch(r"<[^<>]+>", value), f"{name} must be a placeholder, not {value!r}"
    assert not (ROOT / ".mcp.json").exists(), "no .mcp.json at the repo root (ADR-013)"


def test_quickstart_has_no_secret_values():
    quick = section()
    for pattern in (
        r"BEGIN [A-Z ]*PRIVATE KEY",
        r"sk-ant-",
        r"ANTHROPIC_API_KEY\s*=\s*\S",
        r"TABLEAU_PAT_SECRET\s*=\s*\S",
    ):
        assert not re.search(pattern, quick), pattern
    for name, value in ASSIGNMENT.findall(quick):
        if name in {"password", "token"}:
            assert re.fullmatch(r"<[^<>]+>", value), name


def test_package_readme():
    path = ROOT / "packages" / "semantic_mcp" / "README.md"
    assert path.exists(), "packages/semantic_mcp/README.md does not exist yet"
    text = path.read_text().lower()
    for word in ("introspect", "build", "correct", "certify", "serve"):
        assert word in text, word
    assert re.search(r"^#+ .*known limits", text, re.M), "no Known limits section"
