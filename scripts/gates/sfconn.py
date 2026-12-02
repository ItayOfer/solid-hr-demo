"""Opens the project's named Snowflake connection. Never prints connection details.

The connection name comes from SNOWFLAKE_CONNECTION_NAME in .env (or the environment); the
credentials live only in ~/.snowflake/connections.toml, which this module never reads itself.
"""

from __future__ import annotations

import os
import warnings
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def connection_name(project: Path = ROOT) -> str:
    """The connection name from .env, then the environment, then the project default."""
    env_file = project / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == "SNOWFLAKE_CONNECTION_NAME" and value.strip():
                return value.strip()
    return os.environ.get("SNOWFLAKE_CONNECTION_NAME", "solid_hr")


def connect() -> Any:
    """A connector connection through the named connection; raises if sign-in fails.

    The connector's FutureWarnings are silenced: they print local file paths into gate output.
    """
    import snowflake.connector

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        return snowflake.connector.connect(connection_name=connection_name(), login_timeout=60)
