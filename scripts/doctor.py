"""`make doctor`: checks the tools and configuration this project needs. Never prints a value.

Prints exactly one line per check (8 lines), starting with `ok`, `warn` or `fail`, and exits 1 if
any check fails. Tool versions are reduced to their version number; nothing else a tool prints is
shown. From .env it reads key names and the connection name, which it uses but never prints; from
~/.snowflake/connections.toml it reads only the connection names. It never opens a connection:
whether Snowflake sign-in works is `make sf-ping`'s job. A check that breaks prints `fail` (Node
only `warn`) instead of stopping the run.
"""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GITLEAKS_PINNED = "8.30.1"  # the version CI pins (.github/workflows/ci.yml)
CONNECTION_KEY = "SNOWFLAKE_CONNECTION_NAME"
VERSION = re.compile(r"\d+\.\d+(?:\.\d+)?")


@dataclass
class Check:
    status: str  # ok | warn | fail
    name: str
    detail: str

    def line(self) -> str:
        return f"{self.status:<4} {self.name}: {self.detail}"


class Unreadable(Exception):
    """A file exists but can't be read as text."""


def env_keys(path: Path) -> dict[str, str]:
    """Key names and values from a dotenv file, quotes removed. Values never leave this module."""
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise Unreadable(path.name) from exc
    keys: dict[str, str] = {}
    for raw in text.splitlines():
        entry = raw.strip()
        if not entry or entry.startswith("#") or "=" not in entry:
            continue
        key, _, value = entry.partition("=")
        key = key.strip().removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        keys[key] = value
    return keys


def version_of(text: str) -> str | None:
    found = VERSION.search(text.splitlines()[0] if text.strip() else "")
    return found.group(0) if found else None


class Doctor:
    def __init__(self, home: Path, project: Path, path: str) -> None:
        self.home, self.project, self.path = home, project, path

    def run(self, tool: str, *args: str) -> subprocess.CompletedProcess[str] | None:
        """None if the tool isn't on PATH. Raises OSError or TimeoutExpired if it can't run."""
        exe = shutil.which(tool, path=self.path)
        if exe is None:
            return None
        return subprocess.run(
            [exe, *args],
            capture_output=True,
            text=True,
            errors="replace",
            stdin=subprocess.DEVNULL,
            env={**os.environ, "PATH": self.path},
            timeout=30,
        )

    def tool(self, name: str, *args: str) -> Check:
        done = self.run(name, *args)
        if done is None:
            return Check("fail", name, "not found on PATH")
        if done.returncode != 0:
            return Check("fail", name, f"exited {done.returncode}")
        found = version_of(done.stdout)
        return Check("ok", name, f"version {found}" if found else "found")

    def gh(self) -> Check:
        done = self.run("gh", "auth", "status")
        if done is None:
            return Check("fail", "gh", "not found on PATH")
        if done.returncode != 0:
            return Check("fail", "gh", "not signed in; run: gh auth login")
        return Check("ok", "gh", "signed in")

    def python(self) -> Check:
        done = self.run("uv", "python", "find", "3.12")
        if done is None:
            return Check("fail", "python 3.12", "uv not found, so Python 3.12 can't be checked")
        if done.returncode != 0:
            return Check("fail", "python 3.12", "not available to uv; run: uv python install 3.12")
        return Check("ok", "python 3.12", "available to uv")

    def node(self) -> Check:
        done = self.run("node", "--version")
        if done is None:
            return Check("warn", "node", "not found; needed later for the MCP Inspector only")
        found = version_of(done.stdout) if done.returncode == 0 else None
        if found is None:
            return Check("warn", "node", "version unknown; 22 or newer is advised")
        if int(found.split(".")[0]) >= 22:
            return Check("ok", "node", f"version {found}")
        return Check("warn", "node", f"version {found}; 22 or newer is advised")

    def gitleaks(self) -> Check:
        done = self.run("gitleaks", "version")
        if done is None:
            return Check(
                "fail", "gitleaks", "not found; run: brew install gitleaks && brew pin gitleaks"
            )
        if done.returncode != 0:
            return Check("fail", "gitleaks", f"exited {done.returncode}")
        found = version_of(done.stdout)
        if found != GITLEAKS_PINNED:
            return Check(
                "warn", "gitleaks", f"version {found or 'unknown'}; CI pins {GITLEAKS_PINNED}"
            )
        return Check("ok", "gitleaks", f"version {found}")

    def env_file(self) -> Check:
        example, env = self.project / ".env.example", self.project / ".env"
        if not env.exists():
            return Check("fail", ".env", "missing; run: cp .env.example .env")
        try:
            have = set(env_keys(env))
            need = set(env_keys(example)) if example.exists() else set()
        except Unreadable as exc:
            return Check("fail", ".env", f"{exc} can't be read as UTF-8 text")
        missing = sorted(need - have)
        if missing:
            return Check("fail", ".env", f"missing keys: {', '.join(missing)}")
        return Check("ok", ".env", "has every key in .env.example (values not checked)")

    def connection(self) -> Check:
        label = "snowflake connection"
        try:
            name = env_keys(self.project / ".env").get(CONNECTION_KEY, "")
        except Unreadable:
            return Check("fail", label, f"can't read {CONNECTION_KEY} from .env")
        if not name:
            return Check("fail", label, f"{CONNECTION_KEY} is missing or empty in .env")
        conf = self.home / ".snowflake" / "connections.toml"
        if not conf.exists():
            return Check("fail", label, "~/.snowflake/connections.toml not found")
        try:
            tables = tomllib.loads(conf.read_bytes().decode("utf-8"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            return Check("fail", label, "~/.snowflake/connections.toml can't be read")
        if name not in tables:
            return Check(
                "fail", label, f"the one named by {CONNECTION_KEY} is not in connections.toml"
            )
        if conf.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            return Check("warn", label, "found, but connections.toml should be mode 600")
        return Check("ok", label, f"the one named by {CONNECTION_KEY} is set up (sign-in: sf-ping)")

    def checks(self) -> list[Check]:
        planned: list[tuple[str, str, Callable[[], Check]]] = [
            ("git", "fail", lambda: self.tool("git", "--version")),
            ("gh", "fail", self.gh),
            ("uv", "fail", lambda: self.tool("uv", "--version")),
            ("python 3.12", "fail", self.python),
            ("node", "warn", self.node),
            ("gitleaks", "fail", self.gitleaks),
            (".env", "fail", self.env_file),
            ("snowflake connection", "fail", self.connection),
        ]
        results = []
        for name, broken, check in planned:
            try:
                results.append(check())
            except Exception as exc:  # one broken check never stops the others
                results.append(Check(broken, name, f"could not check ({type(exc).__name__})"))
        return results


def main(home: Path | None = None, project: Path | None = None, path: str | None = None) -> int:
    doctor = Doctor(home or Path.home(), project or ROOT, path or os.environ.get("PATH", ""))
    results = doctor.checks()
    for check in results:
        print(check.line())
    return 1 if any(check.status == "fail" for check in results) else 0


if __name__ == "__main__":
    sys.exit(main())
