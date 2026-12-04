"""Gate G7: a fresh clone follows the README quickstart word for word and gets an answer.

Usage: make fresh-clone [BRANCH=dev]

1. Clones BRANCH of this repository from GitHub into a new temporary folder.
2. Reads the quickstart between `<!-- quickstart:start -->` and `<!-- quickstart:end -->` in that
   clone's README. A command line is one non-comment line inside a ```bash block. The `git clone`
   and `cd` lines are skipped (this script clones itself), and so is `claude mcp add`, which
   would change the user's Claude settings: the server command after its `--` is started
   instead. Every other line runs, in order, in the clone. `<clone>` and `<connection>` are
   replaced with the clone's path and the local connection name.
3. Starts the server through the MCP client over stdio, from a folder outside the clone, and
   calls `list_metrics` and `query_metric` (headcount at the end of January 2023).
4. Prints `answer: <value>` and the SQL that ran. Exits 0 only if both calls succeed.

docs/phases/P3.md, T1 and T7. Nothing here prints a setting or a credential.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[2]
START, END = "<!-- quickstart:start -->", "<!-- quickstart:end -->"
FENCE = re.compile(r"```bash\n(.*?)```", re.DOTALL)
QUESTION = {"metric": "headcount", "time_from": "2023-01-01", "time_to": "2023-01-31"}


class QuickstartError(ValueError):
    """The README has no usable quickstart."""


def extract_quickstart(readme: str) -> tuple[list[str], list[str]]:
    """The command lines to run, and the server command from `claude mcp add … -- <command>`."""
    if START not in readme or END not in readme:
        raise QuickstartError("the README has no quickstart markers")
    section = readme.split(START, 1)[1].split(END, 1)[0]
    lines = [
        line.strip()
        for block in FENCE.findall(section)
        for line in block.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    if not lines:
        raise QuickstartError("the quickstart has no bash command lines")
    run, server = [], []
    for line in lines:
        words = shlex.split(line)
        if words[:2] == ["git", "clone"] or words[:1] == ["cd"]:
            continue
        if words[:3] == ["claude", "mcp", "add"]:
            if "--" not in words:
                raise QuickstartError("`claude mcp add` has no `--` before the server command")
            server = words[words.index("--") + 1 :]
            continue
        run.append(line)
    if not server:
        raise QuickstartError("the quickstart has no `claude mcp add … -- <server command>` line")
    return run, server


def fill(text: str, clone: Path, connection: str) -> str:
    return text.replace("<clone>", str(clone)).replace("<connection>", connection)


def payload(result: Any) -> dict[str, Any]:
    """A tool result's JSON object: its structured content, or its first text block parsed."""
    if getattr(result, "structured_content", None):
        return dict(result.structured_content)
    for block in result.content or []:
        text = getattr(block, "text", None)
        if text:
            return json.loads(text)
    return {}


async def ask(server: list[str], cwd: Path) -> dict[str, Any]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=server[0], args=server[1:], cwd=cwd, env=dict(os.environ)
    )
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        listed = await session.call_tool("list_metrics", {})
        if listed.is_error:
            raise RuntimeError(f"list_metrics failed: {payload(listed) or listed.content}")
        answer = await session.call_tool("query_metric", QUESTION)
        if answer.is_error:
            raise RuntimeError(f"query_metric failed: {answer.content}")
        return payload(answer)


def connection_name() -> str:
    from sfconn import connection_name as name

    return name()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--branch", default="dev")
    args = parser.parse_args(argv)
    url = subprocess.run(
        ["git", "config", "--get", "remote.origin.url"], capture_output=True, text=True, cwd=ROOT
    ).stdout.strip()
    work = Path(tempfile.mkdtemp(prefix="p3-fresh-clone-"))
    clone, outside = work / "solid-hr-demo", work / "client"
    outside.mkdir()
    try:
        cloned = subprocess.run(
            ["git", "clone", "--quiet", "--depth", "1", "--branch", args.branch, url, str(clone)],
            capture_output=True,
            text=True,
        )
        if cloned.returncode != 0:
            print(f"fail: git clone of {args.branch} exited {cloned.returncode}")
            return 1
        print(f"cloned {args.branch} into $TMP/solid-hr-demo")
        try:
            commands, server = extract_quickstart((clone / "README.md").read_text())
        except QuickstartError as exc:
            print(f"fail: {exc}")
            return 1
        connection = connection_name()
        for line in commands:
            shown = fill(line, Path("$TMP/solid-hr-demo"), "<connection>")
            done = subprocess.run(
                fill(line, clone, connection), shell=True, cwd=clone, capture_output=True, text=True
            )
            print(f"ran: {shown}  (exit {done.returncode})")
            if done.returncode != 0:
                print(done.stderr[-2000:].replace(str(work), "$TMP"))
                return 1
        command = [fill(word, clone, connection) for word in server]
        shown = " ".join(fill(word, Path("$TMP/solid-hr-demo"), "<connection>") for word in server)
        print(f"server: {shown}")
        try:
            result = asyncio.run(ask(command, outside))
        except Exception as exc:  # noqa: BLE001 - report any failure as one line
            print(f"fail: {type(exc).__name__}: {str(exc)[:300]}".replace(str(work), "$TMP"))
            return 1
        rows = result.get("rows") or []
        columns = result.get("columns") or []
        value = None
        if rows and "value" in columns:
            first = rows[0]
            value = first.get("value") if isinstance(first, dict) else first[columns.index("value")]
        if value is None or not result.get("sql"):
            print(f"fail: no value or no SQL in the answer: {json.dumps(result)[:300]}")
            return 1
        print(f"answer: {value}")
        print(f"sql: {result['sql']}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
