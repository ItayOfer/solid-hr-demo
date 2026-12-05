"""Tableau sign-in settings for the scripts in `scripts/tab/` (docs/phases/P4.md).

The four values come from the main checkout's `.env` (N4). Nothing here prints a value, a URL or a
token name: the settings hide them from `repr` and `str`, a missing key is named without its
neighbours' values, and a failed sign-in reports only the type of the error.
"""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
KEYS = (
    "TABLEAU_SERVER_URL",
    "TABLEAU_SITE_CONTENT_URL",
    "TABLEAU_PAT_NAME",
    "TABLEAU_PAT_SECRET",
)


class MissingSetting(Exception):
    """A key is absent or empty. The message names only the key."""


class SignInFailed(Exception):
    """The sign-in failed. The message holds only the type of the underlying error."""


@dataclass(frozen=True)
class Settings:
    """The four sign-in values. Their `repr` and `str` show none of them."""

    server_url: str = field(repr=False)
    site: str = field(repr=False)
    token_name: str = field(repr=False)
    token_secret: str = field(repr=False)


def env_file() -> Path:
    """The main checkout's `.env`, found through git so that a worktree reads the same file."""
    out = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return Path(out).parent / ".env"


def _values(path: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    if not path.exists():
        return found
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        key, sep, value = line.partition("=")
        if not sep:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key.strip() in KEYS:  # nothing else in the file is kept in memory
            found[key.strip()] = value.strip()
    return found


def read_settings(path: Path | None = None) -> Settings:
    """The four settings from an env file; `MissingSetting` names the first key that is missing."""
    values = _values(path or env_file())
    for key in KEYS:
        if not values.get(key):
            raise MissingSetting(key)
    return Settings(
        server_url=values["TABLEAU_SERVER_URL"],
        site=values["TABLEAU_SITE_CONTENT_URL"],
        token_name=values["TABLEAU_PAT_NAME"],
        token_secret=values["TABLEAU_PAT_SECRET"],
    )


@contextmanager
def connect(settings: Settings | None = None) -> Iterator[Any]:
    """A signed-in `tableauserverclient` server, signed out again on exit.

    The server object is only read from by the scripts: they list, download, read view data and
    render images. A failed sign-in raises `SignInFailed` with the error's type and no message,
    since the message may hold the server address.
    """
    import tableauserverclient as tsc

    use = settings or read_settings()
    server = tsc.Server(use.server_url, use_server_version=True)
    auth = tsc.PersonalAccessTokenAuth(use.token_name, use.token_secret, site_id=use.site)
    try:
        signed_in = server.auth.sign_in(auth)
    except Exception as exc:
        raise SignInFailed(type(exc).__name__) from None
    with signed_in:
        yield server
