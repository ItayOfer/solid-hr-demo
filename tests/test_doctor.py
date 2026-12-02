"""Acceptance tests for P0-T3 `make doctor` (docs/phases/P0.md).

They were committed before the code, marked as expected failures (strict); the T3 PR that built
scripts/doctor.py removed the marks. The review of that PR (#16) added the error-path tests below.

`doctor` is imported inside each test, so a missing module fails the test instead of the collection.
The fake `.env` and connection file hold marker values; no test may ever see them in the output.
"""

from pathlib import Path

import pytest

# Fake values that stand in for secrets; they are not credentials.
SECRET_TOKEN = "MARKER-SECRET-TOKEN-3f9a"  # gitleaks:allow
SECRET_ENV = "MARKER-SECRET-ENV-77c1"  # gitleaks:allow
# Account details are not secrets, but they must not appear either (AGENTS.md).
ACCOUNT = "MARKERACCOUNT42"
USER = "MARKERUSER42"
# A value from .env: doctor names the key, never its value.
CONNECTION = "markerconn42"
MARKERS = (SECRET_TOKEN, SECRET_ENV, ACCOUNT, USER, CONNECTION)

# Fake tools: each is a tiny shell script on a PATH that holds nothing else.
TOOLS = {
    "git": 'echo "git version 2.39.5"',
    "gh": "exit 0",  # `gh auth status` succeeds
    "uv": 'case "$1" in --version) echo "uv 0.11.28" ;; python) echo "/fake/python3.12" ;; esac',
    "node": 'echo "v22.11.0"',
    "gitleaks": 'echo "8.30.1"',
}
EXAMPLE = "SNOWFLAKE_CONNECTION_NAME=solid_hr\nTABLEAU_PAT_SECRET=\nANTHROPIC_API_KEY=\n"


def make_path(tmp: Path, missing: tuple[str, ...] = (), **bodies: str) -> str:
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    for name, body in {**TOOLS, **bodies}.items():
        if name in missing:
            continue
        tool = bin_dir / name
        tool.write_text(body if body.startswith("#!") else f"#!/bin/sh\n{body}\n")
        tool.chmod(0o755)
    return str(bin_dir)


def make_home(tmp: Path, connection: str = CONNECTION, text: str | None = None) -> Path:
    home = tmp / "home"
    (home / ".snowflake").mkdir(parents=True)
    conf = home / ".snowflake" / "connections.toml"
    default = f'[{connection}]\naccount = "{ACCOUNT}"\nuser = "{USER}"\ntoken = "{SECRET_TOKEN}"\n'
    conf.write_text(default if text is None else text)
    conf.chmod(0o600)
    return home


def make_project(tmp: Path, env: str | bytes | None = None) -> Path:
    project = tmp / "project"
    project.mkdir()
    (project / ".env.example").write_text(EXAMPLE)
    default = (
        f"SNOWFLAKE_CONNECTION_NAME={CONNECTION}\n"
        f"TABLEAU_PAT_SECRET={SECRET_ENV}\n"
        "ANTHROPIC_API_KEY=\n"
    )
    content = default if env is None else env
    if isinstance(content, bytes):
        (project / ".env").write_bytes(content)
    else:
        (project / ".env").write_text(content)
    return project


def run_doctor(capfd: pytest.CaptureFixture[str], **kwargs: object) -> tuple[int, list[str]]:
    import doctor  # scripts/doctor.py, on the path through pytest's `pythonpath`

    code = doctor.main(**kwargs)
    captured = capfd.readouterr()  # file-level capture: also catches what the tools print
    everything = captured.out + captured.err
    for value in MARKERS:
        assert value not in everything
    lines = captured.out.splitlines()
    assert len(lines) == 8  # one line per check, always, even when a check breaks
    assert all(entry.split()[0] in {"ok", "warn", "fail"} for entry in lines)
    return code, lines


def line(lines: list[str], word: str) -> str:
    return next(entry for entry in lines if word in entry)


def test_all_present(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd, home=make_home(tmp_path), project=make_project(tmp_path), path=make_path(tmp_path)
    )
    assert code == 0
    assert all(entry.startswith("ok") for entry in lines)


def test_tool_missing(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path),
        path=make_path(tmp_path, missing=("gitleaks",)),
    )
    assert code == 1
    assert any(entry.startswith("fail") and "gitleaks" in entry for entry in lines)


def test_connection_missing(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path, connection="some_other_connection"),
        project=make_project(tmp_path),
        path=make_path(tmp_path),
    )
    assert code == 1
    assert any(entry.startswith("fail") and "connection" in entry for entry in lines)


def test_connections_file_unreadable(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path, text=f'[broken\ntoken = "{SECRET_TOKEN}"\n'),
        project=make_project(tmp_path),
        path=make_path(tmp_path),
    )
    assert code == 1
    assert line(lines, "connection").startswith("fail")


def test_env_not_utf8(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path, env=b"SNOWFLAKE_CONNECTION_NAME=\xff\xfe\n"),
        path=make_path(tmp_path),
    )
    assert code == 1
    assert line(lines, ".env").startswith("fail")


def test_env_missing_keys(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path, env=f"SNOWFLAKE_CONNECTION_NAME={CONNECTION}\n"),
        path=make_path(tmp_path),
    )
    assert code == 1
    entry = line(lines, ".env")
    assert entry.startswith("fail") and "ANTHROPIC_API_KEY" in entry  # names are fine to print


def test_connection_name_empty(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    env = f"SNOWFLAKE_CONNECTION_NAME=\nTABLEAU_PAT_SECRET={SECRET_ENV}\nANTHROPIC_API_KEY=\n"
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path, env=env),
        path=make_path(tmp_path),
    )
    assert code == 1
    assert line(lines, "connection").startswith("fail")


def test_quoted_values_in_env(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    env = (
        f"SNOWFLAKE_CONNECTION_NAME=\"{CONNECTION}\"\nTABLEAU_PAT_SECRET='x'\nANTHROPIC_API_KEY=\n"
    )
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path, env=env),
        path=make_path(tmp_path),
    )
    assert code == 0
    assert line(lines, "connection").startswith("ok")


def test_old_node_only_warns(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path),
        path=make_path(tmp_path, node='echo "v18.20.0"'),
    )
    assert code == 0
    assert line(lines, "node").startswith("warn")


def test_broken_node_only_warns(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path),
        path=make_path(tmp_path, node="#!/no/such/interpreter\n"),
    )
    assert code == 0
    assert line(lines, "node").startswith("warn")


def test_broken_gitleaks_fails(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path),
        path=make_path(tmp_path, gitleaks="echo oops >&2; exit 3"),
    )
    assert code == 1
    assert line(lines, "gitleaks").startswith("fail")


def test_chatty_tools_keep_one_line_each(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, _ = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path),
        path=make_path(
            tmp_path,
            node=f'echo "v22.11.0"; echo "{SECRET_TOKEN}"',
            git=f'echo "{SECRET_TOKEN}" >&2',
        ),
    )
    assert code == 0  # run_doctor already checked: 8 lines, and the marker never printed
