"""`make doctor`: checks the tools and configuration this project needs. Never prints a secret.

Prints one line per check, starting with `ok`, `warn` or `fail`, and exits 1 if any check fails.
It reads only key names from .env and only connection names from ~/.snowflake/connections.toml, and
it never opens a connection: whether Snowflake sign-in works is `make sf-ping`'s job.
"""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GITLEAKS_PINNED = "8.30.1"  # the version CI pins (.github/workflows/ci.yml)


@dataclass
class Check:
    status: str  # ok | warn | fail
    name: str
    detail: str

    def line(self) -> str:
        return f"{self.status:<4} {self.name}: {self.detail}"


def env_keys(path: Path) -> dict[str, str]:
    """Key names and values from a dotenv file. Values never leave this module."""
    keys: dict[str, str] = {}
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        keys[key.strip()] = value.strip()
    return keys


class Doctor:
    def __init__(self, home: Path, project: Path, path: str) -> None:
        self.home, self.project, self.path = home, project, path

    def run(self, tool: str, *args: str) -> subprocess.CompletedProcess[str] | None:
        exe = shutil.which(tool, path=self.path)
        if exe is None:
            return None
        return subprocess.run(
            [exe, *args],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            env={**os.environ, "PATH": self.path},
            timeout=60,
        )

    def tool(self, name: str, *args: str) -> Check:
        done = self.run(name, *args)
        if done is None:
            return Check("fail", name, "not found on PATH")
        first = (done.stdout or done.stderr).strip().splitlines()
        return Check("ok" if done.returncode == 0 else "fail", name, first[0] if first else "found")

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
        found = re.match(r"v(\d+)", done.stdout.strip())
        if found and int(found.group(1)) >= 22:
            return Check("ok", "node", done.stdout.strip())
        return Check(
            "warn", "node", f"{done.stdout.strip() or 'unknown version'}; 22 or newer is advised"
        )

    def gitleaks(self) -> Check:
        done = self.run("gitleaks", "version")
        if done is None:
            return Check(
                "fail", "gitleaks", "not found; run: brew install gitleaks && brew pin gitleaks"
            )
        version = done.stdout.strip()
        if version != GITLEAKS_PINNED:
            return Check("warn", "gitleaks", f"{version}; CI pins {GITLEAKS_PINNED}")
        return Check("ok", "gitleaks", version)

    def env_file(self) -> Check:
        example, env = self.project / ".env.example", self.project / ".env"
        if not env.exists():
            return Check("fail", ".env", "missing; run: cp .env.example .env")
        missing = sorted(set(env_keys(example)) - set(env_keys(env))) if example.exists() else []
        if missing:
            return Check("fail", ".env", f"missing keys: {', '.join(missing)}")
        return Check("ok", ".env", "has every key in .env.example (values not checked)")

    def connection(self) -> Check:
        env = self.project / ".env"
        name = (
            env_keys(env).get("SNOWFLAKE_CONNECTION_NAME") if env.exists() else None
        ) or "solid_hr"
        conf = self.home / ".snowflake" / "connections.toml"
        label = "snowflake connection"
        if not conf.exists():
            return Check(
                "fail", label, f"'{name}' missing: ~/.snowflake/connections.toml not found"
            )
        try:
            tables = tomllib.loads(conf.read_text())
        except (tomllib.TOMLDecodeError, UnicodeDecodeError):
            return Check("fail", label, "~/.snowflake/connections.toml can't be parsed")
        if name not in tables:
            return Check("fail", label, f"'{name}' missing in ~/.snowflake/connections.toml")
        if conf.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            return Check("warn", label, f"'{name}' found; file mode should be 600: chmod 600 it")
        return Check("ok", label, f"'{name}' found (sign-in not tested; see make sf-ping)")

    def checks(self) -> list[Check]:
        return [
            self.tool("git", "--version"),
            self.gh(),
            self.tool("uv", "--version"),
            self.python(),
            self.node(),
            self.gitleaks(),
            self.env_file(),
            self.connection(),
        ]


def main(home: Path | None = None, project: Path | None = None, path: str | None = None) -> int:
    doctor = Doctor(home or Path.home(), project or ROOT, path or os.environ.get("PATH", ""))
    results = doctor.checks()
    for check in results:
        print(check.line())
    return 1 if any(check.status == "fail" for check in results) else 0


if __name__ == "__main__":
    sys.exit(main())
