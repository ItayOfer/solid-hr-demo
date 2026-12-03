"""`make dbt ARGS="..."`: run dbt on pipeline/ through the project's named Snowflake connection.

Usage: uv run python scripts/sf/run_dbt.py <dbt arguments>   e.g. build --select path:models/core

dbt-snowflake can't sign in through a named connection itself, so this wrapper reads the
connection's entry with the Snowflake connector's own configuration reader and hands the
account, user, role, warehouse and token to the dbt process in its environment only
(ADR-010, ADR-012). pipeline/profiles.yml names those variables; the token's is
DBT_ENV_SECRET_..., which dbt hides in its logs.

It refuses any target but TEST_SANDBOX.ASSIGNMENT_ITAY, and any argument that would point dbt at
another project, profile, target or output folder. It runs dbt with --project-dir pipeline
--profiles-dir pipeline and passes dbt's output and exit code through, with the account, user,
role and warehouse shown as <set>. Afterwards it fails if the token appears in any file under
dbt's output folders (pipeline/target, pipeline/logs), and deletes that file, without printing
the token.

Run it with input closed (`make dbt ARGS=debug < /dev/null`): a prompt then fails, never waits.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import warnings
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gates"))
import sfconn  # noqa: E402

ROOT = sfconn.ROOT
PIPELINE = ROOT / "pipeline"
DATABASE, SCHEMA = "TEST_SANDBOX", "ASSIGNMENT_ITAY"
# The connection's settings and the variables pipeline/profiles.yml reads them from.
SETTINGS = {
    "account": "DBT_SNOWFLAKE_ACCOUNT",
    "user": "DBT_SNOWFLAKE_USER",
    "role": "DBT_SNOWFLAKE_ROLE",
    "warehouse": "DBT_SNOWFLAKE_WAREHOUSE",
}
TOKEN_VARIABLE = "DBT_ENV_SECRET_SNOWFLAKE_TOKEN"
AUTHENTICATOR = "PROGRAMMATIC_ACCESS_TOKEN"
# Arguments that would send dbt to another project, profile, target or output folder.
REFUSED_ARGUMENTS = (
    "--project-dir",
    "--profiles-dir",
    "--profile",
    "--target",
    "-t",
    "--target-path",
    "--log-path",
)
# The only flags allowed before a dbt command: they run no project.
LEADING_FLAGS = ("--version", "--help")
# Folders and files dbt writes inside the project; scanned for the token after every run.
OUTPUTS = ("target", "logs", ".user.yml")


class Refused(Exception):
    """A reason not to run dbt, safe to print."""


# --- Settings ----------------------------------------------------------------------------------


def _env_file_value(project: Path, key: str) -> str:
    env_file = project / ".env"
    if not env_file.exists():
        return ""
    for line in env_file.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.partition("=")
        if sep and name.strip() == key:
            return value.strip().strip("'\"")
    return ""


def target(project: Path = ROOT) -> tuple[str, str]:
    """The database and schema to work in: from .env, else the environment, else empty."""
    database, schema = (
        _env_file_value(project, key) or os.environ.get(key, "").strip()
        for key in ("SNOWFLAKE_DATABASE", "SNOWFLAKE_SCHEMA")
    )
    return database, schema


def connection_entry() -> dict[str, str]:
    """The named connection's entry, read by the Snowflake connector's own reader. Never print
    it."""
    from snowflake.connector.config_manager import CONFIG_MANAGER

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        connections = CONFIG_MANAGER["connections"]
    name = sfconn.connection_name()
    if name not in connections:
        raise Refused("the named connection is not in the Snowflake connections file")
    return {str(k): str(v) for k, v in dict(connections[name]).items()}


def dbt_environment(entry: Mapping[str, str], base: Mapping[str, str]) -> dict[str, str]:
    """The dbt process's environment: the caller's without any DBT_ variable (which could move
    dbt's project, profile or output folders), plus the connection's settings and token."""
    missing = [k for k in (*SETTINGS, "token") if not entry.get(k)]
    if missing:
        raise Refused(f"the named connection has no {', '.join(missing)}")
    if entry.get("authenticator", "").upper() != AUTHENTICATOR:
        raise Refused("the named connection does not sign in with a programmatic access token")
    env = {k: v for k, v in base.items() if not k.upper().startswith("DBT_")}
    env.update({variable: entry[key] for key, variable in SETTINGS.items()})
    env[TOKEN_VARIABLE] = entry["token"]
    env["DO_NOT_TRACK"] = "1"  # no usage statistics leave the machine
    return env


def check_arguments(args: Sequence[str]) -> None:
    if args and args[0].startswith("-") and args[0] not in LEADING_FLAGS:
        raise Refused(
            f"start with a dbt command, such as build or debug (got {args[0].split('=', 1)[0]});"
            " flags go after it, so the project in pipeline/ is the one dbt runs"
        )
    for arg in args:
        name = arg.split("=", 1)[0]
        if name in REFUSED_ARGUMENTS:
            raise Refused(f"{name} is set by the wrapper; it runs only the project in pipeline/")


def dbt_command(args: Sequence[str]) -> list[str]:
    executable = Path(sys.executable).with_name("dbt")
    dbt = str(executable) if executable.exists() else shutil.which("dbt") or "dbt"
    command = [dbt, *args]
    # A command: point it at the project. check_arguments allows only --version or --help first.
    if args and not args[0].startswith("-"):
        command += ["--project-dir", "pipeline", "--profiles-dir", "pipeline"]
    return command


# --- Output ------------------------------------------------------------------------------------


def masker(entry: Mapping[str, str]):
    """A function that hides the connection's settings (as <set>) and token (as <secret>)."""
    pairs = [(entry.get("token", ""), "<secret>")]
    pairs += [(entry.get(k, ""), "<set>") for k in SETTINGS]
    patterns = [
        (re.compile(re.escape(value), re.IGNORECASE), label)
        for value, label in sorted(pairs, key=lambda p: -len(p[0]))
        if len(value) >= 3
    ]

    def mask(text: str) -> str:
        for pattern, label in patterns:
            text = pattern.sub(label, text)
        return text

    return mask


def run_dbt(command: list[str], env: Mapping[str, str], mask) -> int:
    """Run dbt from the repository root, printing its output line by line, masked."""
    process = subprocess.Popen(
        command,
        cwd=ROOT,
        env=dict(env),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    assert process.stdout is not None
    for line in process.stdout:
        sys.stdout.write(mask(line))
        sys.stdout.flush()
    return process.wait()


def files_with_token(token: str, folders: Iterable[Path]) -> list[Path]:
    """Files under dbt's output folders that hold the token."""
    needle = token.encode()
    found = []
    for place in folders:
        files = [place] if place.is_file() else sorted(p for p in place.rglob("*") if p.is_file())
        for path in files:
            try:
                if needle in path.read_bytes():
                    found.append(path)
            except OSError:
                continue
    return found


# --- Main --------------------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    database, schema = target()
    if (database.upper(), schema.upper()) != (DATABASE, SCHEMA):
        print(f"refused: dbt runs only in {DATABASE}.{SCHEMA}; check .env")
        return 1
    try:
        check_arguments(args)
        entry = connection_entry()
        env = dbt_environment(entry, os.environ)
    except Refused as exc:
        print(f"refused: {exc}")
        return 1
    except Exception as exc:  # the reader's message could hold a path or a setting
        print(f"could not read the named connection ({type(exc).__name__})")
        return 1

    code = run_dbt(dbt_command(args), env, masker(entry))

    leaked = files_with_token(entry["token"], [PIPELINE / name for name in OUTPUTS])
    for path in leaked:
        path.unlink(missing_ok=True)
        print(f"error: the token was in {path.relative_to(ROOT)}; the file was deleted")
    return 1 if leaked else code


if __name__ == "__main__":
    sys.exit(main())
